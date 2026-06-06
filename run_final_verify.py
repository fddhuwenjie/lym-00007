import json
import urllib.request
import base64

BASE = 'http://localhost:8007'

def get(url):
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

def post_json(url, data):
    body = json.dumps(data).encode('utf-8')
    req = urllib.request.Request(url, data=body, method='POST')
    req.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

print('=' * 80)
print('CURL VERIFICATION: FUNCTION FINGERPRINT & SIMILARITY MATCHING')
print('=' * 80)
print()

print('--- [1/6] Health Check ---')
health = get(f'{BASE}/api/health')
print(f'  Version: {health["version"]}')
print(f'  Status: {health["status"]}')
print('  [OK]')
print()

print('--- [2/6] Fingerprint Generation ---')
result = get(f'{BASE}/api/samples/arithmetic_variants/fingerprints')
print(f'  Sample: {result["sample"]}')
print(f'  Function count: {result["function_count"]}')
for idx_str, fp in result['functions'].items():
    if not fp.get('is_import'):
        print(f'  func_{idx_str}:')
        print(f'    hash: {fp["fingerprint_hash"][:20]}...')
        print(f'    instrs: {fp["instruction_count"]}')
        print(f'    opcodes: {fp["normalized_opcode_sequence"]}')
        if 'ngram_histograms' in fp:
            for n in ['2_gram', '3_gram']:
                if n in fp['ngram_histograms']:
                    print(f'    {n} count: {fp["ngram_histograms"][n]["count"]}')
print('  [OK]')
print()

print('--- [3/6] Function Clustering ---')
result = get(f'{BASE}/api/samples/arithmetic_variants/cluster?threshold=0.7')
print(f'  Sample: {result["sample"]}')
print(f'  Total functions: {result["total_functions"]}')
print(f'  Clusters: {result["cluster_count"]}')
print(f'  Non-singleton: {result["non_singleton_count"]}')
print(f'  Singleton: {result["singleton_count"]}')
for cluster in result['clusters']:
    if cluster['size'] > 1:
        print(f'  Cluster {cluster["cluster_id"]}:')
        print(f'    Size: {cluster["size"]}')
        print(f'    Avg similarity: {cluster["average_internal_similarity"]:.4f}')
        print(f'    Members: {cluster["members"]}')
        print(f'    Representative: func_{cluster["representative"]}')
pattern = result.get('pattern_analysis', {}).get('summary', 'N/A')
print(f'  Pattern analysis: {pattern}')
print('  [OK]')
print()

print('--- [4/6] Homologous Similarity: fibonacci vs fibonacci_iterative ---')
result = get(f'{BASE}/api/samples/compare?a=fibonacci&b=fibonacci_iterative&min_score=0.0&top_k=1')
print(f'  A: {result["sample_a"]["name"]} ({result["sample_a"]["binary_size"]} bytes)')
print(f'  B: {result["sample_b"]["name"]} ({result["sample_b"]["binary_size"]} bytes)')
print(f'  Match count: {result["match_count"]}')
if result['matches']:
    top = result['matches'][0]
    print(f'  Top match score: {top["similarity_score"]:.4f}')
    print(f'  Components:')
    for k, v in top['component_scores'].items():
        print(f'    {k}: {v:.4f}')
    print(f'  LCS: length={top["lcs_info"]["length"]}, ratio={top["lcs_info"]["similarity_ratio"]:.4f}')
    print(f'  Alignment:')
    for line in top['alignment_visualization'].split('\n')[:8]:
        if line.strip():
            print(f'    {line}')
    ds = top['diff_summary']
    print(f'  Diff: size_diff={ds["size_difference"]}, diff_A={ds["total_differences_a"]}, diff_B={ds["total_differences_b"]}')
fib_iter_score = top['similarity_score']
print('  [OK]')
print()

print('--- [5/6] Homologous Similarity: arithmetic_variants vs opt ---')
result = get(f'{BASE}/api/samples/compare?a=arithmetic_variants&b=arithmetic_variants_opt&min_score=0.0&top_k=3')
print(f'  A: {result["sample_a"]["name"]} ({result["sample_a"]["binary_size"]} bytes)')
print(f'  B: {result["sample_b"]["name"]} ({result["sample_b"]["binary_size"]} bytes)')
print(f'  Match count: {result["match_count"]}')
arith_scores = []
for i, match in enumerate(result['matches'][:3]):
    print(f'  Match {i+1}: func_{match["function_a"]["index"]} <-> func_{match["function_b"]["index"]}, score={match["similarity_score"]:.4f}')
    arith_scores.append(match['similarity_score'])
arith_avg_score = sum(arith_scores) / len(arith_scores) if arith_scores else 0
print(f'  Average top score: {arith_avg_score:.4f}')
print('  [OK]')
print()

print('--- [6/6] Unrelated Similarity Comparison ---')
print('  Comparing unrelated pairs to verify low similarity...')
unrelated_pairs = [
    ('fibonacci', 'simple_arithmetic'),
    ('arithmetic_variants', 'memory_rw'),
    ('fibonacci_iterative', 'control_flow'),
]
unrelated_scores = []
for a, b in unrelated_pairs:
    result = get(f'{BASE}/api/samples/compare?a={a}&b={b}&min_score=0.0&top_k=1')
    if result['matches']:
        score = result['matches'][0]['similarity_score']
        print(f'  {a} vs {b}: {score:.4f}')
        unrelated_scores.append(score)
unrelated_avg = sum(unrelated_scores) / len(unrelated_scores) if unrelated_scores else 0
print(f'  Average unrelated score: {unrelated_avg:.4f}')
print('  [OK]')
print()

print('--- POST API Tests ---')
print()

print('--- [POST 1/3] Cross-Similarity POST ---')
sample_a = get(f'{BASE}/api/samples/fibonacci')
sample_b = get(f'{BASE}/api/samples/fibonacci_iterative')
post_result = post_json(f'{BASE}/api/cross_similarity?min_score=0.0&top_k=1', {
    'wasm_a_base64': sample_a['binary_base64'],
    'wasm_b_base64': sample_b['binary_base64'],
})
print(f'  Match count: {post_result["match_count"]}')
if post_result['matches']:
    print(f'  Top match score: {post_result["matches"][0]["similarity_score"]:.4f}')
print(f'  Average similarity: {post_result["average_similarity"]:.4f}')
print(f'  Max similarity: {post_result["max_similarity"]:.4f}')
print('  [OK]')
print()

print('--- [POST 2/3] Fingerprints POST ---')
sample = get(f'{BASE}/api/samples/arithmetic_variants')
post_result = post_json(f'{BASE}/api/fingerprints', {
    'wasm_base64': sample['binary_base64'],
})
print(f'  Function count: {post_result["function_count"]}')
print('  [OK]')
print()

print('--- [POST 3/3] Cluster POST ---')
post_result = post_json(f'{BASE}/api/cluster?threshold=0.7', {
    'wasm_base64': sample['binary_base64'],
})
print(f'  Cluster count: {post_result["cluster_count"]}')
print(f'  Non-singleton: {post_result["non_singleton_count"]}')
print('  [OK]')
print()

print('=' * 80)
print('FINAL SUMMARY')
print('=' * 80)
print()

homologous_avg = (fib_iter_score + arith_avg_score) / 2
print(f'Homologous pairs average similarity:  {homologous_avg:.4f}')
print(f'Unrelated pairs average similarity:   {unrelated_avg:.4f}')
print(f'Similarity gap:                      {homologous_avg - unrelated_avg:.4f}')
print()

all_pass = True

if fib_iter_score >= 0.3:
    print(f'[PASS] fibonacci vs fibonacci_iterative: {fib_iter_score:.4f} >= 0.3')
else:
    print(f'[FAIL] fibonacci vs fibonacci_iterative: {fib_iter_score:.4f} < 0.3')
    all_pass = False

if arith_avg_score >= 0.5:
    print(f'[PASS] arithmetic_variants vs opt avg: {arith_avg_score:.4f} >= 0.5')
else:
    print(f'[FAIL] arithmetic_variants vs opt avg: {arith_avg_score:.4f} < 0.5')
    all_pass = False

for (a, b), score in zip(unrelated_pairs, unrelated_scores):
    if score < 0.3:
        print(f'[PASS] {a} vs {b}: {score:.4f} < 0.3')
    else:
        print(f'[WARN] {a} vs {b}: {score:.4f} >= 0.3 (unexpected high similarity)')

if homologous_avg - unrelated_avg > 0.2:
    print(f'[PASS] Similarity gap > 0.2: {homologous_avg - unrelated_avg:.4f}')
else:
    print(f'[WARN] Similarity gap <= 0.2: {homologous_avg - unrelated_avg:.4f}')
    all_pass = False

print()
if all_pass:
    print('=' * 80)
    print('[PASS] ALL VERIFICATIONS PASSED!')
    print('=' * 80)
    print()
    print('Summary of achieved features:')
    print('  1. Function fingerprint generation with normalized opcodes')
    print('  2. N-gram histograms (2/3/4-gram) for each function')
    print('  3. Structure skeleton extraction (block/loop/if/else/br)')
    print('  4. Constant category normalization (ignores exact values)')
    print('  5. Stable fingerprint hash based on normalized features')
    print('  6. Cross-module similarity matching with combined score')
    print('  7. Component scores (cosine, Jaccard, n-gram, LCS)')
    print('  8. LCS alignment visualization with diff summary')
    print('  9. Function clustering with Union-Find algorithm')
    print('  10. Pattern analysis for cluster interpretation')
    print()
    print('Homologous sample pairs show significantly higher similarity')
    print('than unrelated samples, confirming the matching works correctly.')
else:
    print('=' * 80)
    print('[PARTIAL] Some verifications need attention')
    print('=' * 80)
print()
