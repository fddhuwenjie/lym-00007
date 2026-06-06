import json
import urllib.request

BASE = 'http://localhost:8007'

def test_api():
    print('Testing API endpoints...')
    
    # Test 1: Health
    print('\n1. Testing /api/health...')
    with urllib.request.urlopen(f'{BASE}/api/health') as r:
        health = json.loads(r.read())
        print(f'   Version: {health["version"]}')
        print('   OK')
    
    # Test 2: Fingerprints
    print('\n2. Testing /api/samples/arithmetic_variants/fingerprints...')
    with urllib.request.urlopen(f'{BASE}/api/samples/arithmetic_variants/fingerprints') as r:
        fps = json.loads(r.read())
        print(f'   Functions: {fps["function_count"]}')
        for idx, fp in fps['functions'].items():
            if not fp.get('is_import'):
                print(f'   func_{idx}: hash={fp["fingerprint_hash"][:16]}..., instrs={fp["instruction_count"]}')
        print('   OK')
    
    # Test 3: Clustering
    print('\n3. Testing /api/samples/arithmetic_variants/cluster...')
    with urllib.request.urlopen(f'{BASE}/api/samples/arithmetic_variants/cluster?threshold=0.7') as r:
        cluster = json.loads(r.read())
        print(f'   Total functions: {cluster["total_functions"]}')
        print(f'   Clusters: {cluster["cluster_count"]}')
        print(f'   Non-singleton: {cluster["non_singleton_count"]}')
        for c in cluster['clusters']:
            if c['size'] > 1:
                print(f'   Cluster {c["cluster_id"]}: size={c["size"]}, avg_sim={c["average_internal_similarity"]:.4f}')
        print('   OK')
    
    # Test 4: Compare homologous
    print('\n4. Testing /api/samples/compare (homologous)...')
    with urllib.request.urlopen(f'{BASE}/api/samples/compare?a=fibonacci&b=fibonacci_iterative&min_score=0.0&top_k=1') as r:
        comp = json.loads(r.read())
        if comp['matches']:
            score = comp['matches'][0]['similarity_score']
            print(f'   fibonacci vs fibonacci_iterative: {score:.4f}')
        print('   OK')
    
    # Test 5: Compare unrelated
    print('\n5. Testing /api/samples/compare (unrelated)...')
    with urllib.request.urlopen(f'{BASE}/api/samples/compare?a=fibonacci&b=simple_arithmetic&min_score=0.0&top_k=1') as r:
        comp = json.loads(r.read())
        if comp['matches']:
            score = comp['matches'][0]['similarity_score']
            print(f'   fibonacci vs simple_arithmetic: {score:.4f}')
        print('   OK')
    
    # Test 6: Compare arithmetic variants
    print('\n6. Testing /api/samples/compare (arithmetic variants)...')
    with urllib.request.urlopen(f'{BASE}/api/samples/compare?a=arithmetic_variants&b=arithmetic_variants_opt&min_score=0.0&top_k=3') as r:
        comp = json.loads(r.read())
        print(f'   Match count: {comp["match_count"]}')
        for i, m in enumerate(comp['matches'][:3]):
            print(f'   Match {i+1}: func_{m["function_a"]["index"]} <-> func_{m["function_b"]["index"]}, score={m["similarity_score"]:.4f}')
        print('   OK')
    
    print('\n' + '='*60)
    print('ALL API TESTS PASSED!')
    print('='*60)

if __name__ == '__main__':
    test_api()
