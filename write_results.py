import json
import urllib.request
import sys

BASE = 'http://localhost:8007'

results = {}

try:
    print('Testing health...')
    r = urllib.request.urlopen(f'{BASE}/api/health')
    results['health'] = json.loads(r.read())
    
    print('Testing fingerprints...')
    r = urllib.request.urlopen(f'{BASE}/api/samples/arithmetic_variants/fingerprints')
    results['fingerprints'] = json.loads(r.read())
    
    print('Testing cluster...')
    r = urllib.request.urlopen(f'{BASE}/api/samples/arithmetic_variants/cluster?threshold=0.7')
    results['cluster'] = json.loads(r.read())
    
    print('Testing compare homologous...')
    r = urllib.request.urlopen(f'{BASE}/api/samples/compare?a=fibonacci&b=fibonacci_iterative&min_score=0.0&top_k=1')
    results['compare_homologous1'] = json.loads(r.read())
    
    print('Testing compare arithmetic variants...')
    r = urllib.request.urlopen(f'{BASE}/api/samples/compare?a=arithmetic_variants&b=arithmetic_variants_opt&min_score=0.0&top_k=3')
    results['compare_homologous2'] = json.loads(r.read())
    
    print('Testing compare unrelated 1...')
    r = urllib.request.urlopen(f'{BASE}/api/samples/compare?a=fibonacci&b=simple_arithmetic&min_score=0.0&top_k=1')
    results['compare_unrelated1'] = json.loads(r.read())
    
    print('Testing compare unrelated 2...')
    r = urllib.request.urlopen(f'{BASE}/api/samples/compare?a=arithmetic_variants&b=memory_rw&min_score=0.0&top_k=1')
    results['compare_unrelated2'] = json.loads(r.read())
    
    print('Testing compare unrelated 3...')
    r = urllib.request.urlopen(f'{BASE}/api/samples/compare?a=fibonacci_iterative&b=control_flow&min_score=0.0&top_k=1')
    results['compare_unrelated3'] = json.loads(r.read())
    
    with open('api_results.json', 'w') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print('Results written to api_results.json')
    
except Exception as e:
    print(f'Error: {e}')
    with open('api_error.txt', 'w') as f:
        f.write(str(e))
    sys.exit(1)
