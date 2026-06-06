from collections import defaultdict


class ControlFlowAnalyzer:
    def __init__(self, parser):
        self.parser = parser

    def build_cfg(self, func_idx: int) -> dict:
        fn = self.parser.get_function_by_index(func_idx)
        if not fn or fn.get('is_import', False):
            return {'error': f'Function {func_idx} not found or is import'}

        instructions = fn.get('code', {}).get('instructions', [])
        if not instructions:
            return {'error': f'Function {func_idx} has no instructions'}

        label_map = self._map_labels(instructions)
        leaders = self._find_leaders(instructions, label_map)
        blocks = self._build_basic_blocks(instructions, leaders, label_map)
        edges = self._build_edges(blocks, label_map)

        return {
            'function_index': func_idx,
            'basic_blocks': blocks,
            'edges': edges,
            'block_count': len(blocks),
            'edge_count': len(edges),
            'dot': self._generate_dot(blocks, edges, func_idx)
        }

    def _map_labels(self, instructions: list) -> dict:
        label_stack = []
        label_map = {}
        label_id = 0

        for i, instr in enumerate(instructions):
            opcode = instr['opcode']

            if opcode in ('block', 'loop', 'if'):
                label_stack.append({
                    'id': label_id,
                    'type': opcode,
                    'instr_idx': i,
                    'end_idx': None,
                    'has_else': False,
                    'else_idx': None
                })
                label_map[label_id] = label_stack[-1]
                label_id += 1
            elif opcode == 'else':
                if label_stack and label_stack[-1]['type'] == 'if':
                    label_stack[-1]['has_else'] = True
                    label_stack[-1]['else_idx'] = i
            elif opcode == 'end':
                if label_stack:
                    closed = label_stack.pop()
                    closed['end_idx'] = i

        return label_map

    def _find_leaders(self, instructions: list, label_map: dict) -> set:
        leaders = set()
        leaders.add(0)

        label_targets = defaultdict(list)

        for i, instr in enumerate(instructions):
            opcode = instr['opcode']

            if opcode in ('block', 'loop', 'if', 'else'):
                leaders.add(i)

            if opcode in ('br', 'br_if'):
                leaders.add(i + 1)
            elif opcode == 'br_table':
                leaders.add(i + 1)
            elif opcode == 'return':
                if i + 1 < len(instructions):
                    leaders.add(i + 1)
            elif opcode == 'end':
                if i + 1 < len(instructions):
                    leaders.add(i + 1)

        for label_id, info in label_map.items():
            if info['end_idx'] is not None and info['end_idx'] + 1 < len(instructions):
                leaders.add(info['end_idx'] + 1)
            if info.get('else_idx') is not None:
                leaders.add(info['else_idx'] + 1)

        return leaders

    def _build_basic_blocks(self, instructions: list, leaders: set, label_map: dict) -> list:
        sorted_leaders = sorted(leaders)
        blocks = []

        for i, start in enumerate(sorted_leaders):
            end = sorted_leaders[i + 1] if i + 1 < len(sorted_leaders) else len(instructions)

            block_instrs = []
            for j in range(start, end):
                if j < len(instructions):
                    block_instrs.append(instructions[j])

            labels_start = []
            labels_end = []

            for label_id, info in label_map.items():
                if info['instr_idx'] == start:
                    labels_start.append(label_id)
                if info['end_idx'] is not None and info['end_idx'] == end - 1:
                    labels_end.append(label_id)

            block = {
                'id': f'BB_{i}',
                'start_offset': instructions[start]['offset'] if start < len(instructions) else -1,
                'instruction_start': start,
                'instruction_end': end - 1,
                'instruction_count': len(block_instrs),
                'instructions': block_instrs,
                'labels_start': labels_start,
                'labels_end': labels_end,
                'is_leader': True
            }

            if block_instrs:
                first = block_instrs[0]
                if first['opcode'] == 'block':
                    block['type'] = 'block'
                elif first['opcode'] == 'loop':
                    block['type'] = 'loop'
                elif first['opcode'] == 'if':
                    block['type'] = 'if_cond'
                elif first['opcode'] == 'else':
                    block['type'] = 'else'
                else:
                    block['type'] = 'code'

                last = block_instrs[-1]
                if last['opcode'] in ('br', 'br_if', 'br_table'):
                    block['ends_with_branch'] = True
                elif last['opcode'] == 'return':
                    block['ends_with_return'] = True
                elif last['opcode'] == 'end':
                    block['ends_with_end'] = True

            blocks.append(block)

        return blocks

    def _build_edges(self, blocks: list, label_map: dict) -> list:
        edges = []
        block_by_label_start = {}
        block_by_label_end = {}
        block_by_instr = {}

        for block in blocks:
            for label_id in block['labels_start']:
                block_by_label_start[label_id] = block
            for label_id in block['labels_end']:
                block_by_label_end[label_id] = block
            for i in range(block['instruction_start'], block['instruction_end'] + 1):
                block_by_instr[i] = block

        for block in blocks:
            block_id = block['id']
            instructions = block['instructions']
            if not instructions:
                continue

            last = instructions[-1]
            opcode = last['opcode']

            if opcode == 'br':
                relative = last['operands'].get('label_index', 0)
                target = self._resolve_branch_target(block, relative, label_map, block_by_label_start, blocks)
                if target:
                    edges.append({
                        'from': block_id,
                        'to': target,
                        'type': 'unconditional',
                        'opcode': 'br'
                    })
            elif opcode == 'br_if':
                relative = last['operands'].get('label_index', 0)
                target = self._resolve_branch_target(block, relative, label_map, block_by_label_start, blocks)
                if target:
                    edges.append({
                        'from': block_id,
                        'to': target,
                        'type': 'conditional_true',
                        'opcode': 'br_if'
                    })
                fallthrough = self._get_next_block(block, blocks)
                if fallthrough:
                    edges.append({
                        'from': block_id,
                        'to': fallthrough['id'],
                        'type': 'conditional_false',
                        'opcode': 'br_if'
                    })
            elif opcode == 'br_table':
                labels = last['operands'].get('labels', [])
                default = last['operands'].get('default', 0)
                for idx, rel in enumerate(labels):
                    target = self._resolve_branch_target(block, rel, label_map, block_by_label_start, blocks)
                    if target:
                        edges.append({
                            'from': block_id,
                            'to': target,
                            'type': f'table_branch_{idx}',
                            'opcode': 'br_table'
                        })
                default_target = self._resolve_branch_target(block, default, label_map, block_by_label_start, blocks)
                if default_target:
                    edges.append({
                        'from': block_id,
                        'to': default_target,
                        'type': 'table_default',
                        'opcode': 'br_table'
                    })
            elif opcode == 'return':
                edges.append({
                    'from': block_id,
                    'to': 'EXIT',
                    'type': 'return',
                    'opcode': 'return'
                })
            elif opcode == 'end':
                if block['labels_end']:
                    for label_id in block['labels_end']:
                        info = label_map.get(label_id)
                        if info and info['end_idx'] is not None:
                            end_block = block_by_instr.get(info['end_idx'])
                            if end_block and end_block['id'] != block_id:
                                edges.append({
                                    'from': block_id,
                                    'to': end_block['id'],
                                    'type': 'label_end',
                                    'label': f'$label{label_id}'
                                })
                fallthrough = self._get_next_block(block, blocks)
                if fallthrough and not block.get('ends_with_branch') and not block.get('ends_with_return'):
                    edges.append({
                        'from': block_id,
                        'to': fallthrough['id'],
                        'type': 'fallthrough'
                    })
            elif opcode == 'if':
                block_idx = next((i for i, b in enumerate(blocks) if b['id'] == block_id), -1)
                has_else = False
                else_block = None
                if block_idx + 1 < len(blocks):
                    next_b = blocks[block_idx + 1]
                    if next_b.get('type') == 'else':
                        has_else = True
                        else_block = next_b
                if has_else and else_block:
                    edges.append({
                        'from': block_id,
                        'to': else_block['id'],
                        'type': 'conditional_false',
                        'opcode': 'if'
                    })
                fallthrough = self._get_next_block(block, blocks)
                if fallthrough:
                    edges.append({
                        'from': block_id,
                        'to': fallthrough['id'],
                        'type': 'conditional_true',
                        'opcode': 'if'
                    })
            elif opcode == 'else':
                fallthrough = self._get_next_block(block, blocks)
                if fallthrough:
                    edges.append({
                        'from': block_id,
                        'to': fallthrough['id'],
                        'type': 'fallthrough'
                    })
            elif opcode in ('block', 'loop'):
                fallthrough = self._get_next_block(block, blocks)
                if fallthrough:
                    edges.append({
                        'from': block_id,
                        'to': fallthrough['id'],
                        'type': 'structure_entry'
                    })
            else:
                fallthrough = self._get_next_block(block, blocks)
                if fallthrough and not block.get('ends_with_branch') and not block.get('ends_with_return'):
                    edges.append({
                        'from': block_id,
                        'to': fallthrough['id'],
                        'type': 'fallthrough'
                    })

        return edges

    def _resolve_branch_target(self, current_block: dict, relative: int, label_map: dict,
                                 block_by_label_start: dict, blocks: list) -> str:
        active_labels = []
        for label_id, info in label_map.items():
            if (info['instr_idx'] <= current_block['instruction_start'] and
                info['end_idx'] is not None and info['end_idx'] >= current_block['instruction_end']):
                active_labels.append((label_id, info))

        active_labels.sort(key=lambda x: x[1]['instr_idx'], reverse=True)

        if 0 <= relative < len(active_labels):
            target_label_id, target_info = active_labels[relative]
            target_block = block_by_label_start.get(target_label_id)
            if target_block:
                if target_info['type'] == 'loop':
                    return target_block['id']
                else:
                    if target_info['end_idx'] is not None:
                        for block in blocks:
                            if block['instruction_start'] <= target_info['end_idx'] <= block['instruction_end']:
                                block_idx = next((i for i, b in enumerate(blocks) if b['id'] == block['id']), -1)
                                if block_idx + 1 < len(blocks):
                                    return blocks[block_idx + 1]['id']
                                break
            return None
        return None

    def _get_next_block(self, current_block: dict, blocks: list) -> dict:
        idx = next((i for i, b in enumerate(blocks) if b['id'] == current_block['id']), -1)
        if idx != -1 and idx + 1 < len(blocks):
            return blocks[idx + 1]
        return None

    def _generate_dot(self, blocks: list, edges: list, func_idx: int) -> str:
        dot_lines = [
            f'digraph function_{func_idx} {{',
            '  rankdir=TD;',
            '  node [shape=box, style=filled, fillcolor=lightgray, fontname="Courier"];',
            '  edge [fontname="Courier"];',
            ''
        ]

        dot_lines.append('  ENTRY [shape=ellipse, fillcolor=palegreen];')
        dot_lines.append('  EXIT [shape=ellipse, fillcolor=pink];')
        dot_lines.append('')

        if blocks:
            dot_lines.append(f'  ENTRY -> {blocks[0]["id"]};')
            dot_lines.append('')

        for block in blocks:
            label_lines = [f'<<b>{block["id"]}</b><br/>']
            if block.get('type'):
                label_lines.append(f'<i>[{block["type"]}]</i><br/>')
            label_lines.append('<font point-size="9">')
            for instr in block['instructions'][:8]:
                op = instr['opcode']
                if 'operands' in instr and instr['operands']:
                    label_lines.append(f'{op} ...<br/>')
                else:
                    label_lines.append(f'{op}<br/>')
            if len(block['instructions']) > 8:
                label_lines.append(f'... ({len(block["instructions"])} total)<br/>')
            label_lines.append('</font>>')

            color = 'lightgray'
            if block.get('type') == 'loop':
                color = 'lightblue'
            elif block.get('type') in ('if_cond', 'else'):
                color = 'lightyellow'
            elif block.get('ends_with_branch'):
                color = 'lightsalmon'
            elif block.get('ends_with_return'):
                color = 'pink'

            dot_lines.append(f'  {block["id"]} [fillcolor={color}, label={("".join(label_lines))}];')

        dot_lines.append('')

        edge_colors = {
            'unconditional': 'blue',
            'conditional_true': 'green',
            'conditional_false': 'red',
            'fallthrough': 'gray',
            'return': 'purple',
            'structure_entry': 'darkgray',
            'table_branch': 'orange',
            'table_default': 'darkorange',
            'label_end': 'darkgray'
        }

        for edge in edges:
            edge_type = edge.get('type', 'fallthrough')
            color = edge_colors.get(edge_type.split('_')[0] if '_' in edge_type else edge_type, 'black')
            style = 'dashed' if 'conditional' in edge_type or 'table' in edge_type else 'solid'
            label = f' [label="{edge_type}", color={color}, style={style}]'
            dot_lines.append(f'  {edge["from"]} -> {edge["to"]}{label};')

        dot_lines.append('}')
        return '\n'.join(dot_lines)
