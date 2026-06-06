import base64
from flask import Flask, request, jsonify

from wasm_parser import WasmParser, Disassembler, ControlFlowAnalyzer, CallGraphAnalyzer, ModuleStats
from wasm_parser import test_samples

app = Flask(__name__)


def _get_wasm_data():
    if request.content_type and 'application/json' in request.content_type:
        data = request.get_json(silent=True)
        if data and 'wasm_base64' in data:
            return base64.b64decode(data['wasm_base64'])
        if data and 'wasm_hex' in data:
            return bytes.fromhex(data['wasm_hex'])
    raw = request.get_data()
    if raw:
        return raw
    return None


def _error_response(message: str, code: int = 400):
    return jsonify({'error': message}), code


@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'ok',
        'service': 'WebAssembly Parser & Disassembler API',
        'version': '1.0.0',
        'endpoints': [
            'POST /api/structure - Module structure overview',
            'POST /api/types - Types and symbols',
            'POST /api/disassemble - Disassemble function',
            'POST /api/disassemble/all - Disassemble entire module',
            'POST /api/cfg - Control flow graph',
            'POST /api/call_graph - Function call graph',
            'POST /api/stats - Module statistics',
            'GET /api/samples - List test samples',
            'GET /api/samples/<name> - Get sample binary data',
            'GET /api/samples/<name>/call_graph - Get call graph for sample',
        ]
    })


@app.route('/api/structure', methods=['POST'])
def api_structure():
    try:
        wasm_data = _get_wasm_data()
        if not wasm_data:
            return _error_response('No WASM data provided. Send binary data or JSON with wasm_base64/wasm_hex')

        parser = WasmParser(wasm_data)
        sections = parser.get_sections_overview()

        return jsonify({
            'magic': parser.magic.hex(),
            'version': parser.version.hex(),
            'binary_size': len(wasm_data),
            'section_count': len(sections),
            'sections': sections
        })
    except Exception as e:
        return _error_response(f'Parse error: {str(e)}')


@app.route('/api/types', methods=['POST'])
def api_types():
    try:
        wasm_data = _get_wasm_data()
        if not wasm_data:
            return _error_response('No WASM data provided')

        parser = WasmParser(wasm_data)

        return jsonify({
            'type_signatures': parser.get_type_signatures(),
            'imports': parser.get_imports(),
            'exports': parser.get_exports(),
            'functions': parser.get_functions(),
            'tables': parser.get_tables(),
            'memories': parser.get_memories(),
            'globals': parser.get_globals(),
        })
    except Exception as e:
        return _error_response(f'Parse error: {str(e)}')


@app.route('/api/disassemble', methods=['POST'])
def api_disassemble():
    try:
        wasm_data = _get_wasm_data()
        if not wasm_data:
            return _error_response('No WASM data provided')

        func_idx = request.args.get('func', type=int)
        if func_idx is None:
            data = request.get_json(silent=True)
            if data and 'function_index' in data:
                func_idx = int(data['function_index'])

        if func_idx is None:
            return _error_response('Function index required: ?func=N or JSON {"function_index": N}')

        parser = WasmParser(wasm_data)
        disassembler = Disassembler(parser)
        result = disassembler.disassemble_function(func_idx)

        if 'error' in result:
            return _error_response(result['error'])

        return jsonify(result)
    except Exception as e:
        return _error_response(f'Disassemble error: {str(e)}')


@app.route('/api/disassemble/all', methods=['POST'])
def api_disassemble_all():
    try:
        wasm_data = _get_wasm_data()
        if not wasm_data:
            return _error_response('No WASM data provided')

        parser = WasmParser(wasm_data)
        disassembler = Disassembler(parser)
        result = disassembler.disassemble_module()

        functions = parser.get_functions()
        func_disasms = []
        for fn in functions:
            if not fn.get('is_import', False):
                d = disassembler.disassemble_function(fn['index'])
                func_disasms.append(d)

        return jsonify({
            'module_wat': result['wat'],
            'functions': func_disasms,
            'function_count': result['function_count']
        })
    except Exception as e:
        return _error_response(f'Disassemble error: {str(e)}')


@app.route('/api/cfg', methods=['POST'])
def api_cfg():
    try:
        wasm_data = _get_wasm_data()
        if not wasm_data:
            return _error_response('No WASM data provided')

        func_idx = request.args.get('func', type=int)
        if func_idx is None:
            data = request.get_json(silent=True)
            if data and 'function_index' in data:
                func_idx = int(data['function_index'])

        if func_idx is None:
            return _error_response('Function index required: ?func=N or JSON {"function_index": N}')

        parser = WasmParser(wasm_data)
        analyzer = ControlFlowAnalyzer(parser)
        result = analyzer.build_cfg(func_idx)

        if 'error' in result:
            return _error_response(result['error'])

        blocks = []
        for block in result['basic_blocks']:
            blocks.append({
                'id': block['id'],
                'start_offset': block['start_offset'],
                'instruction_start': block['instruction_start'],
                'instruction_end': block['instruction_end'],
                'instruction_count': block['instruction_count'],
                'type': block.get('type', 'code'),
                'instructions': [
                    {
                        'offset': instr['offset'],
                        'opcode': instr['opcode'],
                        'opcode_hex': instr['full_opcode'],
                        'operands': instr['operands']
                    }
                    for instr in block['instructions']
                ]
            })

        return jsonify({
            'function_index': func_idx,
            'basic_blocks': blocks,
            'edges': result['edges'],
            'block_count': result['block_count'],
            'edge_count': result['edge_count'],
            'dot_format': result['dot'],
            'graphviz_render_hint': 'Save to .dot file and run: dot -Tpng cfg.dot -o cfg.png'
        })
    except Exception as e:
        return _error_response(f'CFG error: {str(e)}')


@app.route('/api/call_graph', methods=['POST'])
def api_call_graph():
    try:
        wasm_data = _get_wasm_data()
        if not wasm_data:
            return _error_response('No WASM data provided. Send binary data or JSON with wasm_base64/wasm_hex')

        parser = WasmParser(wasm_data)
        analyzer = CallGraphAnalyzer(parser)
        result = analyzer.build_call_graph()

        return jsonify(result)
    except Exception as e:
        return _error_response(f'Call graph error: {str(e)}')


@app.route('/api/stats', methods=['POST'])
def api_stats():
    try:
        wasm_data = _get_wasm_data()
        if not wasm_data:
            return _error_response('No WASM data provided')

        parser = WasmParser(wasm_data)
        stats = ModuleStats(parser)

        return jsonify(stats.get())
    except Exception as e:
        return _error_response(f'Stats error: {str(e)}')


@app.route('/api/samples', methods=['GET'])
def api_samples_list():
    samples = test_samples.get_all_samples()
    result = []
    for s in samples:
        result.append({
            'name': s['name'],
            'description': s['description'],
            'binary_size': len(s['binary']),
            'endpoint': f'/api/samples/{s["name"]}',
            'wat_source': s['wat_source']
        })
    return jsonify({
        'count': len(result),
        'samples': result
    })


@app.route('/api/samples/<name>', methods=['GET'])
def api_sample_get(name):
    sample = test_samples.get_sample_by_name(name)
    if not sample:
        return _error_response(f'Sample "{name}" not found', 404)

    return jsonify({
        'name': sample['name'],
        'description': sample['description'],
        'binary_size': len(sample['binary']),
        'binary_hex': sample['hex'],
        'binary_base64': base64.b64encode(sample['binary']).decode('ascii'),
        'wat_source': sample['wat_source'],
        'usage': {
            'curl_binary': f"curl -s -X POST -H 'Content-Type: application/octet-stream' --data-binary \"@<(echo '{sample['hex']}' | xxd -r -p)\" http://localhost:8007/api/structure",
            'curl_base64': f"curl -s -X POST -H 'Content-Type: application/json' -d '{{\"wasm_base64\":\"{base64.b64encode(sample['binary']).decode('ascii')}\"}}' http://localhost:8007/api/structure"
        }
    })


@app.route('/api/samples/<name>/call_graph', methods=['GET'])
def api_sample_call_graph(name):
    sample = test_samples.get_sample_by_name(name)
    if not sample:
        return _error_response(f'Sample "{name}" not found', 404)

    try:
        parser = WasmParser(sample['binary'])
        analyzer = CallGraphAnalyzer(parser)
        result = analyzer.build_call_graph()

        return jsonify({
            'sample': name,
            'description': sample['description'],
            **result
        })
    except Exception as e:
        return _error_response(f'Call graph error: {str(e)}')


@app.route('/api/samples/<name>/<endpoint>', methods=['GET'])
def api_sample_test(name, endpoint):
    sample = test_samples.get_sample_by_name(name)
    if not sample:
        return _error_response(f'Sample "{name}" not found', 404)

    valid_endpoints = ['structure', 'types', 'stats', 'disassemble', 'disassemble/all', 'cfg']
    if endpoint not in valid_endpoints:
        return _error_response(f'Invalid endpoint. Valid: {valid_endpoints}')

    from flask import redirect
    from werkzeug.test import Client
    from werkzeug.wrappers import Response

    client = Client(app, Response)

    if endpoint in ('disassemble', 'cfg'):
        func_idx = request.args.get('func', 0, type=int)
        query = f'?func={func_idx}'
    else:
        query = ''

    resp = client.post(
        f'/api/{endpoint}{query}',
        data=sample['binary'],
        content_type='application/octet-stream'
    )

    return jsonify({
        'sample': name,
        'endpoint': endpoint,
        'query': query,
        'status_code': resp.status_code,
        'response': resp.get_json() if resp.is_json else resp.data.decode('utf-8', errors='replace')
    })


if __name__ == '__main__':
    print('=' * 60)
    print('WebAssembly Parser & Disassembler API')
    print('=' * 60)
    print(f'Server starting on http://localhost:8007')
    print()
    print('Available endpoints:')
    print('  GET  /api/health')
    print('  GET  /api/samples')
    print('  GET  /api/samples/<name>')
    print('  GET  /api/samples/<name>/call_graph')
    print('  POST /api/structure')
    print('  POST /api/types')
    print('  POST /api/disassemble?func=N')
    print('  POST /api/disassemble/all')
    print('  POST /api/cfg?func=N')
    print('  POST /api/call_graph')
    print('  POST /api/stats')
    print()
    print('Test samples available:')
    for s in test_samples.get_all_samples():
        print(f'  - {s["name"]}: {s["description"]}')
    print('=' * 60)

    app.run(host='0.0.0.0', port=8007, debug=False)
