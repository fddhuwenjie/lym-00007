class CallGraphAnalyzer:
    def __init__(self, parser):
        self.parser = parser

    def build_call_graph(self) -> dict:
        functions = self.parser.get_functions()
        exports = self.parser.get_exports()

        exported_funcs = set()
        for exp in exports:
            if exp['kind'] == 'func':
                exported_funcs.add(exp['index_target'])

        nodes = []
        func_index_to_name = {}
        for fn in functions:
            idx = fn['index']
            is_import = fn.get('is_import', False)
            node = {
                'index': idx,
                'is_import': is_import,
                'is_exported': idx in exported_funcs,
                'is_recursive': False,
            }
            if is_import:
                node['name'] = f"{fn.get('module', '?')}.{fn.get('name', '?')}"
                node['module'] = fn.get('module', '?')
                node['symbol'] = fn.get('name', '?')
            else:
                node['name'] = f"func_{idx}"
            nodes.append(node)
            func_index_to_name[idx] = node['name']

        edges = []
        adjacency = {}
        for fn in functions:
            idx = fn['index']
            adjacency[idx] = []
            if fn.get('is_import', False):
                continue

            instructions = self.parser.get_function_instructions(idx)
            for instr in instructions:
                opcode = instr['opcode']
                offset = instr['offset']

                if opcode == 'call':
                    target_idx = instr['operands'].get('function_index', 0)
                    edges.append({
                        'type': 'call',
                        'caller': idx,
                        'callee': target_idx,
                        'caller_name': func_index_to_name.get(idx, f'func_{idx}'),
                        'callee_name': func_index_to_name.get(target_idx, f'func_{target_idx}'),
                        'offset': offset,
                    })
                    adjacency[idx].append(target_idx)
                elif opcode == 'call_indirect':
                    table_idx = instr['operands'].get('table_index', 0)
                    virtual_target = f'(via table {table_idx})'
                    edges.append({
                        'type': 'call_indirect',
                        'caller': idx,
                        'callee': virtual_target,
                        'caller_name': func_index_to_name.get(idx, f'func_{idx}'),
                        'callee_name': virtual_target,
                        'offset': offset,
                        'table_index': table_idx,
                    })

        sccs = self._tarjan_scc(adjacency, [fn['index'] for fn in functions])

        recursive_funcs = set()
        for scc in sccs:
            if len(scc) > 1:
                for f_idx in scc:
                    recursive_funcs.add(f_idx)
            elif len(scc) == 1:
                f_idx = scc[0]
                if f_idx in adjacency.get(f_idx, []):
                    recursive_funcs.add(f_idx)

        for node in nodes:
            if node['index'] in recursive_funcs:
                node['is_recursive'] = True

        recursive_sets = []
        for scc in sccs:
            if len(scc) > 1 or (len(scc) == 1 and scc[0] in adjacency.get(scc[0], [])):
                scc_members = []
                for f_idx in sorted(scc):
                    scc_members.append({
                        'index': f_idx,
                        'name': func_index_to_name.get(f_idx, f'func_{f_idx}')
                    })
                recursive_sets.append({
                    'size': len(scc),
                    'members': scc_members
                })

        dot = self._generate_dot(nodes, edges, recursive_funcs)

        return {
            'nodes': nodes,
            'edges': edges,
            'node_count': len(nodes),
            'edge_count': len(edges),
            'call_edge_count': sum(1 for e in edges if e['type'] == 'call'),
            'call_indirect_edge_count': sum(1 for e in edges if e['type'] == 'call_indirect'),
            'strongly_connected_components': [
                {
                    'size': len(scc),
                    'members': [
                        {'index': idx, 'name': func_index_to_name.get(idx, f'func_{idx}')}
                        for idx in sorted(scc)
                    ]
                }
                for scc in sccs
            ],
            'recursive_function_sets': recursive_sets,
            'recursive_function_count': len(recursive_funcs),
            'dot_format': dot,
            'graphviz_render_hint': 'Save to .dot file and run: dot -Tpng callgraph.dot -o callgraph.png'
        }

    def _tarjan_scc(self, adjacency: dict, vertices: list) -> list:
        index_counter = [0]
        stack = []
        lowlinks = {}
        index = {}
        on_stack = {}
        result = []

        def strongconnect(v):
            index[v] = index_counter[0]
            lowlinks[v] = index_counter[0]
            index_counter[0] += 1
            stack.append(v)
            on_stack[v] = True

            for w in adjacency.get(v, []):
                if w not in index:
                    strongconnect(w)
                    lowlinks[v] = min(lowlinks[v], lowlinks[w])
                elif on_stack.get(w, False):
                    lowlinks[v] = min(lowlinks[v], index[w])

            if lowlinks[v] == index[v]:
                scc = []
                while True:
                    w = stack.pop()
                    on_stack[w] = False
                    scc.append(w)
                    if w == v:
                        break
                result.append(scc)

        for v in vertices:
            if v not in index:
                strongconnect(v)

        return result

    def _generate_dot(self, nodes: list, edges: list, recursive_funcs: set) -> str:
        dot_lines = [
            'digraph call_graph {',
            '  rankdir=LR;',
            '  node [shape=box, style=filled, fillcolor=white, fontname="Courier"];',
            '  edge [fontname="Courier"];',
            ''
        ]

        for node in nodes:
            idx = node['index']
            name = node['name']
            is_import = node.get('is_import', False)
            is_exported = node.get('is_exported', False)
            is_recursive = node.get('is_recursive', False)

            label_parts = [f'<<b>{name}</b><br/>']
            label_parts.append(f'index: {idx}<br/>')
            if is_import:
                label_parts.append(f'<i>[import]</i><br/>')
            if is_exported:
                label_parts.append(f'<i>[exported]</i><br/>')
            if is_recursive:
                label_parts.append(f'<i>[recursive]</i>')
            label_parts.append('>')

            color = 'white'
            if is_import:
                color = 'lightblue'
            elif is_recursive:
                color = 'lightcoral'
            elif is_exported:
                color = 'lightgreen'

            shape = 'ellipse' if is_import else 'box'
            dot_lines.append(f'  "func_{idx}" [shape={shape}, fillcolor={color}, label={("".join(label_parts))}];')

        dot_lines.append('')

        for edge in edges:
            caller = edge['caller']
            callee = edge['callee']
            offset = edge['offset']
            edge_type = edge['type']

            if isinstance(callee, int):
                callee_ref = f'"func_{callee}"'
            else:
                callee_ref = f'"{callee}"'
                dot_lines.append(f'  "{callee}" [shape=note, fillcolor=khaki, label="<<b>{callee}</b><br/><i>indirect target</i>>"];')

            color = 'blue' if edge_type == 'call' else 'orange'
            style = 'solid' if edge_type == 'call' else 'dashed'
            label = f' [label="offset=0x{offset:x}", color={color}, style={style}, fontsize=10]'

            dot_lines.append(f'  "func_{caller}" -> {callee_ref}{label};')

        dot_lines.append('}')
        return '\n'.join(dot_lines)
