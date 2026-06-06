import json
import urllib.request
import base64

BASE = 'http://localhost:8007'

print('=' * 70)
print('TEST 1: GET /api/samples/mutual_recursion/call_graph')
print('=' * 70)

req = urllib.request.Request(BASE + '/api/samples/mutual_recursion/call_graph')
with urllib.request.urlopen(req) as r:
    result = json.loads(r.read())

print(f'Sample: {result["sample"]}')
print(f'Description: {result["description"]}')
print(f'Node count: {result["node_count"]}')
print(f'Edge count: {result["edge_count"]}')
print(f'Call edges: {result["call_edge_count"]}')
print(f'Call indirect edges: {result["call_indirect_edge_count"]}')
print(f'Recursive function count: {result["recursive_function_count"]}')
print()

print('--- Nodes (index, name, is_import, is_exported, is_recursive) ---')
for node in result['nodes']:
    marker = '  '
    if node.get('is_recursive'):
        marker = '* '
    if node.get('is_import'):
        print(f'{marker}[{node["index"]}] {node["name"]} (import, exported={node["is_exported"]}, recursive={node["is_recursive"]})')
    else:
        print(f'{marker}[{node["index"]}] {node["name"]} (local, exported={node["is_exported"]}, recursive={node["is_recursive"]})')
print()

print('--- Edges (caller -> callee, type, offset) ---')
for edge in result['edges']:
    offset_hex = f'0x{edge["offset"]:x}'
    if edge['type'] == 'call':
        print(f'  {edge["caller_name"]} -> {edge["callee_name"]}  [call, offset={offset_hex}]')
    else:
        print(f'  {edge["caller_name"]} -> {edge["callee_name"]}  [call_indirect, table={edge["table_index"]}, offset={offset_hex}]')
print()

print('--- Strongly Connected Components ---')
for i, scc in enumerate(result['strongly_connected_components']):
    members = ', '.join(f'{m["index"]}({m["name"]})' for m in scc['members'])
    print(f'  SCC #{i}: size={scc["size"]}, members=[{members}]')
print()

print('--- Recursive Function Sets ---')
for i, s in enumerate(result['recursive_function_sets']):
    members = ', '.join(f'{m["index"]}({m["name"]})' for m in s['members'])
    print(f'  Recursive Set #{i}: size={s["size"]}, members=[{members}]')
print()

print('=' * 70)
print('TEST 2: POST /api/call_graph with mutual_recursion binary')
print('=' * 70)

req2 = urllib.request.Request(BASE + '/api/samples/mutual_recursion')
with urllib.request.urlopen(req2) as r:
    sample = json.loads(r.read())

binary = base64.b64decode(sample['binary_base64'])
print(f'Binary size: {len(binary)} bytes')
print()

req3 = urllib.request.Request(BASE + '/api/call_graph', data=binary, method='POST')
req3.add_header('Content-Type', 'application/octet-stream')
with urllib.request.urlopen(req3) as r:
    result2 = json.loads(r.read())

print(f'Node count: {result2["node_count"]}')
print(f'Edge count: {result2["edge_count"]}')
print(f'Recursive function count: {result2["recursive_function_count"]}')
print()

print('--- Verify recursive detection ---')
recursive_indices = set()
for s in result2['recursive_function_sets']:
    for m in s['members']:
        recursive_indices.add(m['index'])
print(f'Recursive function indices: {sorted(recursive_indices)}')
print(f'Expected: [1, 2, 3] (is_even, is_odd, factorial)')
assert recursive_indices == {1, 2, 3}, f'Expected {{1, 2, 3}}, got {recursive_indices}'
print('✓ Recursive detection correct!')
print()

print('--- Verify cross-function call offsets ---')
print('Edge from func_5 (main) to func_1 (is_even):')
for edge in result2['edges']:
    if edge['caller'] == 5 and edge['callee'] == 1:
        print(f'  Found: offset=0x{edge["offset"]:x} ({edge["offset"]})')
        assert edge['offset'] == 77, f'Expected offset 77, got {edge["offset"]}'
        print('  ✓ Offset correct!')

print('Edge from func_5 (main) to func_0 (env.log):')
for edge in result2['edges']:
    if edge['caller'] == 5 and edge['callee'] == 0:
        print(f'  Found: offset=0x{edge["offset"]:x} ({edge["offset"]})')
        assert edge['offset'] == 81, f'Expected offset 81, got {edge["offset"]}'
        print('  ✓ Offset correct!')

print('Edge from func_5 (main) to func_3 (factorial):')
for edge in result2['edges']:
    if edge['caller'] == 5 and edge['callee'] == 3:
        print(f'  Found: offset=0x{edge["offset"]:x} ({edge["offset"]})')
        assert edge['offset'] == 85, f'Expected offset 85, got {edge["offset"]}'
        print('  ✓ Offset correct!')

print()
print('=' * 70)
print('TEST 3: Verify Graphviz DOT format')
print('=' * 70)
dot = result2['dot_format']
dot_lines = dot.split('\n')
print(f'DOT has {len(dot_lines)} lines')
print(f'Starts with "digraph": {dot_lines[0].startswith("digraph")}')
print(f'Contains "func_1" (is_even): {"func_1" in dot}')
print(f'Contains "func_3" (factorial): {"func_3" in dot}')
print(f'Contains "(via table 0)": {"(via table 0)" in dot}')
print(f'Contains edge label with offset: {"offset=0x" in dot}')
print(f'Ends with "}}": {dot_lines[-1].strip() == "}"}')
print()
print('First 15 lines of DOT:')
for line in dot_lines[:15]:
    print(f'  {line}')
print('  ...')
print()

print('=' * 70)
print('TEST 4: Verify with multi_function sample (no recursion)')
print('=' * 70)

req4 = urllib.request.Request(BASE + '/api/samples/multi_function/call_graph')
with urllib.request.urlopen(req4) as r:
    result3 = json.loads(r.read())

print(f'Sample: {result3["sample"]}')
print(f'Node count: {result3["node_count"]}')
print(f'Edge count: {result3["edge_count"]}')
print(f'Recursive function count: {result3["recursive_function_count"]}')
print(f'Recursive sets: {len(result3["recursive_function_sets"])}')
assert result3['recursive_function_count'] == 0, 'Expected no recursive functions'
assert len(result3['recursive_function_sets']) == 0, 'Expected no recursive sets'
print('✓ No recursion detected correctly!')
print()

print('--- Edges ---')
for edge in result3['edges']:
    print(f'  {edge["caller_name"]} -> {edge["callee_name"]}  [call, offset=0x{edge["offset"]:x}]')

print()
print('=' * 70)
print('TEST 5: Verify with fibonacci sample (self-recursion)')
print('=' * 70)

req5 = urllib.request.Request(BASE + '/api/samples/fibonacci/call_graph')
with urllib.request.urlopen(req5) as r:
    result4 = json.loads(r.read())

print(f'Sample: {result4["sample"]}')
print(f'Node count: {result4["node_count"]}')
print(f'Edge count: {result4["edge_count"]}')
print(f'Recursive function count: {result4["recursive_function_count"]}')
assert result4['recursive_function_count'] == 1, 'Expected 1 recursive function'
print(f'Recursive function: {result4["nodes"][0]["name"]}')
print(f'Is recursive: {result4["nodes"][0]["is_recursive"]}')
assert result4['nodes'][0]['is_recursive'] == True, 'Expected func_0 to be recursive'
print('✓ Self-recursion detected correctly!')
print()

print('=' * 70)
print('ALL TESTS PASSED! ✓')
print('=' * 70)
