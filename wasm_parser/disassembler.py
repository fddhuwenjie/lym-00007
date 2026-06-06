from .constants import BLOCK_TYPES, TYPE_CODES


class Disassembler:
    def __init__(self, parser):
        self.parser = parser

    def format_operand(self, instr: dict) -> str:
        operands = instr['operands']
        optype = instr['operand_type']

        if optype == 'none':
            return ''
        elif optype == 'blocktype':
            bt = operands.get('blocktype', {})
            if bt.get('type') == 'empty':
                return ''
            elif bt.get('type') == 'typeidx':
                return f'(type {bt.get("index")})'
            else:
                return f'(result {bt.get("type")})'
        elif optype == 'labelidx':
            return str(operands.get('label_index', 0))
        elif optype == 'labelidx_list':
            labels = operands.get('labels', [])
            default = operands.get('default', 0)
            return ' '.join(str(l) for l in labels) + ' ' + str(default)
        elif optype == 'funcidx':
            return str(operands.get('function_index', 0))
        elif optype == 'typeidx:tableidx':
            return f'{operands.get("type_index", 0)} {operands.get("table_index", 0)}'
        elif optype == 'localidx':
            return str(operands.get('local_index', 0))
        elif optype == 'globalidx':
            return str(operands.get('global_index', 0))
        elif optype == 'tableidx':
            return str(operands.get('table_index', 0))
        elif optype == 'memarg':
            align = operands.get('align', 0)
            offset = operands.get('offset', 0)
            parts = []
            if offset != 0:
                parts.append(f'offset={offset}')
            if align != 0:
                parts.append(f'align={2 ** align}')
            return ' '.join(parts)
        elif optype == 'i32':
            return str(operands.get('value', 0))
        elif optype == 'i64':
            return str(operands.get('value', 0))
        elif optype == 'f32':
            val = operands.get('value', 0.0)
            return self._format_float(val, 32)
        elif optype == 'f64':
            val = operands.get('value', 0.0)
            return self._format_float(val, 64)
        elif optype == 'memidx':
            return str(operands.get('memory_index', 0))
        elif optype == 'memidx:dataidx':
            return f'{operands.get("memory_index", 0)} {operands.get("data_index", 0)}'
        elif optype == 'dataidx':
            return str(operands.get('data_index', 0))
        elif optype == 'memidx:memidx':
            return f'{operands.get("dest_index", 0)} {operands.get("source_index", 0)}'
        elif optype == 'tableidx:elemidx':
            return f'{operands.get("table_index", 0)} {operands.get("elem_index", 0)}'
        elif optype == 'elemidx':
            return str(operands.get('elem_index', 0))
        elif optype == 'tableidx:tableidx':
            return f'{operands.get("dest_index", 0)} {operands.get("source_index", 0)}'
        elif optype == 'reftype':
            return operands.get('ref_type', '')
        elif optype == 'v128':
            val = operands.get('value', [])
            return ' '.join(f'0x{b:02x}' for b in val)
        elif optype == 'shuffle':
            lanes = operands.get('lanes', [])
            return ' '.join(str(l) for l in lanes)
        elif optype == 'lane':
            return str(operands.get('lane', 0))
        else:
            return str(operands)

    def _format_float(self, val: float, bits: int) -> str:
        import math
        if math.isnan(val):
            return 'nan'
        if math.isinf(val):
            return 'inf' if val > 0 else '-inf'
        if val == 0.0:
            return '-0.0' if str(val).startswith('-') else '0.0'
        return repr(val)

    def disassemble_function(self, func_idx: int, indent_size: int = 2) -> dict:
        fn = self.parser.get_function_by_index(func_idx)
        if not fn:
            return {'error': f'Function {func_idx} not found'}

        if fn.get('is_import', False):
            return {
                'function_index': func_idx,
                'is_import': True,
                'module': fn.get('module'),
                'name': fn.get('name'),
                'wat': f'(import "{fn.get("module")}" "{fn.get("name")}" (func ${func_idx} (type {fn.get("type_index")})))'
            }

        types = self.parser.get_type_signatures()
        type_idx = fn.get('type_index', 0)
        func_type = None
        for t in types:
            if t['index'] == type_idx:
                func_type = t
                break

        code = fn.get('code', {})
        instructions = code.get('instructions', [])
        locals = code.get('locals', [])

        lines = []
        indent = 0
        label_stack = []
        label_counter = 0

        header = f'(func ${func_idx}'
        if func_type:
            params = ' '.join(f'(param {p})' for p in func_type['params'])
            results = ' '.join(f'(result {r})' for r in func_type['results'])
            if params:
                header += f' {params}'
            if results:
                header += f' {results}'
        lines.append(header)

        for local in locals:
            for _ in range(local['count']):
                lines.append(' ' * indent_size + f'(local {local["type"]})')

        for instr in instructions:
            opcode = instr['opcode']
            operand_str = self.format_operand(instr)

            if opcode == 'end':
                if label_stack:
                    label_info = label_stack.pop()
                    if label_info['type'] == 'if':
                        indent = max(0, indent - 1)
                        lines.append(' ' * ((indent + 1) * indent_size) + ')')
                    indent = max(0, indent - 1)
                    lines.append(' ' * ((indent + 1) * indent_size) + ')')
                continue

            prefix = ' ' * ((indent + 1) * indent_size)

            if opcode == 'block':
                label_id = label_counter
                label_counter += 1
                label_stack.append({'type': 'block', 'id': label_id, 'start_offset': instr['offset']})
                bt = instr['operands'].get('blocktype', {})
                result_str = ''
                if bt.get('type') not in ('empty', 'typeidx'):
                    result_str = f' (result {bt.get("type")})'
                elif bt.get('type') == 'typeidx':
                    result_str = f' (type {bt.get("index")})'
                lines.append(prefix + f'(block $label{label_id}{result_str}')
                indent += 1
            elif opcode == 'loop':
                label_id = label_counter
                label_counter += 1
                label_stack.append({'type': 'loop', 'id': label_id, 'start_offset': instr['offset']})
                bt = instr['operands'].get('blocktype', {})
                result_str = ''
                if bt.get('type') not in ('empty', 'typeidx'):
                    result_str = f' (result {bt.get("type")})'
                lines.append(prefix + f'(loop $label{label_id}{result_str}')
                indent += 1
            elif opcode == 'if':
                label_id = label_counter
                label_counter += 1
                label_stack.append({'type': 'if', 'id': label_id, 'start_offset': instr['offset'], 'has_else': False})
                bt = instr['operands'].get('blocktype', {})
                result_str = ''
                if bt.get('type') not in ('empty', 'typeidx'):
                    result_str = f' (result {bt.get("type")})'
                lines.append(prefix + f'(if $label{label_id}{result_str}')
                indent += 1
                lines.append(' ' * ((indent + 1) * indent_size) + '(then')
                indent += 1
            elif opcode == 'else':
                if label_stack and label_stack[-1]['type'] == 'if':
                    label_stack[-1]['has_else'] = True
                indent = max(0, indent - 1)
                lines.append(' ' * ((indent + 1) * indent_size) + ')')
                lines.append(' ' * ((indent + 1) * indent_size) + '(else')
                indent += 1
            elif opcode == 'br':
                target = instr['operands'].get('label_index', 0)
                rel_target = self._resolve_relative_target(label_stack, target)
                if rel_target is not None:
                    lines.append(prefix + f'{opcode} $label{rel_target}')
                else:
                    lines.append(prefix + f'{opcode} {operand_str}')
            elif opcode == 'br_if':
                target = instr['operands'].get('label_index', 0)
                rel_target = self._resolve_relative_target(label_stack, target)
                if rel_target is not None:
                    lines.append(prefix + f'{opcode} $label{rel_target}')
                else:
                    lines.append(prefix + f'{opcode} {operand_str}')
            elif opcode == 'br_table':
                labels = instr['operands'].get('labels', [])
                default = instr['operands'].get('default', 0)
                targets = []
                for l in labels:
                    t = self._resolve_relative_target(label_stack, l)
                    targets.append(f'$label{t}' if t is not None else str(l))
                default_t = self._resolve_relative_target(label_stack, default)
                targets.append(f'$label{default_t}' if default_t is not None else str(default))
                lines.append(prefix + f'{opcode} {" ".join(targets)}')
            elif opcode in ('call', 'call_indirect'):
                if opcode == 'call':
                    target = instr['operands'].get('function_index', 0)
                    lines.append(prefix + f'{opcode} ${target}')
                else:
                    ti = instr['operands'].get('type_index', 0)
                    tai = instr['operands'].get('table_index', 0)
                    lines.append(prefix + f'{opcode} (type {ti})')
            elif opcode in ('local.get', 'local.set', 'local.tee'):
                idx = instr['operands'].get('local_index', 0)
                lines.append(prefix + f'{opcode} $var{idx}')
            elif opcode in ('global.get', 'global.set'):
                idx = instr['operands'].get('global_index', 0)
                lines.append(prefix + f'{opcode} $global{idx}')
            elif opcode in ('i32.const', 'i64.const', 'f32.const', 'f64.const'):
                lines.append(prefix + f'{opcode} {operand_str}')
            elif opcode == 'v128.const':
                lines.append(prefix + f'{opcode} i32x4 {operand_str}')
            elif opcode == 'ref.null':
                lines.append(prefix + f'{opcode} {operand_str}')
            elif opcode == 'ref.func':
                idx = instr['operands'].get('function_index', 0)
                lines.append(prefix + f'{opcode} ${idx}')
            elif opcode == 'i8x16.shuffle':
                lines.append(prefix + f'{opcode} {operand_str}')
            else:
                if operand_str:
                    lines.append(prefix + f'{opcode} {operand_str}')
                else:
                    lines.append(prefix + opcode)

        lines.append(')')

        return {
            'function_index': func_idx,
            'is_import': False,
            'type_index': type_idx,
            'locals': locals,
            'instruction_count': len(instructions),
            'wat': '\n'.join(lines)
        }

    def _resolve_relative_target(self, label_stack: list, relative: int) -> int:
        if not label_stack:
            return None
        pos = len(label_stack) - 1 - relative
        if 0 <= pos < len(label_stack):
            return label_stack[pos]['id']
        return None

    def disassemble_module(self) -> dict:
        types = self.parser.get_type_signatures()
        imports = self.parser.get_imports()
        exports = self.parser.get_exports()
        functions = self.parser.get_functions()

        wat_lines = ['(module']

        for imp in imports:
            kind = imp['kind']
            desc = imp['description']
            if kind == 'func':
                wat_lines.append(f'  (import "{imp["module"]}" "{imp["name"]}" (func ${imp["index"]} (type {desc["type_index"]})))')

        for t in types:
            params = ' '.join(f'(param {p})' for p in t['params'])
            results = ' '.join(f'(result {r})' for r in t['results'])
            type_str = f'  (type ${t["index"]} (func'
            if params:
                type_str += f' {params}'
            if results:
                type_str += f' {results}'
            type_str += '))'
            wat_lines.append(type_str)

        tables = self.parser.get_tables()
        for tbl in tables:
            limits = tbl['limits']
            lim_str = str(limits['min'])
            if limits['max'] is not None:
                lim_str += f' {limits["max"]}'
            wat_lines.append(f'  (table ${tbl["index"]} {lim_str} {tbl["elem_type"]})')

        memories = self.parser.get_memories()
        for mem in memories:
            limits = mem['limits']
            lim_str = str(limits['min'])
            if limits['max'] is not None:
                lim_str += f' {limits["max"]}'
            wat_lines.append(f'  (memory ${mem["index"]} {lim_str})')

        globals_list = self.parser.get_globals()
        for g in globals_list:
            mut_str = ' (mut ' + g['type'] + ')' if g['mutable'] else ' ' + g['type']
            init_str = self._expression_to_wat(g['init_expression'], 2)
            wat_lines.append(f'  (global ${g["index"]}{mut_str}{init_str})')

        for exp in exports:
            wat_lines.append(f'  (export "{exp["name"]}" ({exp["kind"]} ${exp["index_target"]}))')

        for fn in functions:
            if not fn.get('is_import', False):
                dis = self.disassemble_function(fn['index'])
                wat_lines.append('')
                for line in dis['wat'].split('\n'):
                    wat_lines.append('  ' + line if line.strip() else line)

        wat_lines.append(')')

        return {
            'wat': '\n'.join(wat_lines),
            'function_count': len(functions),
            'type_count': len(types),
            'import_count': len(imports),
            'export_count': len(exports)
        }

    def _expression_to_wat(self, expr: list, indent: int = 0) -> str:
        parts = []
        for instr in expr:
            opcode = instr['opcode']
            if opcode == 'end':
                continue
            operand = self.format_operand(instr)
            if operand:
                parts.append(f'({opcode} {operand})')
            else:
                parts.append(f'({opcode})')
        return ' ' + ' '.join(parts) if parts else ''
