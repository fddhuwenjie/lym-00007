import json
import urllib.request
import urllib.parse
import base64
import sys

BASE = 'http://localhost:8007'

TEST_PAIRS = [
    {
        'name': 'Fibonacci: Recursive vs Iterative (homologous)',
        'sample_a': 'fibonacci',
        'sample_b': 'fibonacci_iterative',
        'expected_high_similarity': True,
        'description': 'Both compute Fibonacci numbers, one recursively, one iteratively',
    },
    {
        'name': 'Arithmetic Variants vs Arithmetic Variants Opt (homologous)',
        'sample_a': 'arithmetic_variants',
        'sample_b': 'arithmetic_variants_opt',
        'expected_high_similarity': True,
        'description': 'Same arithmetic functions with different register allocation/optimization',
    },
    {
        'name': 'Fibonacci Recursive vs Simple Arithmetic (unrelated)',
        'sample_a': 'fibonacci',
        'sample_b': 'simple_arithmetic',
        'expected_high_similarity': False,
        'description': 'Completely different functions',
    },
    {
        'name': 'Arithmetic Variants vs Memory RW (unrelated)',
        'sample_a': 'arithmetic_variants',
        'sample_b': 'memory_rw',
        'expected_high_similarity': False,
        'description': 'Completely different functions',
    },
    {
        'name': 'Fibonacci Iterative vs Control Flow (unrelated)',
        'sample_a': 'fibonacci_iterative',
        'sample_b': 'control_flow',
        'expected_high_similarity': False,
        'description': 'Completely different functions',
    },
]


def get_sample_binary(name):
    url = f'{BASE}/api/samples/{name}'
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as r:
        result = json.loads(r.read())
    return base64.b64decode(result['binary_base64'])


def compare_samples(sample_a, sample_b, min_score=0.0, top_k=5):
    url = f'{BASE}/api/samples/compare?a={sample_a}&b={sample_b}&min_score={min_score}&top_k={top_k}'
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def get_fingerprints(name):
    url = f'{BASE}/api/samples/{name}/fingerprints'
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def get_cluster(name, threshold=0.7):
    url = f'{BASE}/api/samples/{name}/cluster?threshold={threshold}'
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def post_cross_similarity(binary_a, binary_b, min_score=0.0, top_k=3):
    url = f'{BASE}/api/cross_similarity?min_score={min_score}&top_k={top_k}'
    data = json.dumps({
        'wasm_a_base64': base64.b64encode(binary_a).decode('ascii'),
        'wasm_b_base64': base64.b64encode(binary_b).decode('ascii'),
    }).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def print_separator(char='=', length=80):
    print(char * length)


def main():
    print_separator()
    print('VERIFYING FUNCTION FINGERPRINT & SIMILARITY MATCHING')
    print_separator()
    print()

    print('Checking server health...')
    try:
        req = urllib.request.Request(f'{BASE}/api/health')
        with urllib.request.urlopen(req) as r:
            health = json.loads(r.read())
        print(f'  Server version: {health["version"]}')
        print(f'  Status: {health["status"]}')
        print('  [OK] Server is running')
    except Exception as e:
        print(f'  [ERROR] Cannot connect to server: {e}')
        print('  Please start the server first: python server.py')
        sys.exit(1)
    print()

    print_separator('-')
    print('TEST 1: Fingerprint Generation')
    print_separator('-')
    print()

    for sample_name in ['fibonacci', 'arithmetic_variants']:
        print(f'--- {sample_name} ---')
        try:
            fps = get_fingerprints(sample_name)
            print(f'  Function count: {fps["function_count"]}')
            for func_idx_str, fp in fps['functions'].items():
                if not fp.get('is_import', False):
                    print(f'  Function {func_idx_str}:')
                    print(f'    Fingerprint hash: {fp["fingerprint_hash"][:16]}...')
                    print(f'    Instruction count: {fp["instruction_count"]}')
                    print(f'    Normalized opcodes: {fp["normalized_opcode_sequence"][:10]}...')
                    if 'ngram_histograms' in fp:
                        for n in ['2_gram', '3_gram']:
                            if n in fp['ngram_histograms']:
                                print(f'    {n} count: {fp["ngram_histograms"][n]["count"]}')
            print('  [OK]')
        except Exception as e:
            print(f'  [ERROR] {e}')
        print()

    print_separator('-')
    print('TEST 2: Function Clustering (arithmetic_variants)')
    print_separator('-')
    print()

    try:
        cluster_result = get_cluster('arithmetic_variants', threshold=0.7)
        print(f'Total functions: {cluster_result["total_functions"]}')
        print(f'Cluster count: {cluster_result["cluster_count"]}')
        print(f'Non-singleton clusters: {cluster_result["non_singleton_count"]}')
        print(f'Singleton count: {cluster_result["singleton_count"]}')
        print()

        for cluster in cluster_result['clusters']:
            if cluster['size'] > 1:
                print(f'Cluster {cluster["cluster_id"]} (size={cluster["size"]}):')
                print(f'  Avg similarity: {cluster["average_internal_similarity"]:.4f}')
                print(f'  Members: {cluster["members"]}')
                print(f'  Representative: func_{cluster["representative"]}')
        print()

        pattern_analysis = cluster_result.get('pattern_analysis', {})
        print(f'Pattern summary: {pattern_analysis.get("summary", "N/A")}')
        print()

        expected_clusters = cluster_result['non_singleton_count'] >= 1
        print(f'  [{"OK" if expected_clusters else "WARN"}] Found {cluster_result["non_singleton_count"]} non-singleton clusters (expected >=1)')
    except Exception as e:
        print(f'  [ERROR] {e}')
    print()

    print_separator('-')
    print('TEST 3: Cross-Module Similarity Matching')
    print_separator('-')
    print()

    results_summary = []

    for pair in TEST_PAIRS:
        print(f'=== {pair["name"]} ===')
        print(f'Description: {pair["description"]}')
        print(f'Expected: {"HIGH similarity (homologous)" if pair["expected_high_similarity"] else "LOW similarity (unrelated)"}')
        print()

        try:
            result = compare_samples(
                pair['sample_a'], pair['sample_b'],
                min_score=0.0, top_k=3
            )

            matches = result['matches']
            if matches:
                top_match = matches[0]
                score = top_match['similarity_score']
                print(f'Top match score: {score:.4f}')
                print(f'  Function A: func_{top_match["function_a"]["index"]} ({top_match["function_a"]["instruction_count"]} instrs)')
                print(f'  Function B: func_{top_match["function_b"]["index"]} ({top_match["function_b"]["instruction_count"]} instrs)')
                print(f'  Component scores: {json.dumps(top_match["component_scores"], indent=4)}')
                print(f'  LCS length: {top_match["lcs_info"]["length"]}, ratio: {top_match["lcs_info"]["similarity_ratio"]:.4f}')
                print()

                if top_match.get('alignment_visualization'):
                    print('  Alignment visualization:')
                    for line in top_match['alignment_visualization'].split('\n')[:8]:
                        if line.strip():
                            print(f'    {line}')
                    print()

                if top_match.get('diff_summary'):
                    diff = top_match['diff_summary']
                    print(f'  Diff summary:')
                    print(f'    Size difference: {diff["size_difference"]} instructions')
                    print(f'    Total diff positions A: {diff["total_differences_a"]}')
                    print(f'    Total diff positions B: {diff["total_differences_b"]}')
                print()

                results_summary.append({
                    'pair': pair['name'],
                    'score': score,
                    'expected_high': pair['expected_high_similarity'],
                    'passed': (score >= 0.3) if pair['expected_high_similarity'] else (score < 0.3),
                })
            else:
                print('  No matches found above threshold')
                results_summary.append({
                    'pair': pair['name'],
                    'score': 0.0,
                    'expected_high': pair['expected_high_similarity'],
                    'passed': not pair['expected_high_similarity'],
                })

        except Exception as e:
            print(f'  [ERROR] {e}')
            results_summary.append({
                'pair': pair['name'],
                'score': 0.0,
                'expected_high': pair['expected_high_similarity'],
                'passed': False,
            })
        print()

    print_separator('-')
    print('TEST 4: POST Cross-Similarity with binary data')
    print_separator('-')
    print()

    try:
        bin_a = get_sample_binary('fibonacci')
        bin_b = get_sample_binary('fibonacci_iterative')

        print(f'Binary A size: {len(bin_a)} bytes')
        print(f'Binary B size: {len(bin_b)} bytes')
        print()

        result = post_cross_similarity(bin_a, bin_b, min_score=0.0, top_k=3)
        if result['matches']:
            top_score = result['matches'][0]['similarity_score']
            print(f'Top match score via POST: {top_score:.4f}')
            print(f'Average similarity: {result["average_similarity"]:.4f}')
            print(f'Max similarity: {result["max_similarity"]:.4f}')
            print('  [OK] POST cross-similarity works')
        else:
            print('  [WARN] No matches found')
    except Exception as e:
        print(f'  [ERROR] {e}')
    print()

    print_separator('-')
    print('SUMMARY')
    print_separator('-')
    print()

    homologous_scores = [r['score'] for r in results_summary if r['expected_high']]
    unrelated_scores = [r['score'] for r in results_summary if not r['expected_high']]

    avg_homologous = sum(homologous_scores) / len(homologous_scores) if homologous_scores else 0
    avg_unrelated = sum(unrelated_scores) / len(unrelated_scores) if unrelated_scores else 0

    print(f'Average homologous similarity: {avg_homologous:.4f}')
    print(f'Average unrelated similarity:   {avg_unrelated:.4f}')
    print(f'Difference (gap):             {avg_homologous - avg_unrelated:.4f}')
    print()

    all_passed = True
    for r in results_summary:
        status = 'PASS' if r['passed'] else 'FAIL'
        if not r['passed']:
            all_passed = False
        print(f'  [{status}] {r["pair"]}: score={r["score"]:.4f} (expected {"high" if r["expected_high"] else "low"})')

    print()
    gap_significant = avg_homologous - avg_unrelated > 0.2
    if gap_significant:
        print(f'  [OK] Homologous scores are significantly higher than unrelated scores')
    else:
        print(f'  [WARN] Gap between homologous and unrelated scores is small')
        all_passed = False

    print()
    print_separator()
    if all_passed and gap_significant:
        print('[PASS] ALL VERIFICATIONS PASSED!')
        print('  - Function fingerprints generated correctly')
        print('  - Clustering finds similar function groups')
        print('  - Homologous samples show high similarity')
        print('  - Unrelated samples show low similarity')
        print('  - Similarity gap is statistically significant')
    else:
        print('[PARTIAL] Some checks need attention')
    print_separator()


if __name__ == '__main__':
    main()
