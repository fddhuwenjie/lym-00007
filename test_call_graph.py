from wasm_parser import WasmParser, CallGraphAnalyzer, test_samples
import json

sample = test_samples.get_sample_by_name('mutual_recursion')
print(f'Sample: {sample["name"]}')
print(f'Description: {sample["description"]}')

parser = WasmParser(sample['binary'])
analyzer = CallGraphAnalyzer(parser)
result = analyzer.build_call_graph()

print(f'Node count: {result["node_count"]}')
print(f'Edge count: {result["edge_count"]}')
print(f'Call edges: {result["call_edge_count"]}')
print(f'Call indirect edges: {result["call_indirect_edge_count"]}')
print()

print('Nodes:')
for node in result['nodes']:
    print(f'  {json.dumps(node)}')
print()

print('Edges:')
for edge in result['edges']:
    print(f'  {json.dumps(edge)}')
print()

print('Strongly connected components:')
for scc in result['strongly_connected_components']:
    print(f'  Size: {scc["size"]}, Members: {[m["index"] for m in scc["members"]]}')
print()

print('Recursive function sets:')
for s in result['recursive_function_sets']:
    print(f'  Size: {s["size"]}, Members: {[m["index"] for m in s["members"]]}')
print()

print('Recursive function count:', result['recursive_function_count'])
print()

print('DOT format first 10 lines:')
for i, line in enumerate(result['dot_format'].split('\n')[:10]):
    print(f'  {line}')
print('  ...')
