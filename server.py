import base64
from flask import Flask, request, jsonify

from wasm_parser import (
    WasmParser, Disassembler, ControlFlowAnalyzer, CallGraphAnalyzer, ModuleStats,
    ModuleFingerprintGenerator, CrossModuleMatcher, FunctionClusterer,
    analyze_cluster_patterns
)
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
        'version': '1.1.0',
        'endpoints': [
            'POST /api/structure - Module structure overview',
            'POST /api/types - Types and symbols',
            'POST /api/disassemble - Disassemble function',
            'POST /api/disassemble/all - Disassemble entire module',
            'POST /api/cfg - Control flow graph',
            'POST /api/call_graph - Function call graph',
            'POST /api/stats - Module statistics',
            'POST /api/fingerprints - Generate function fingerprints for module',
            'POST /api/fingerprint?func=N - Generate fingerprint for single function',
            'POST /api/cross_similarity - Cross-module similarity matching (send two wasm binaries)',
            'POST /api/cluster - Cluster similar functions within module',
            'GET /api/samples - List test samples',
            'GET /api/samples/<name> - Get sample binary data',
            'GET /api/samples/<name>/call_graph - Get call graph for sample',
            'GET /api/samples/<name>/fingerprints - Get fingerprints for sample',
            'GET /api/samples/<name>/cluster - Get cluster analysis for sample',
            'GET /api/samples/compare?a=<name>&b=<name> - Compare two samples',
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


@app.route('/api/fingerprints', methods=['POST'])
def api_fingerprints():
    try:
        wasm_data = _get_wasm_data()
        if not wasm_data:
            return _error_response('No WASM data provided')

        parser = WasmParser(wasm_data)
        gen = ModuleFingerprintGenerator(parser)
        result = gen.to_dict()

        return jsonify(result)
    except Exception as e:
        return _error_response(f'Fingerprint generation error: {str(e)}')


@app.route('/api/fingerprint', methods=['POST'])
def api_fingerprint_single():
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
        from wasm_parser.function_fingerprint import FunctionFingerprint
        fp = FunctionFingerprint(parser, func_idx)
        result = fp.to_dict()

        if 'error' in result:
            return _error_response(result['error'])

        return jsonify(result)
    except Exception as e:
        return _error_response(f'Fingerprint generation error: {str(e)}')


def _parse_multipart_wasm():
    wasm_a = None
    wasm_b = None

    content_type = request.content_type or ''

    if 'multipart/form-data' in content_type:
        files = request.files
        if 'wasm_a' in files:
            wasm_a = files['wasm_a'].read()
        if 'wasm_b' in files:
            wasm_b = files['wasm_b'].read()

    if not wasm_a or not wasm_b:
        data = request.get_json(silent=True)
        if data:
            if 'wasm_a_base64' in data:
                wasm_a = base64.b64decode(data['wasm_a_base64'])
            if 'wasm_b_base64' in data:
                wasm_b = base64.b64decode(data['wasm_b_base64'])
            if 'wasm_a_hex' in data:
                wasm_a = bytes.fromhex(data['wasm_a_hex'])
            if 'wasm_b_hex' in data:
                wasm_b = bytes.fromhex(data['wasm_b_hex'])

    if not wasm_a or not wasm_b:
        raw = request.get_data()
        if raw and len(raw) > 0:
            try:
                parts = raw.split(b'--WASM-BOUNDARY--')
                if len(parts) >= 2:
                    wasm_a = parts[0].strip()
                    wasm_b = parts[1].strip()
            except:
                pass

    return wasm_a, wasm_b


@app.route('/api/cross_similarity', methods=['POST'])
def api_cross_similarity():
    try:
        wasm_a, wasm_b = _parse_multipart_wasm()

        if not wasm_a or not wasm_b:
            return _error_response(
                'Two WASM binaries required. Send multipart/form-data with wasm_a and wasm_b, '
                'or JSON with wasm_a_base64/wasm_b_base64, '
                'or raw bytes separated by --WASM-BOUNDARY--'
            )

        min_score = request.args.get('min_score', 0.3, type=float)
        top_k = request.args.get('top_k', 3, type=int)

        parser_a = WasmParser(wasm_a)
        parser_b = WasmParser(wasm_b)

        matcher = CrossModuleMatcher(parser_a, parser_b)
        result = matcher.match_all(min_score=min_score, top_k_per_function=top_k)

        return jsonify(result)
    except Exception as e:
        return _error_response(f'Cross-similarity error: {str(e)}')


@app.route('/api/cluster', methods=['POST'])
def api_cluster():
    try:
        wasm_data = _get_wasm_data()
        if not wasm_data:
            return _error_response('No WASM data provided')

        threshold = request.args.get('threshold', 0.7, type=float)

        parser = WasmParser(wasm_data)
        clusterer = FunctionClusterer(parser)
        result = clusterer.cluster_functions(threshold=threshold)

        pattern_analysis = analyze_cluster_patterns(result)

        return jsonify({
            **result,
            'pattern_analysis': pattern_analysis
        })
    except Exception as e:
        return _error_response(f'Clustering error: {str(e)}')


@app.route('/api/samples/<name>/fingerprints', methods=['GET'])
def api_sample_fingerprints(name):
    sample = test_samples.get_sample_by_name(name)
    if not sample:
        return _error_response(f'Sample "{name}" not found', 404)

    try:
        parser = WasmParser(sample['binary'])
        gen = ModuleFingerprintGenerator(parser)
        result = gen.to_dict()

        return jsonify({
            'sample': name,
            'description': sample['description'],
            **result
        })
    except Exception as e:
        return _error_response(f'Fingerprint error: {str(e)}')


@app.route('/api/samples/<name>/cluster', methods=['GET'])
def api_sample_cluster(name):
    sample = test_samples.get_sample_by_name(name)
    if not sample:
        return _error_response(f'Sample "{name}" not found', 404)

    try:
        threshold = request.args.get('threshold', 0.7, type=float)
        parser = WasmParser(sample['binary'])
        clusterer = FunctionClusterer(parser)
        result = clusterer.cluster_functions(threshold=threshold)

        pattern_analysis = analyze_cluster_patterns(result)

        return jsonify({
            'sample': name,
            'description': sample['description'],
            'threshold': threshold,
            **result,
            'pattern_analysis': pattern_analysis
        })
    except Exception as e:
        return _error_response(f'Clustering error: {str(e)}')


@app.route('/api/samples/compare', methods=['GET'])
def api_samples_compare():
    name_a = request.args.get('a')
    name_b = request.args.get('b')

    if not name_a or not name_b:
        return _error_response('Two sample names required: ?a=<name>&b=<name>')

    sample_a = test_samples.get_sample_by_name(name_a)
    sample_b = test_samples.get_sample_by_name(name_b)

    if not sample_a:
        return _error_response(f'Sample "{name_a}" not found', 404)
    if not sample_b:
        return _error_response(f'Sample "{name_b}" not found', 404)

    try:
        min_score = request.args.get('min_score', 0.0, type=float)
        top_k = request.args.get('top_k', 5, type=int)

        parser_a = WasmParser(sample_a['binary'])
        parser_b = WasmParser(sample_b['binary'])

        matcher = CrossModuleMatcher(parser_a, parser_b)
        result = matcher.match_all(min_score=min_score, top_k_per_function=top_k)

        return jsonify({
            'sample_a': {
                'name': name_a,
                'description': sample_a['description'],
                'binary_size': len(sample_a['binary'])
            },
            'sample_b': {
                'name': name_b,
                'description': sample_b['description'],
                'binary_size': len(sample_b['binary'])
            },
            **result
        })
    except Exception as e:
        return _error_response(f'Comparison error: {str(e)}')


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
    print('  GET  /api/samples/<name>/fingerprints')
    print('  GET  /api/samples/<name>/cluster')
    print('  GET  /api/samples/compare?a=<name>&b=<name>')
    print('  POST /api/structure')
    print('  POST /api/types')
    print('  POST /api/disassemble?func=N')
    print('  POST /api/disassemble/all')
    print('  POST /api/cfg?func=N')
    print('  POST /api/call_graph')
    print('  POST /api/stats')
    print('  POST /api/fingerprints')
    print('  POST /api/fingerprint?func=N')
    print('  POST /api/cross_similarity')
    print('  POST /api/cluster?threshold=N')
    print()
    print('Test samples available:')
    for s in test_samples.get_all_samples():
        print(f'  - {s["name"]}: {s["description"]}')
    print('=' * 60)

    app.run(host='0.0.0.0', port=8007, debug=False)
