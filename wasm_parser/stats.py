from collections import Counter


class ModuleStats:
    def __init__(self, parser):
        self.parser = parser
        self._stats = self._compute()

    def _compute(self) -> dict:
        stats = {}

        sections = self.parser.get_sections_overview()
        stats['binary_size'] = len(self.parser.raw_data)
        stats['section_count'] = len(sections)

        section_counts = Counter(s['name'] for s in sections)
        stats['sections_by_type'] = dict(section_counts)

        types = self.parser.get_type_signatures()
        stats['type_count'] = len(types)

        imports = self.parser.get_imports()
        stats['import_count'] = len(imports)
        stats['imports_by_kind'] = dict(Counter(imp['kind'] for imp in imports))

        exports = self.parser.get_exports()
        stats['export_count'] = len(exports)
        stats['exports_by_kind'] = dict(Counter(exp['kind'] for exp in exports))

        functions = self.parser.get_functions()
        import_funcs = [f for f in functions if f.get('is_import', False)]
        local_funcs = [f for f in functions if not f.get('is_import', False)]
        stats['function_count'] = len(functions)
        stats['imported_function_count'] = len(import_funcs)
        stats['local_function_count'] = len(local_funcs)

        tables = self.parser.get_tables()
        stats['table_count'] = len(tables)

        memories = self.parser.get_memories()
        stats['memory_count'] = len(memories)
        stats['total_memory_pages'] = sum(m.get('pages', 0) for m in memories)
        stats['total_memory_bytes'] = stats['total_memory_pages'] * 65536

        globals_list = self.parser.get_globals()
        stats['global_count'] = len(globals_list)
        stats['mutable_global_count'] = sum(1 for g in globals_list if g.get('mutable', False))

        total_instrs = 0
        opcode_counts = Counter()
        has_simd = False
        has_ref_types = False
        has_gc = False
        has_multi_value = False
        has_bulk_memory = False
        has_sign_ext = False
        has_nontrapping_fptoint = False

        for fn in local_funcs:
            code = fn.get('code', {})
            instrs = code.get('instructions', [])
            total_instrs += len(instrs)

            for instr in instrs:
                opcode = instr['opcode']
                opcode_counts[opcode] += 1

                if instr.get('is_simd', False):
                    has_simd = True
                elif instr.get('is_extended', False):
                    if opcode.startswith('memory.') or opcode.startswith('data.') or opcode.startswith('table.'):
                        has_bulk_memory = True
                    elif opcode in ('i32.extend8_s', 'i32.extend16_s', 'i64.extend8_s', 'i64.extend16_s', 'i64.extend32_s'):
                        has_sign_ext = True
                    elif 'trunc_sat' in opcode:
                        has_nontrapping_fptoint = True

                if opcode in ('ref.null', 'ref.is_null', 'ref.func'):
                    has_ref_types = True

        stats['total_instruction_count'] = total_instrs
        stats['average_instructions_per_function'] = round(total_instrs / len(local_funcs), 2) if local_funcs else 0

        opcode_top = sorted(opcode_counts.items(), key=lambda x: (-x[1], x[0]))[:15]
        stats['opcode_top_15'] = [
            {'opcode': op, 'count': cnt, 'percentage': round(cnt / total_instrs * 100, 2) if total_instrs > 0 else 0}
            for op, cnt in opcode_top
        ]

        type_usage = Counter()
        for fn in functions:
            type_idx = fn.get('type_index')
            if type_idx is not None:
                for t in types:
                    if t['index'] == type_idx:
                        sig = t['signature']
                        type_usage[sig] += 1
                        break
        stats['type_usage'] = dict(type_usage)

        stats['features'] = {
            'simd': has_simd,
            'reference_types': has_ref_types,
            'gc': has_gc,
            'multi_value': has_multi_value,
            'bulk_memory': has_bulk_memory,
            'sign_extension': has_sign_ext,
            'nontrapping_fptoint': has_nontrapping_fptoint,
        }

        code_section = next((s for s in sections if s['name'] == 'Code'), None)
        data_section = next((s for s in sections if s['name'] == 'Data'), None)
        stats['code_section_size'] = code_section['size'] if code_section else 0
        stats['data_section_size'] = data_section['size'] if data_section else 0
        stats['code_density'] = round(stats['code_section_size'] / stats['binary_size'] * 100, 2) if stats['binary_size'] > 0 else 0

        data_segments = self.parser.parsed_sections.get('data', {}).get('data_segments', [])
        stats['data_segment_count'] = len(data_segments)
        stats['total_data_size'] = sum(d.get('size', 0) for d in data_segments)

        start_section = self.parser.parsed_sections.get('start')
        stats['has_start_function'] = start_section is not None
        if start_section:
            stats['start_function_index'] = start_section.get('start_function')

        element_segments = self.parser.parsed_sections.get('element', {}).get('elements', [])
        stats['element_segment_count'] = len(element_segments)

        return stats

    def get(self) -> dict:
        return self._stats

    def get_summary(self) -> str:
        s = self._stats
        lines = [
            '=' * 50,
            'WebAssembly Module Statistics',
            '=' * 50,
            f'Binary size:          {s["binary_size"]} bytes',
            f'Sections:             {s["section_count"]}',
            f'Types:                {s["type_count"]}',
            f'Imports:              {s["import_count"]} ({s["imported_function_count"]} functions)',
            f'Exports:              {s["export_count"]}',
            f'Functions:            {s["function_count"]} ({s["local_function_count"]} local)',
            f'Tables:               {s["table_count"]}',
            f'Memories:             {s["memory_count"]} ({s["total_memory_pages"]} pages, {s["total_memory_bytes"]} bytes)',
            f'Globals:              {s["global_count"]} ({s["mutable_global_count"]} mutable)',
            f'Data segments:        {s["data_segment_count"]} ({s["total_data_size"]} bytes)',
            f'Total instructions:   {s["total_instruction_count"]}',
            f'Avg instrs/function:  {s["average_instructions_per_function"]}',
            '',
            'Features:',
        ]

        for feat, enabled in s['features'].items():
            marker = '✓' if enabled else '✗'
            lines.append(f'  {marker} {feat}')

        lines.append('')
        lines.append('Top 5 Opcodes:')
        for i, op in enumerate(s['opcode_top_15'][:5], 1):
            lines.append(f'  {i}. {op["opcode"]}: {op["count"]} ({op["percentage"]}%)')

        return '\n'.join(lines)
