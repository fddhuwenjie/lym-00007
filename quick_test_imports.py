from wasm_parser import test_samples, WasmParser, ModuleFingerprintGenerator, CrossModuleMatcher, FunctionClusterer

print('Testing imports... OK')

samples = test_samples.get_all_samples()
print(f'Total samples: {len(samples)}')
print('Sample names:')
for s in samples:
    print(f'  - {s["name"]}: {len(s["binary"])} bytes')

print()
print('Testing fingerprint generation on fibonacci...')
fib = test_samples.get_sample_by_name('fibonacci')
parser = WasmParser(fib['binary'])
gen = ModuleFingerprintGenerator(parser)
result = gen.to_dict()
print(f'  Functions: {result["function_count"]}')
for idx_str, fp in result['functions'].items():
    if not fp.get('is_import'):
        print(f'  func_{idx_str}: hash={fp["fingerprint_hash"][:16]}..., instrs={fp["instruction_count"]}')

print()
print('Testing clustering on arithmetic_variants...')
arith = test_samples.get_sample_by_name('arithmetic_variants')
parser2 = WasmParser(arith['binary'])
clusterer = FunctionClusterer(parser2)
cluster_result = clusterer.cluster_functions(threshold=0.7)
print(f'  Total functions: {cluster_result["total_functions"]}')
print(f'  Clusters: {cluster_result["cluster_count"]}')
print(f'  Non-singleton: {cluster_result["non_singleton_count"]}')

print()
print('Testing cross-similarity (fibonacci vs fibonacci_iterative)...')
fib_iter = test_samples.get_sample_by_name('fibonacci_iterative')
parser3 = WasmParser(fib_iter['binary'])
matcher = CrossModuleMatcher(parser, parser3)
match_result = matcher.match_all(min_score=0.0, top_k_per_function=1)
if match_result['matches']:
    print(f'  Top match score: {match_result["matches"][0]["similarity_score"]:.4f}')
    print(f'  Components: {match_result["matches"][0]["component_scores"]}')

print()
print('All tests passed!')
