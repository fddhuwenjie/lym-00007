import json
import urllib.request
import sys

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
    except Exception as e:
        results.append({
            'a': a, 'b': b, 'type': pair_type, 'error': str(e)
        })

output = {
    'results': results,
    'summary': {}
}

if homologous_scores:
    output['summary']['homologous'] = {
        'average': sum(homologous_scores) / len(homologous_scores),
        'min': min(homologous_scores),
        'max': max(homologous_scores),
        'count': len(homologous_scores)
    }

if unrelated_scores:
    output['summary']['unrelated'] = {
        'average': sum(unrelated_scores) / len(unrelated_scores),
        'min': min(unrelated_scores),
        'max': max(unrelated_scores),
        'count': len(unrelated_scores)
    }

if homologous_scores and unrelated_scores:
    avg_hom = sum(homologous_scores) / len(homologous_scores)
    avg_unrel = sum(unrelated_scores) / len(unrelated_scores)
    min_hom = min(homologous_scores)
    max_unrel = max(unrelated_scores)
    
    output['summary']['gap'] = {
        'average_gap': avg_hom - avg_unrel,
        'min_gap': min_hom - max_unrel,
        'all_hom_gt_unrel': all(h > u for h in homologous_scores for u in unrelated_scores),
        'average_gap_gt_02': (avg_hom - avg_unrel) > 0.2
    }

with open('verification_results.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

print(json.dumps(output, indent=2, ensure_ascii=False))
