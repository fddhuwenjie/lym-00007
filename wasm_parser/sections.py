from .stream import WasmStream
from .constants import SECTION_NAMES, TYPE_CODES, IMPORT_KIND, EXPORT_KIND, OPCODES, MULTIBYTE_OPCODES, SIMD_OPCODES


def parse_header(stream: WasmStream) -> tuple:
    magic = stream.read_bytes(4)
    version = stream.read_bytes(4)
    return magic, version


def parse_sections(stream: WasmStream) -> list:
    sections = []
    while not stream.eof():
        section_start = stream.pos()
        section_id = stream.read_byte()
        section_size = stream.read_u32_leb128()
        payload_offset = stream.pos()
        payload = stream.read_bytes(section_size)

        section = {
            'id': section_id,
            'name': SECTION_NAMES.get(section_id, f'Unknown({section_id})'),
            'offset': section_start,
            'size': section_size + (stream.pos() - section_start - section_size),
            'payload_offset': payload_offset,
            'payload_size': section_size,
        }
        sections.append(section)

    return sections


def parse_type_section(stream: WasmStream, size: int) -> dict:
    start = stream.pos()
    type_count = stream.read_u32_leb128()
    types = []

    for i in range(type_count):
        form = stream.read_byte()
        if form != 0x60:
            raise ValueError(f"Invalid type form: {form}")

        param_count = stream.read_u32_leb128()
        params = []
        for _ in range(param_count):
            type_code = stream.read_byte()
            params.append(TYPE_CODES.get(type_code, f'unknown(0x{type_code:02X})'))

        result_count = stream.read_u32_leb128()
        results = []
        for _ in range(result_count):
            type_code = stream.read_byte()
            results.append(TYPE_CODES.get(type_code, f'unknown(0x{type_code:02X})'))

        types.append({
            'index': i,
            'params': params,
            'results': results,
            'signature': f"({', '.join(params)}) -> ({', '.join(results) if results else ''})"
        })

    return {'count': type_count, 'types': types}


def parse_import_section(stream: WasmStream, size: int) -> dict:
    import_count = stream.read_u32_leb128()
    imports = []

    for i in range(import_count):
        module = stream.read_name()
        name = stream.read_name()
        kind = stream.read_byte()
        kind_name = IMPORT_KIND.get(kind, f'unknown({kind})')

        desc = {}
        if kind == 0:
            desc['type_index'] = stream.read_u32_leb128()
        elif kind == 1:
            et = stream.read_byte()
            lim_min = stream.read_u32_leb128()
            has_max = stream.peek_byte() & 0x01
            lim_max = None
            if has_max:
                lim_max = stream.read_u32_leb128()
            desc['elem_type'] = TYPE_CODES.get(et, f'unknown(0x{et:02X})')
            desc['limits'] = {'min': lim_min, 'max': lim_max}
        elif kind == 2:
            lim_min = stream.read_u32_leb128()
            has_max = stream.peek_byte() & 0x01
            lim_max = None
            if has_max:
                lim_max = stream.read_u32_leb128()
            desc['limits'] = {'min': lim_min, 'max': lim_max}
        elif kind == 3:
            gt = stream.read_byte()
            mutable = stream.read_byte()
            desc['type'] = TYPE_CODES.get(gt, f'unknown(0x{gt:02X})')
            desc['mutable'] = bool(mutable)

        imports.append({
            'index': i,
            'module': module,
            'name': name,
            'kind': kind_name,
            'description': desc
        })

    return {'count': import_count, 'imports': imports}


def parse_function_section(stream: WasmStream, size: int) -> dict:
    func_count = stream.read_u32_leb128()
    functions = []

    for i in range(func_count):
        type_idx = stream.read_u32_leb128()
        functions.append({
            'index': i,
            'type_index': type_idx
        })

    return {'count': func_count, 'functions': functions}


def parse_table_section(stream: WasmStream, size: int) -> dict:
    table_count = stream.read_u32_leb128()
    tables = []

    for i in range(table_count):
        et = stream.read_byte()
        lim_min = stream.read_u32_leb128()
        has_max = stream.peek_byte() & 0x01
        lim_max = None
        if has_max:
            lim_max = stream.read_u32_leb128()

        tables.append({
            'index': i,
            'elem_type': TYPE_CODES.get(et, f'unknown(0x{et:02X})'),
            'limits': {'min': lim_min, 'max': lim_max}
        })

    return {'count': table_count, 'tables': tables}


def parse_memory_section(stream: WasmStream, size: int) -> dict:
    mem_count = stream.read_u32_leb128()
    memories = []

    for i in range(mem_count):
        lim_min = stream.read_u32_leb128()
        has_max = stream.peek_byte() & 0x01
        lim_max = None
        if has_max:
            lim_max = stream.read_u32_leb128()

        memories.append({
            'index': i,
            'limits': {'min': lim_min, 'max': lim_max},
            'pages': lim_min
        })

    return {'count': mem_count, 'memories': memories}


def parse_global_section(stream: WasmStream, size: int) -> dict:
    global_count = stream.read_u32_leb128()
    globals_list = []

    for i in range(global_count):
        gt = stream.read_byte()
        mutable = stream.read_byte()
        init_expr = parse_expression(stream)

        globals_list.append({
            'index': i,
            'type': TYPE_CODES.get(gt, f'unknown(0x{gt:02X})'),
            'mutable': bool(mutable),
            'init_expression': init_expr
        })

    return {'count': global_count, 'globals': globals_list}


def parse_export_section(stream: WasmStream, size: int) -> dict:
    export_count = stream.read_u32_leb128()
    exports = []

    for i in range(export_count):
        name = stream.read_name()
        kind = stream.read_byte()
        idx = stream.read_u32_leb128()
        kind_name = EXPORT_KIND.get(kind, f'unknown({kind})')

        exports.append({
            'index': i,
            'name': name,
            'kind': kind_name,
            'index_target': idx
        })

    return {'count': export_count, 'exports': exports}


def parse_start_section(stream: WasmStream, size: int) -> dict:
    func_idx = stream.read_u32_leb128()
    return {'start_function': func_idx}


def parse_element_section(stream: WasmStream, size: int) -> dict:
    elem_count = stream.read_u32_leb128()
    elements = []

    for i in range(elem_count):
        elem_type = stream.read_u32_leb128()
        if elem_type == 0:
            table_idx = 0
            offset = parse_expression(stream)
            func_count = stream.read_u32_leb128()
            func_indices = [stream.read_u32_leb128() for _ in range(func_count)]
            elements.append({
                'index': i,
                'type': elem_type,
                'table_index': table_idx,
                'offset': offset,
                'functions': func_indices
            })
        else:
            elements.append({
                'index': i,
                'type': elem_type,
                'note': 'Complex element type, full parsing omitted'
            })
            stream.read_bytes(size - (stream.pos() - (size - stream.read_bytes(size).pos())))

    return {'count': elem_count, 'elements': elements}


def parse_code_section(stream: WasmStream, size: int) -> dict:
    code_count = stream.read_u32_leb128()
    code_entries = []

    for i in range(code_count):
        func_size = stream.read_u32_leb128()
        func_start = stream.pos()

        local_count = stream.read_u32_leb128()
        locals = []
        for _ in range(local_count):
            lc = stream.read_u32_leb128()
            lt = stream.read_byte()
            locals.append({
                'count': lc,
                'type': TYPE_CODES.get(lt, f'unknown(0x{lt:02X})')
            })

        body_start = stream.pos()
        body = []
        while stream.pos() < func_start + func_size:
            instr = parse_instruction(stream)
            body.append(instr)
            if instr['opcode'] == 'end' and stream.pos() >= func_start + func_size:
                break

        code_entries.append({
            'index': i,
            'size': func_size,
            'locals': locals,
            'local_count': sum(l['count'] for l in locals),
            'body_offset': body_start,
            'body_size': func_start + func_size - body_start,
            'instructions': body
        })

    return {'count': code_count, 'code': code_entries}


def parse_data_section(stream: WasmStream, size: int) -> dict:
    data_count = stream.read_u32_leb128()
    data_segments = []

    for i in range(data_count):
        data_flags = stream.read_u32_leb128()
        if data_flags == 0:
            memory_idx = 0
            offset = parse_expression(stream)
            data_len = stream.read_u32_leb128()
            data = stream.read_bytes(data_len)
            data_segments.append({
                'index': i,
                'memory_index': memory_idx,
                'offset': offset,
                'data': list(data),
                'size': data_len
            })
        elif data_flags == 1:
            data_len = stream.read_u32_leb128()
            data = stream.read_bytes(data_len)
            data_segments.append({
                'index': i,
                'mode': 'passive',
                'data': list(data),
                'size': data_len
            })
        else:
            memory_idx = stream.read_u32_leb128()
            offset = parse_expression(stream)
            data_len = stream.read_u32_leb128()
            data = stream.read_bytes(data_len)
            data_segments.append({
                'index': i,
                'memory_index': memory_idx,
                'offset': offset,
                'data': list(data),
                'size': data_len
            })

    return {'count': data_count, 'data_segments': data_segments}


def parse_data_count_section(stream: WasmStream, size: int) -> dict:
    count = stream.read_u32_leb128()
    return {'count': count}


def parse_custom_section(stream: WasmStream, size: int) -> dict:
    name = stream.read_name()
    remaining = size - (stream.pos() - (stream.pos() - len(name.encode('utf-8')) - 1))
    data = stream.read_bytes(remaining) if remaining > 0 else b''
    return {
        'name': name,
        'data_size': len(data),
        'data': list(data[:32])
    }


def parse_expression(stream: WasmStream) -> list:
    instrs = []
    while True:
        instr = parse_instruction(stream)
        instrs.append(instr)
        if instr['opcode'] == 'end':
            break
    return instrs


def parse_instruction(stream: WasmStream) -> dict:
    offset = stream.pos()
    opcode_byte = stream.read_byte()

    if opcode_byte == 0xFC:
        sub_opcode = stream.read_u32_leb128()
        opcode_info = MULTIBYTE_OPCODES.get(sub_opcode, (f'unknown_mb_0x{sub_opcode:02X}', 'none'))
        opcode_name, operand_type = opcode_info
        is_extended = True
        is_simd = False
        full_opcode = f'0xFC{sub_opcode:02X}'
    elif opcode_byte == 0xFD:
        sub_opcode = stream.read_u32_leb128()
        opcode_info = SIMD_OPCODES.get(sub_opcode, (f'unknown_simd_0x{sub_opcode:02X}', 'none'))
        opcode_name, operand_type = opcode_info
        is_extended = True
        is_simd = True
        full_opcode = f'0xFD{sub_opcode:02X}'
    else:
        opcode_info = OPCODES.get(opcode_byte, (f'unknown_0x{opcode_byte:02X}', 'none'))
        opcode_name, operand_type = opcode_info
        is_extended = False
        is_simd = False
        full_opcode = f'0x{opcode_byte:02X}'

    operands = parse_operands(stream, operand_type)

    return {
        'offset': offset,
        'opcode_byte': opcode_byte,
        'full_opcode': full_opcode,
        'opcode': opcode_name,
        'operand_type': operand_type,
        'operands': operands,
        'is_extended': is_extended,
        'is_simd': is_simd,
        'size': stream.pos() - offset
    }


def parse_operands(stream: WasmStream, operand_type: str) -> dict:
    if operand_type == 'none':
        return {}
    elif operand_type == 'blocktype':
        return {'blocktype': stream.read_blocktype()}
    elif operand_type == 'labelidx':
        return {'label_index': stream.read_u32_leb128()}
    elif operand_type == 'labelidx_list':
        return stream.read_labelidx_list()
    elif operand_type == 'funcidx':
        return {'function_index': stream.read_u32_leb128()}
    elif operand_type == 'typeidx:tableidx':
        return {
            'type_index': stream.read_u32_leb128(),
            'table_index': stream.read_u32_leb128()
        }
    elif operand_type == 'typeidx_list':
        return {'type_indices': stream.read_typeidx_list()}
    elif operand_type == 'localidx':
        return {'local_index': stream.read_u32_leb128()}
    elif operand_type == 'globalidx':
        return {'global_index': stream.read_u32_leb128()}
    elif operand_type == 'tableidx':
        return {'table_index': stream.read_u32_leb128()}
    elif operand_type == 'memarg':
        return stream.read_memarg()
    elif operand_type == 'memidx':
        return {'memory_index': stream.read_u32_leb128()}
    elif operand_type == 'i32':
        val = stream.read_i32_leb128()
        return {'value': val, 'value_hex': hex(val & 0xFFFFFFFF)}
    elif operand_type == 'i64':
        return {'value': stream.read_i64_leb128()}
    elif operand_type == 'f32':
        return {'value': stream.read_f32()}
    elif operand_type == 'f64':
        return {'value': stream.read_f64()}
    elif operand_type == 'multibyte':
        return {}
    elif operand_type == 'simd':
        return {}
    elif operand_type == 'memidx:dataidx':
        return {
            'memory_index': stream.read_u32_leb128(),
            'data_index': stream.read_u32_leb128()
        }
    elif operand_type == 'dataidx':
        return {'data_index': stream.read_u32_leb128()}
    elif operand_type == 'memidx:memidx':
        return {
            'dest_index': stream.read_u32_leb128(),
            'source_index': stream.read_u32_leb128()
        }
    elif operand_type == 'tableidx:elemidx':
        return {
            'table_index': stream.read_u32_leb128(),
            'elem_index': stream.read_u32_leb128()
        }
    elif operand_type == 'elemidx':
        return {'elem_index': stream.read_u32_leb128()}
    elif operand_type == 'tableidx:tableidx':
        return {
            'dest_index': stream.read_u32_leb128(),
            'source_index': stream.read_u32_leb128()
        }
    elif operand_type == 'reftype':
        t = stream.read_reftype()
        return {'ref_type': TYPE_CODES.get(t, f'unknown(0x{t:02X})')}
    elif operand_type == 'v128':
        return {'value': stream.read_v128()}
    elif operand_type == 'shuffle':
        return {'lanes': stream.read_shuffle()}
    elif operand_type == 'lane':
        return {'lane': stream.read_lane()}
    else:
        return {'raw': operand_type}
