import json
import urllib.request

BASE = 'http://localhost:8007'

def get(url):
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

pairs = [
    ('fibonacci', 'fibonacci_iterative', 'homologous'),
    ('arithmetic_variants', 'arithmetic_variants_opt', 'homologous'),
    ('fibonacci', 'simple_arithmetic', 'unrelated'),
    ('arithmetic_variants', 'memory_rw', 'unrelated'),
    ('fibonacci_iterative', 'control_flow', 'unrelated'),
]

print('=' * 100)
print('DETAILED COMPONENT SCORE ANALYSIS')
print('=' * 100)
print()

for a, b, pair_type in pairs:
    print(f'--- {a} <-> {b} ({pair_type}) ---')
    result = get(f'{BASE}/api/samples/compare?a={a}&b={b}&min_score=0.0&top_k=1')
    if result['matches']:
        top = result['matches'][0]
        score = top['similarity_score']
        comp = top['component_scores']
        lcs = top['lcs_info']
        
        print(f'  Overall score: {score:.4f}')
        print(f'  Components:')
        for k, v in comp.items():
            print(f'    {k:20s}: {v:.4f} (weighted: {v:.4f} * ? = ?)')
        print(f'  LCS length: {lcs["length"]}, ratio: {lcs["similarity_ratio"]:.4f}')
        
        # Get the function opcodes to understand the difference
        fp_a = get(f'{BASE}/api/samples/{a}/fingerprints')
        fp_b = get(f'{BASE}/api/samples/{b}/fingerprints')
        
        # Find the matching functions
        func_a_idx = top['function_a']['index']
        func_b_idx = top['function_b']['index']
        
        opcodes_a = fp_a['functions'][str(func_a_idx)]['normalized_opcode_sequence']
        opcodes_b = fp_b['functions'][str(func_b_idx)]['normalized_opcode_sequence']
        skeleton_a = fp_a['functions'][str(func_a_idx)]['structure_skeleton']
        skeleton_b = fp_b['functions'][str(func_b_idx)]['structure_skeleton']
        
        print(f'  Func A ({func_a_idx}) opcodes ({len(opcodes_a)}): {opcodes_a[:15]}...')
        print(f'  Func B ({func_b_idx}) opcodes ({len(opcodes_b)}): {opcodes_b[:15]}...')
        print(f'  Func A skeleton: {skeleton_a}')
        print(f'  Func B skeleton: {skeleton_b}')
        print(f'  Opcode overlap: {len(set(opcodes_a) & set(opcodes_b))}/{len(set(opcodes_a) | set(opcodes_b))} unique')
    print()

print('=' * 100)
print('SUMMARY')
print('=' * 100)
print()

homologous_scores = []
unrelated_scores = []

for a, b, pair_type in pairs:
    result = get(f'{BASE}/api/samples/compare?a={a}&b={b}&min_score=0.0&top_k=1')
    if result['matches']:
        score = result['matches'][0]['similarity_score']
        if pair_type == 'homologous':
            homologous_scores.append(score)
        else:
            unrelated_scores.append(score)
        print(f'  {a} <-> {b} ({pair_type}): {score:.4f}')

avg_hom = sum(homologous_scores) / len(homologous_scores) if homologous_scores else 0
avg_unrel = sum(unrelated_scores) / len(unrelated_scores) if unrelated_scores else 0

print()
print(f'Average homologous: {avg_hom:.4f}')
print(f'Average unrelated:   {avg_unrel:.4f}')
print(f'Gap:                {avg_hom - avg_unrel:.4f}')
print()
if avg_hom > avg_unrel + 0.2:
    print('[PASS] Gap > 0.2')
else:
    print('[FAIL] Gap <= 0.2 - NEEDS FIX')
