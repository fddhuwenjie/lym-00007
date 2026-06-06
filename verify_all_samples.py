import json
import urllib.request

BASE = 'http://localhost:8007'

samples_to_test = [
    ('multi_function', 'No recursion expected', 0, 0),
    ('fibonacci', 'Self-recursion expected', 1, 1),
    ('with_imports', 'Import calls expected', 0, 0),
    ('mutual_recursion', 'Mutual + self recursion expected', 3, 2),
]

print('=' * 70)
print('VERIFYING CALL GRAPH API FOR ALL RELEVANT SAMPLES')
print('=' * 70)
print()

for sample_name, description, expected_recursive_count, expected_recursive_sets in samples_to_test:
    print(f'--- {sample_name}: {description} ---')
    
    url = f'{BASE}/api/samples/{sample_name}/call_graph'
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as r:
        result = json.loads(r.read())
    
    print(f'  Nodes: {result["node_count"]}, Edges: {result["edge_count"]}')
    print(f'  Call edges: {result["call_edge_count"]}, Call_indirect: {result["call_indirect_edge_count"]}')
    print(f'  Recursive functions: {result["recursive_function_count"]} (expected: {expected_recursive_count})')
    print(f'  Recursive sets: {len(result["recursive_function_sets"])} (expected: {expected_recursive_sets})')
    
    assert result['recursive_function_count'] == expected_recursive_count, \
        f'Expected {expected_recursive_count} recursive functions, got {result["recursive_function_count"]}'
    assert len(result['recursive_function_sets']) == expected_recursive_sets, \
        f'Expected {expected_recursive_sets} recursive sets, got {len(result["recursive_function_sets"])}'
    
    if result['edges']:
        print(f'  Edges:')
        for e in result['edges']:
            print(f'    {e["caller_name"]} -> {e["callee_name"]} [offset=0x{e["offset"]:x}]')
    
    print(f'  [OK]')
    print()

print('=' * 70)
print('VERIFYING POST /api/call_graph WITH CUSTOM BINARY')
print('=' * 70)

import base64
req = urllib.request.Request(f'{BASE}/api/samples/mutual_recursion')
with urllib.request.urlopen(req) as r:
    sample = json.loads(r.read())

binary = base64.b64decode(sample['binary_base64'])
print(f'Binary size: {len(binary)} bytes')

req2 = urllib.request.Request(f'{BASE}/api/call_graph', data=binary, method='POST')
req2.add_header('Content-Type', 'application/octet-stream')
with urllib.request.urlopen(req2) as r:
    result = json.loads(r.read())

print(f'Nodes: {result["node_count"]}')
print(f'Edges: {result["edge_count"]}')
print(f'Recursive functions: {result["recursive_function_count"]}')
print(f'Recursive sets: {len(result["recursive_function_sets"])}')

print()
print('Recursive function sets:')
for i, s in enumerate(result['recursive_function_sets']):
    members = ', '.join(f'{m["index"]}({m["name"]})' for m in s['members'])
    print(f'  Set {i}: size={s["size"]}, members=[{members}]')

print()
print('DOT format validation:')
dot = result['dot_format']
print(f'  Has "digraph": {"digraph" in dot}')
print(f'  Has "func_1": {"func_1" in dot}')
print(f'  Has "(via table 0)": {"(via table 0)" in dot}')
print(f'  Has offset labels: {"offset=0x" in dot}')
print(f'  Ends with }}: {dot.strip().endswith("}")}')

assert 'digraph' in dot
assert 'func_1' in dot
assert '(via table 0)' in dot
assert 'offset=0x' in dot
assert dot.strip().endswith('}')

print()
print('[OK] POST API works correctly!')
print()
print('=' * 70)
print('[OK] ALL VERIFICATIONS PASSED!')
print('=' * 70)
