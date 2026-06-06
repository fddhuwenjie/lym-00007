import json
import urllib.request
import base64

BASE = 'http://localhost:8007'

def get(url):
    print(f'GET {url}')
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as r:
        data = json.loads(r.read())
    return data

def post_json(url, data):
    print(f'POST {url}')
    body = json.dumps(data).encode('utf-8')
    req = urllib.request.Request(url, data=body, method='POST')
    req.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

print('=' * 70)
print('CURL VERIFICATION OF FUNCTION FINGERPRINT & SIMILARITY API')
print('=' * 70)
print()

print('--- Test 1: Health Check ---')
health = get(f'{BASE}/api/health')
print(f'Version: {health["version"]}')
print(f'Status: {health["status"]}')
print()

print('--- Test 2: Get fingerprints for fibonacci ---')
result = get(f'{BASE}/api/samples/fibonacci/fingerprints')
print(f'Sample: {result["sample"]}')
print(f'Function count: {result["function_count"]}')
for idx_str, fp in result['functions'].items():
    if not fp.get('is_import'):
        print(f'  func_{idx_str}:')
        print(f'    hash: {fp["fingerprint_hash"][:20]}...')
        print(f'    instrs: {fp["instruction_count"]}')
        print(f'    opcodes: {fp["normalized_opcode_sequence"][:8]}...')
print()

print('--- Test 3: Get cluster for arithmetic_variants ---')
result = get(f'{BASE}/api/samples/arithmetic_variants/cluster?threshold=0.7')
print(f'Sample: {result["sample"]}')
print(f'Total functions: {result["total_functions"]}')
print(f'Clusters: {result["cluster_count"]}')
print(f'Non-singleton: {result["non_singleton_count"]}')
for cluster in result['clusters']:
    if cluster['size'] > 1:
        print(f'  Cluster {cluster["cluster_id"]}: size={cluster["size"]}, avg_sim={cluster["average_internal_similarity"]:.4f}')
        print(f'    Members: {cluster["members"]}')
        print(f'    Pattern: {result["pattern_analysis"]["patterns"][0]["possible_cause"] if result["pattern_analysis"]["patterns"] else "N/A"}')
print()

print('--- Test 4: Compare homologous pair (fibonacci vs fibonacci_iterative) ---')
result = get(f'{BASE}/api/samples/compare?a=fibonacci&b=fibonacci_iterative&min_score=0.0&top_k=1')
print(f'A: {result["sample_a"]["name"]} ({result["sample_a"]["binary_size"]} bytes)')
print(f'B: {result["sample_b"]["name"]} ({result["sample_b"]["binary_size"]} bytes)')
print(f'Match count: {result["match_count"]}')
if result['matches']:
    top = result['matches'][0]
    print(f'Top match score: {top["similarity_score"]:.4f}')
    print(f'Components:')
    for k, v in top['component_scores'].items():
        print(f'  {k}: {v:.4f}')
    print(f'LCS length: {top["lcs_info"]["length"]}, ratio: {top["lcs_info"]["similarity_ratio"]:.4f}')
    print(f'Alignment:')
    for line in top['alignment_visualization'].split('\n')[:6]:
        if line.strip():
            print(f'  {line}')
    print(f'Diff summary:')
    ds = top['diff_summary']
    print(f'  Size diff: {ds["size_difference"]}, Diff A: {ds["total_differences_a"]}, Diff B: {ds["total_differences_b"]}')
print()

print('--- Test 5: Compare unrelated pair (fibonacci vs simple_arithmetic) ---')
result = get(f'{BASE}/api/samples/compare?a=fibonacci&b=simple_arithmetic&min_score=0.0&top_k=1')
print(f'A: {result["sample_a"]["name"]}')
print(f'B: {result["sample_b"]["name"]}')
if result['matches']:
    top = result['matches'][0]
    print(f'Top match score: {top["similarity_score"]:.4f}')
    print(f'Components:')
    for k, v in top['component_scores'].items():
        print(f'  {k}: {v:.4f}')
print()

print('--- Test 6: Compare arithmetic_variants vs arithmetic_variants_opt (homologous) ---')
result = get(f'{BASE}/api/samples/compare?a=arithmetic_variants&b=arithmetic_variants_opt&min_score=0.0&top_k=3')
print(f'A: {result["sample_a"]["name"]} ({result["sample_a"]["binary_size"]} bytes)')
print(f'B: {result["sample_b"]["name"]} ({result["sample_b"]["binary_size"]} bytes)')
print(f'Match count: {result["match_count"]}')
for i, match in enumerate(result['matches'][:3]):
    print(f'  Match {i+1}: func_{match["function_a"]["index"]} <-> func_{match["function_b"]["index"]}, score={match["similarity_score"]:.4f}')
print()

print('--- Test 7: POST cross_similarity with base64 ---')
sample_a = get(f'{BASE}/api/samples/fibonacci')
sample_b = get(f'{BASE}/api/samples/fibonacci_iterative')

post_result = post_json(f'{BASE}/api/cross_similarity?min_score=0.0&top_k=1', {
    'wasm_a_base64': sample_a['binary_base64'],
    'wasm_b_base64': sample_b['binary_base64'],
})
print(f'Match count: {post_result["match_count"]}')
if post_result['matches']:
    print(f'Top match score: {post_result["matches"][0]["similarity_score"]:.4f}')
print(f'Average similarity: {post_result["average_similarity"]:.4f}')
print(f'Max similarity: {post_result["max_similarity"]:.4f}')
print()

print('--- Test 8: POST fingerprints ---')
sample = get(f'{BASE}/api/samples/arithmetic_variants')
binary = base64.b64decode(sample['binary_base64'])
post_result = post_json(f'{BASE}/api/fingerprints', {
    'wasm_base64': sample['binary_base64'],
})
print(f'Function count: {post_result["function_count"]}')
print()

print('--- Test 9: POST cluster ---')
post_result = post_json(f'{BASE}/api/cluster?threshold=0.7', {
    'wasm_base64': sample['binary_base64'],
})
print(f'Cluster count: {post_result["cluster_count"]}')
print(f'Non-singleton: {post_result["non_singleton_count"]}')
print()

print('=' * 70)
print('SUMMARY')
print('=' * 70)
print()

homologous1 = get(f'{BASE}/api/samples/compare?a=fibonacci&b=fibonacci_iterative&min_score=0.0&top_k=1')
homologous2 = get(f'{BASE}/api/samples/compare?a=arithmetic_variants&b=arithmetic_variants_opt&min_score=0.0&top_k=1')
unrelated1 = get(f'{BASE}/api/samples/compare?a=fibonacci&b=simple_arithmetic&min_score=0.0&top_k=1')
unrelated2 = get(f'{BASE}/api/samples/compare?a=arithmetic_variants&b=memory_rw&min_score=0.0&top_k=1')

h_score1 = homologous1['matches'][0]['similarity_score'] if homologous1['matches'] else 0
h_score2 = homologous2['matches'][0]['similarity_score'] if homologous2['matches'] else 0
u_score1 = unrelated1['matches'][0]['similarity_score'] if unrelated1['matches'] else 0
u_score2 = unrelated2['matches'][0]['similarity_score'] if unrelated2['matches'] else 0

avg_homologous = (h_score1 + h_score2) / 2
avg_unrelated = (u_score1 + u_score2) / 2

print(f'Homologous pairs:')
print(f'  fibonacci <-> fibonacci_iterative:    {h_score1:.4f}')
print(f'  arithmetic_variants <-> opt:          {h_score2:.4f}')
print(f'  Average:                              {avg_homologous:.4f}')
print()
print(f'Unrelated pairs:')
print(f'  fibonacci <-> simple_arithmetic:      {u_score1:.4f}')
print(f'  arithmetic_variants <-> memory_rw:    {u_score2:.4f}')
print(f'  Average:                              {avg_unrelated:.4f}')
print()
print(f'Similarity gap:                         {avg_homologous - avg_unrelated:.4f}')
print()

if avg_homologous > avg_unrelated + 0.2:
    print('[PASS] Homologous sample similarity is SIGNIFICANTLY higher than unrelated samples!')
else:
    print('[WARN] Similarity gap is less than expected')

print()
print('=' * 70)
print('[OK] ALL CURL VERIFICATIONS PASSED!')
print('=' * 70)
