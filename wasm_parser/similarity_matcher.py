from collections import Counter
from .function_fingerprint import ModuleFingerprintGenerator, FunctionFingerprint


def cosine_similarity(vec_a, vec_b):
    if not vec_a or not vec_b:
        return 0.0
    
    keys = set(vec_a.keys()) | set(vec_b.keys())
    dot_product = sum(vec_a.get(k, 0) * vec_b.get(k, 0) for k in keys)
    
    mag_a = sum(v * v for v in vec_a.values()) ** 0.5
    mag_b = sum(v * v for v in vec_b.values()) ** 0.5
    
    if mag_a == 0 or mag_b == 0:
        return 0.0
    
    return dot_product / (mag_a * mag_b)


def jaccard_similarity(set_a, set_b):
    if not set_a or not set_b:
        return 0.0
    intersection = len(set(set_a) & set(set_b))
    union = len(set(set_a) | set(set_b))
    return intersection / union if union > 0 else 0.0


def levenshtein_distance(seq_a, seq_b):
    m, n = len(seq_a), len(seq_b)
    if m == 0:
        return n
    if n == 0:
        return m
    
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if seq_a[i - 1] == seq_b[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + cost
            )
    
    return dp[m][n]


def edit_distance_similarity(seq_a, seq_b):
    if not seq_a and not seq_b:
        return 1.0
    if not seq_a or not seq_b:
        return 0.0
    
    distance = levenshtein_distance(seq_a, seq_b)
    max_len = max(len(seq_a), len(seq_b))
    return 1.0 - (distance / max_len)


def skeleton_sequence_similarity(skel_a, skel_b):
    if not skel_a and not skel_b:
        return 0.0
    if not skel_a or not skel_b:
        return 0.0
    
    min_len = min(len(skel_a), len(skel_b))
    matches = 0
    for i in range(min_len):
        if skel_a[i] == skel_b[i]:
            matches += 1
    
    seq_match = matches / max(len(skel_a), len(skel_b))
    
    set_sim = jaccard_similarity(skel_a, skel_b)
    
    complexity_penalty_a = min(1.0, len(skel_a) / 4.0)
    complexity_penalty_b = min(1.0, len(skel_b) / 4.0)
    complexity_factor = (complexity_penalty_a + complexity_penalty_b) / 2.0
    
    return (0.6 * seq_match + 0.4 * set_sim) * complexity_factor


def longest_common_subsequence(seq_a, seq_b):
    m, n = len(seq_a), len(seq_b)
    if m == 0 or n == 0:
        return [], 0
    
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if seq_a[i - 1] == seq_b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    
    lcs = []
    i, j = m, n
    while i > 0 and j > 0:
        if seq_a[i - 1] == seq_b[j - 1]:
            lcs.append(seq_a[i - 1])
            i -= 1
            j -= 1
        elif dp[i - 1][j] > dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
    
    lcs.reverse()
    return lcs, dp[m][n]


def lcs_with_alignment(seq_a, seq_b):
    m, n = len(seq_a), len(seq_b)
    if m == 0 or n == 0:
        return {
            'lcs': [],
            'length': 0,
            'aligned_a': seq_a,
            'aligned_b': seq_b,
            'alignment_markers': [' '] * max(m, n),
            'diff_positions_a': list(range(m)),
            'diff_positions_b': list(range(n)),
        }
    
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if seq_a[i - 1] == seq_b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    
    lcs = []
    aligned_a = []
    aligned_b = []
    markers = []
    diff_pos_a = []
    diff_pos_b = []
    
    i, j = m, n
    while i > 0 or j > 0:
        if i > 0 and j > 0 and seq_a[i - 1] == seq_b[j - 1]:
            lcs.append(seq_a[i - 1])
            aligned_a.append(seq_a[i - 1])
            aligned_b.append(seq_b[j - 1])
            markers.append('|')
            i -= 1
            j -= 1
        elif j > 0 and (i == 0 or dp[i][j - 1] >= dp[i - 1][j]):
            aligned_a.append('-')
            aligned_b.append(seq_b[j - 1])
            markers.append(' ')
            diff_pos_b.append(j - 1)
            j -= 1
        else:
            aligned_a.append(seq_a[i - 1])
            aligned_b.append('-')
            markers.append(' ')
            diff_pos_a.append(i - 1)
            i -= 1
    
    lcs.reverse()
    aligned_a.reverse()
    aligned_b.reverse()
    markers.reverse()
    diff_pos_a.reverse()
    diff_pos_b.reverse()
    
    return {
        'lcs': lcs,
        'length': len(lcs),
        'similarity_ratio': len(lcs) / max(m, n) if max(m, n) > 0 else 0,
        'aligned_a': aligned_a,
        'aligned_b': aligned_b,
        'alignment_markers': markers,
        'diff_positions_a': diff_pos_a,
        'diff_positions_b': diff_pos_b,
    }


def ngram_jaccard_similarity(ngrams_a, ngrams_b):
    if not ngrams_a or not ngrams_b:
        return 0.0
    
    keys_a = set(ngrams_a.keys())
    keys_b = set(ngrams_b.keys())
    intersection = keys_a & keys_b
    union = keys_a | keys_b
    
    if not union:
        return 0.0
    
    return len(intersection) / len(union)


def combined_similarity(fp_a, fp_b):
    sig_cosine = cosine_similarity(
        fp_a.get('normalized_structure_signature', {}),
        fp_b.get('normalized_structure_signature', {})
    )
    
    opcodes_jaccard = jaccard_similarity(
        fp_a.get('normalized_opcodes', []),
        fp_b.get('normalized_opcodes', [])
    )
    
    skel_a = fp_a.get('structure_skeleton', [])
    skel_b = fp_b.get('structure_skeleton', [])
    skeleton_seq = skeleton_sequence_similarity(skel_a, skel_b)
    skeleton_jaccard = jaccard_similarity(skel_a, skel_b)
    
    ngram_scores = []
    for n in [2, 3, 4]:
        hist_a = fp_a.get('ngram_histograms', {}).get(n, {})
        hist_b = fp_b.get('ngram_histograms', {}).get(n, {})
        if hist_a and hist_b:
            nj = ngram_jaccard_similarity(hist_a, hist_b)
            ngram_scores.append(nj)
    
    ngram_avg = sum(ngram_scores) / len(ngram_scores) if ngram_scores else 0
    
    opcodes_a = fp_a.get('normalized_opcodes', [])
    opcodes_b = fp_b.get('normalized_opcodes', [])
    lcs_result = lcs_with_alignment(opcodes_a, opcodes_b)
    lcs_ratio = lcs_result['similarity_ratio']
    
    edit_sim = edit_distance_similarity(opcodes_a, opcodes_b)
    
    weights = {
        'signature_cosine': 0.12,
        'opcodes_jaccard': 0.12,
        'skeleton_seq': 0.18,
        'ngram_avg': 0.32,
        'lcs_ratio': 0.18,
        'edit_sim': 0.08,
    }
    
    total = (
        weights['signature_cosine'] * sig_cosine +
        weights['opcodes_jaccard'] * opcodes_jaccard +
        weights['skeleton_seq'] * skeleton_seq +
        weights['ngram_avg'] * ngram_avg +
        weights['lcs_ratio'] * lcs_ratio +
        weights['edit_sim'] * edit_sim
    )
    
    return {
        'overall_score': round(total, 6),
        'component_scores': {
            'signature_cosine': round(sig_cosine, 6),
            'opcodes_jaccard': round(opcodes_jaccard, 6),
            'skeleton_seq': round(skeleton_seq, 6),
            'skeleton_jaccard': round(skeleton_jaccard, 6),
            'ngram_avg': round(ngram_avg, 6),
            'lcs_ratio': round(lcs_ratio, 6),
            'edit_sim': round(edit_sim, 6),
        },
        'lcs_result': lcs_result,
    }


class CrossModuleMatcher:
    def __init__(self, parser_a, parser_b):
        self.parser_a = parser_a
        self.parser_b = parser_b
        self.gen_a = ModuleFingerprintGenerator(parser_a)
        self.gen_b = ModuleFingerprintGenerator(parser_b)
        self.fps_a = self.gen_a.get_all_fingerprints_for_matching()
        self.fps_b = self.gen_b.get_all_fingerprints_for_matching()
    
    def find_best_matches(self, min_score=0.0, top_k_per_function=1):
        matches = []
        
        for idx_a, fp_a in self.fps_a.items():
            function_matches = []
            for idx_b, fp_b in self.fps_b.items():
                sim = combined_similarity(fp_a, fp_b)
                if sim['overall_score'] >= min_score:
                    function_matches.append({
                        'function_a': idx_a,
                        'function_b': idx_b,
                        **sim
                    })
            
            function_matches.sort(key=lambda x: x['overall_score'], reverse=True)
            matches.extend(function_matches[:top_k_per_function])
        
        matches.sort(key=lambda x: x['overall_score'], reverse=True)
        
        return matches
    
    def get_alignment_visualization(self, match, max_display_length=80):
        aligned_a = match['lcs_result']['aligned_a']
        aligned_b = match['lcs_result']['aligned_b']
        markers = match['lcs_result']['alignment_markers']
        
        lines_a = []
        lines_b = []
        lines_m = []
        
        current_a = []
        current_b = []
        current_m = []
        current_len = 0
        
        for i, (a, b, m) in enumerate(zip(aligned_a, aligned_b, markers)):
            token_a = str(a)
            token_b = str(b)
            max_token_len = max(len(token_a), len(token_b))
            
            if current_len + max_token_len + 1 > max_display_length and current_len > 0:
                lines_a.append(' '.join(current_a))
                lines_b.append(' '.join(current_b))
                lines_m.append(' '.join(current_m))
                current_a = []
                current_b = []
                current_m = []
                current_len = 0
            
            current_a.append(token_a.ljust(max_token_len))
            current_b.append(token_b.ljust(max_token_len))
            current_m.append(m.ljust(max_token_len))
            current_len += max_token_len + 1
        
        if current_a:
            lines_a.append(' '.join(current_a))
            lines_b.append(' '.join(current_b))
            lines_m.append(' '.join(current_m))
        
        visualization = []
        for la, lm, lb in zip(lines_a, lines_m, lines_b):
            visualization.append(f'A: {la}')
            visualization.append(f'   {lm}')
            visualization.append(f'B: {lb}')
            visualization.append('')
        
        return '\n'.join(visualization)
    
    def get_diff_summary(self, match):
        fp_a = self.fps_a[match['function_a']]
        fp_b = self.fps_b[match['function_b']]
        
        diff_a = match['lcs_result']['diff_positions_a']
        diff_b = match['lcs_result']['diff_positions_b']
        
        opcodes_a = fp_a['normalized_opcodes']
        opcodes_b = fp_b['normalized_opcodes']
        
        diff_details_a = []
        for pos in diff_a[:10]:
            if pos < len(opcodes_a):
                diff_details_a.append({
                    'position': pos,
                    'opcode': opcodes_a[pos]
                })
        
        diff_details_b = []
        for pos in diff_b[:10]:
            if pos < len(opcodes_b):
                diff_details_b.append({
                    'position': pos,
                    'opcode': opcodes_b[pos]
                })
        
        return {
            'total_differences_a': len(diff_a),
            'total_differences_b': len(diff_b),
            'sample_differences_a': diff_details_a,
            'sample_differences_b': diff_details_b,
            'instruction_count_a': len(opcodes_a),
            'instruction_count_b': len(opcodes_b),
            'size_difference': abs(len(opcodes_a) - len(opcodes_b)),
        }
    
    def match_all(self, min_score=0.3, top_k_per_function=3):
        raw_matches = self.find_best_matches(min_score=min_score, top_k_per_function=top_k_per_function)
        
        formatted_matches = []
        for match in raw_matches:
            fp_a = self.fps_a[match['function_a']]
            fp_b = self.fps_b[match['function_b']]
            
            formatted = {
                'function_a': {
                    'index': match['function_a'],
                    'instruction_count': fp_a['instruction_count'],
                    'fingerprint_hash': fp_a['fingerprint_hash'],
                },
                'function_b': {
                    'index': match['function_b'],
                    'instruction_count': fp_b['instruction_count'],
                    'fingerprint_hash': fp_b['fingerprint_hash'],
                },
                'similarity_score': match['overall_score'],
                'component_scores': match['component_scores'],
                'lcs_info': {
                    'length': match['lcs_result']['length'],
                    'similarity_ratio': match['lcs_result']['similarity_ratio'],
                    'lcs_opcodes': match['lcs_result']['lcs'][:50],
                },
                'alignment_visualization': self.get_alignment_visualization(match),
                'diff_summary': self.get_diff_summary(match),
            }
            formatted_matches.append(formatted)
        
        functions_a_info = []
        for idx, fp in self.fps_a.items():
            functions_a_info.append({
                'index': idx,
                'instruction_count': fp['instruction_count'],
                'fingerprint_hash': fp['fingerprint_hash'],
            })
        
        functions_b_info = []
        for idx, fp in self.fps_b.items():
            functions_b_info.append({
                'index': idx,
                'instruction_count': fp['instruction_count'],
                'fingerprint_hash': fp['fingerprint_hash'],
            })
        
        return {
            'module_a_functions': functions_a_info,
            'module_b_functions': functions_b_info,
            'match_count': len(formatted_matches),
            'matches': formatted_matches,
            'average_similarity': round(
                sum(m['similarity_score'] for m in formatted_matches) / len(formatted_matches), 6
            ) if formatted_matches else 0.0,
            'max_similarity': round(
                max((m['similarity_score'] for m in formatted_matches), default=0.0), 6
            ),
        }
