from .stream import WasmStream
from .constants import MAGIC, VERSION
from .sections import (
    parse_header, parse_sections,
    parse_type_section, parse_import_section, parse_function_section,
    parse_table_section, parse_memory_section, parse_global_section,
    parse_export_section, parse_start_section, parse_element_section,
    parse_code_section, parse_data_section, parse_data_count_section,
    parse_custom_section
)


class WasmParser:
    def __init__(self, data: bytes):
        self.raw_data = data
        self.stream = WasmStream(data)
        self.magic = None
        self.version = None
        self.sections = []
        self.parsed_sections = {}
        self._parse()

    def _parse(self):
        self.magic, self.version = parse_header(self.stream)

        if self.magic != MAGIC:
            raise ValueError(f"Invalid magic number: {self.magic.hex()}")

        self.sections = parse_sections(self.stream)

        for section in self.sections:
            section_id = section['id']
            payload_stream = WasmStream(self.raw_data[section['payload_offset']:section['payload_offset'] + section['payload_size']])

            try:
                if section_id == 1:
                    self.parsed_sections['type'] = parse_type_section(payload_stream, section['payload_size'])
                elif section_id == 2:
                    self.parsed_sections['import'] = parse_import_section(payload_stream, section['payload_size'])
                elif section_id == 3:
                    self.parsed_sections['function'] = parse_function_section(payload_stream, section['payload_size'])
                elif section_id == 4:
                    self.parsed_sections['table'] = parse_table_section(payload_stream, section['payload_size'])
                elif section_id == 5:
                    self.parsed_sections['memory'] = parse_memory_section(payload_stream, section['payload_size'])
                elif section_id == 6:
                    self.parsed_sections['global'] = parse_global_section(payload_stream, section['payload_size'])
                elif section_id == 7:
                    self.parsed_sections['export'] = parse_export_section(payload_stream, section['payload_size'])
                elif section_id == 8:
                    self.parsed_sections['start'] = parse_start_section(payload_stream, section['payload_size'])
                elif section_id == 9:
                    self.parsed_sections['element'] = parse_element_section(payload_stream, section['payload_size'])
                elif section_id == 10:
                    self.parsed_sections['code'] = parse_code_section(payload_stream, section['payload_size'])
                elif section_id == 11:
                    self.parsed_sections['data'] = parse_data_section(payload_stream, section['payload_size'])
                elif section_id == 12:
                    self.parsed_sections['data_count'] = parse_data_count_section(payload_stream, section['payload_size'])
                elif section_id == 0:
                    if 'custom' not in self.parsed_sections:
                        self.parsed_sections['custom'] = []
                    self.parsed_sections['custom'].append(parse_custom_section(payload_stream, section['payload_size']))
            except Exception as e:
                self.parsed_sections[f'error_{section_id}'] = {'error': str(e)}

    def get_sections_overview(self) -> list:
        return [
            {
                'id': s['id'],
                'name': s['name'],
                'offset': s['offset'],
                'size': s['size'],
                'payload_offset': s['payload_offset'],
                'payload_size': s['payload_size']
            } for s in self.sections
        ]

    def get_type_signatures(self) -> list:
        type_section = self.parsed_sections.get('type', {'types': []})
        return type_section.get('types', [])

    def get_imports(self) -> list:
        import_section = self.parsed_sections.get('import', {'imports': []})
        return import_section.get('imports', [])

    def get_exports(self) -> list:
        export_section = self.parsed_sections.get('export', {'exports': []})
        return export_section.get('exports', [])

    def get_functions(self) -> list:
        imports = self.get_imports()
        import_funcs = [imp for imp in imports if imp['kind'] == 'func']

        functions = []

        for i, imp in enumerate(import_funcs):
            functions.append({
                'index': i,
                'type_index': imp['description']['type_index'],
                'is_import': True,
                'module': imp['module'],
                'name': imp['name']
            })

        func_section = self.parsed_sections.get('function', {'functions': []})
        code_section = self.parsed_sections.get('code', {'code': []})

        funcs = func_section.get('functions', [])
        code = code_section.get('code', [])

        import_count = len(import_funcs)
        for i, f in enumerate(funcs):
            fn = {
                'index': import_count + i,
                'type_index': f['type_index'],
                'is_import': False
            }
            if i < len(code):
                fn['code'] = code[i]
            functions.append(fn)

        return functions

    def get_tables(self) -> list:
        table_section = self.parsed_sections.get('table', {'tables': []})
        return table_section.get('tables', [])

    def get_memories(self) -> list:
        mem_section = self.parsed_sections.get('memory', {'memories': []})
        return mem_section.get('memories', [])

    def get_globals(self) -> list:
        global_section = self.parsed_sections.get('global', {'globals': []})
        return global_section.get('globals', [])

    def get_function_by_index(self, func_idx: int):
        functions = self.get_functions()
        for f in functions:
            if f['index'] == func_idx:
                return f
        return None

    def get_function_instructions(self, func_idx: int) -> list:
        fn = self.get_function_by_index(func_idx)
        if not fn or fn.get('is_import', False):
            return []
        return fn.get('code', {}).get('instructions', [])
