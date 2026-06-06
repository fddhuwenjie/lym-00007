import json
import urllib.request
import base64

BASE = 'http://localhost:8007'

print('=' * 60)
print('TEST: POST /api/call_graph with mutual_recursion')
print('=' * 60)

req = urllib.request.Request(BASE + '/api/samples/mutual_recursion')
with urllib.request.urlopen(req) as r:
    sample = json.loads(r.read())

binary = base64.b64decode(sample['binary_base64'])

req2 = urllib.request.Request(BASE + '/api/call_graph', data=binary, method='POST')
req2.add_header('Content-Type', 'application/octet-stream')

with urllib.request.urlopen(req2) as r:
    result = json.loads(r.read())

print(f'Node count: {result["node_count"]}')
print(f'Edge count: {result["edge_count"]}')
print(f'Call edges: {result["call_edge_count"]}')
print(f'Call indirect edges: {result["call_indirect_edge_count"]}')
print(f'Recursive function count: {result["recursive_function_count"]}')
print()

print('--- Nodes ---')
for node in result['nodes']:
    marker = '* ' if node.get('is_recursive') else '  '
    imp = 'IMPORT ' if node.get('is_import') else 'LOCAL  '
    exp = 'EXPORTED' if node.get('is_exported') else '         '
    rec = 'RECURSIVE' if node.get('is_recursive') else ''
    print(f'{marker}[{node["index"]:2d}] {imp} {exp} {rec} {node["name"]}')
print()

print('--- Edges (with byte offsets ---')
for edge in result['edges']:
    offset_hex = f'0x{edge["offset"]:02x}'
    if edge['type'] == 'call':
        print(f'  {edge["caller_name"]:10s} -> {edge["callee_name"]:15s} [call, offset={offset_hex}]')
    else:
        print(f'  {edge["caller_name"]:10s} -> {edge["callee_name"]:15s} [call_indirect, table={edge["table_index"]}, offset={offset_hex}]')
print()

print('--- Strongly Connected Components ---')
for i, scc in enumerate(result['strongly_connected_components']):
    members = ', '.join(f'{m["index"]}' for m in scc['members'])
    print(f'  SCC #{i}: size={scc["size"]}, members=[{members}]')
print()

print('--- Recursive Function Sets ---')
for i, s in enumerate(result['recursive_function_sets']):
    members = ', '.join(f'{m["index"]}({m["name"]})' for m in s['members'])
    print(f'  Recursive Set #{i}: size={s["size"]}, members=[{members}]')
print()

print('--- Verify Correctness Checks ---')
recursive_indices = set()
for s in result['recursive_function_sets']:
    for m in s['members']:
        recursive_indices.add(m['index'])
print(f'Recursive indices: {sorted(recursive_indices)}')
expected = {1, 2, 3}
assert recursive_indices == expected, f'Expected {expected}, got {recursive_indices}'
print('[OK] Recursive detection correct!')

offset_checks = [
    (5, 1, 77),
    (5, 0, 81),
    (5, 3, 85),
    (5, 4, 89),
    (1, 2, 16),
    (2, 1, 35),
    (3, 3, 58),
]
for caller, callee, expected_offset in offset_checks:
    found = False
    for edge in result['edges']:
        if edge['caller'] == caller and edge['callee'] == callee:
            found = True
            assert edge['offset'] == expected_offset, \
                f'Edge {caller}->{callee}: expected offset {expected_offset}, got {edge["offset"]}'
            print(f'[OK] Edge {caller}->{callee}: offset={edge["offset"]} correct!')
    assert found, f'Edge {caller}->{callee} not found'

print()
print('=' * 60)
print('[OK] ALL POST TESTS PASSED')
print('=' * 60)
print()

print('--- Graphviz DOT format (first 20 lines) ---')
dot_lines = result['dot_format'].split('\n')
for line in dot_lines[:20]:
    print(f'  {line}')
print('  ...')
