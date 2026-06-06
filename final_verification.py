import json
import urllib.request

BASE = 'http://localhost:8007'

def get(url):
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

pairs = [
    ('fibonacci', 'fibonacci_iterative', 'homologous'),
    ('arithmetic_variants', 'arithmetic_variants_opt', 'homologous'),
    ('fibonacci', 'simple_arithmetic', 'unrelated'),
    ('arithmetic_variants', 'memory_rw', 'unrelated'),
    ('fibonacci_iterative', 'control_flow', 'unrelated'),
    ('fibonacci', 'memory_rw', 'unrelated'),
]

print('=' * 100)
print('FINAL VERIFICATION: Function Fingerprint Similarity')
print('=' * 100)
print()
print('Testing sample pairs:')
print(f'  Homologous: fibonacci <-> fibonacci_iterative, arithmetic_variants <-> arithmetic_variants_opt')
print(f'  Unrelated:   fibonacci <-> simple_arithmetic, arithmetic_variants <-> memory_rw,')
print(f'               fibonacci_iterative <-> control_flow, fibonacci <-> memory_rw')
print()
print('=' * 100)
print()

results = []
homologous_scores = []
unrelated_scores = []

for a, b, pair_type in pairs:
    try:
        result = get(f'{BASE}/api/samples/compare?a={a}&b={b}&min_score=0.0&top_k=1')
        if result['matches']:
            top = result['matches'][0]
            score = top['similarity_score']
            comp = top['component_scores']
            
            results.append({
                'a': a, 'b': b, 'type': pair_type, 'score': score,
                'components': comp
            })
            
            if pair_type == 'homologous':
                homologous_scores.append(score)
            else:
                unrelated_scores.append(score)
            
            type_marker = '[HOM]' if pair_type == 'homologous' else '[REL]'
            print(f'{type_marker} {a:25s} <-> {b:25s} : {score:.4f}')
            print(f'       Components: sig_cos={comp["signature_cosine"]:.3f}, op_jac={comp["opcodes_jaccard"]:.3f}, '
                  f'skel_seq={comp["skeleton_seq"]:.3f}, ngram={comp["ngram_avg"]:.3f}, '
                  f'lcs={comp["lcs_ratio"]:.3f}, edit={comp["edit_sim"]:.3f}')
        else:
            print(f'[---] {a:25s} <-> {b:25s} : NO MATCHES')
    except Exception as e:
        print(f'[ERR] {a:25s} <-> {b:25s} : ERROR: {e}')

print()
print('=' * 100)
print('SUMMARY')
print('=' * 100)
print()

if homologous_scores:
    avg_hom = sum(homologous_scores) / len(homologous_scores)
    min_hom = min(homologous_scores)
    max_hom = max(homologous_scores)
    print(f'Homologous pairs:')
    print(f'  Average: {avg_hom:.4f}')
    print(f'  Min:     {min_hom:.4f}')
    print(f'  Max:     {max_hom:.4f}')
    print()

if unrelated_scores:
    avg_unrel = sum(unrelated_scores) / len(unrelated_scores)
    min_unrel = min(unrelated_scores)
    max_unrel = max(unrelated_scores)
    print(f'Unrelated pairs:')
    print(f'  Average: {avg_unrel:.4f}')
    print(f'  Min:     {min_unrel:.4f}')
    print(f'  Max:     {max_unrel:.4f}')
    print()

if homologous_scores and unrelated_scores:
    gap = avg_hom - avg_unrel
    min_gap = min_hom - max_unrel
    print(f'Gap Analysis:')
    print(f'  Average gap (hom_avg - unrel_avg): {gap:.4f}')
    print(f'  Min gap (hom_min - unrel_max):    {min_gap:.4f}')
    print()
    
    all_pass = True
    for h in homologous_scores:
        for u in unrelated_scores:
            if h <= u:
                print(f'[FAIL] Homologous {h:.4f} <= Unrelated {u:.4f}')
                all_pass = False
    
    if all_pass:
        print('[PASS] All homologous scores > all unrelated scores')
    
    if gap > 0.2 and min_gap > 0:
        print('[PASS] Average gap > 0.2, and all homologous > unrelated')
    else:
        if gap <= 0.2:
            print(f'[FAIL] Average gap {gap:.4f} <= 0.2')
        if min_gap <= 0:
            print(f'[FAIL] Min gap {min_gap:.4f} <= 0')

print()
print('=' * 100)
print('VERIFICATION WITH CURL COMMANDS')
print('=' * 100)
print()
print('Test homologous high similarity:')
print(f'  curl "{BASE}/api/samples/compare?a=arithmetic_variants&b=arithmetic_variants_opt&min_score=0.0&top_k=3"')
print()
print('Test homologous fibonacci:')
print(f'  curl "{BASE}/api/samples/compare?a=fibonacci&b=fibonacci_iterative&min_score=0.0&top_k=1"')
print()
print('Test unrelated low similarity:')
print(f'  curl "{BASE}/api/samples/compare?a=fibonacci&b=simple_arithmetic&min_score=0.0&top_k=1"')
print()
print('Test clustering:')
print(f'  curl "{BASE}/api/samples/arithmetic_variants/cluster?threshold=0.7"')
print()
print('Test POST cross_similarity:')
print(f'  curl -X POST -H "Content-Type: application/octet-stream" --data-binary @sample1.wasm "{BASE}/api/cross_similarity?threshold=0.0" -F module_b=@sample2.wasm')
print()
