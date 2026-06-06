from collections import defaultdict
from .function_fingerprint import ModuleFingerprintGenerator
from .similarity_matcher import combined_similarity


class UnionFind:
    def __init__(self, elements):
        self.parent = {e: e for e in elements}
        self.rank = {e: 0 for e in elements}
        self.size = {e: 1 for e in elements}
    
    def find(self, x):
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]
    
    def union(self, x, y):
        x_root = self.find(x)
        y_root = self.find(y)
        
        if x_root == y_root:
            return False
        
        if self.rank[x_root] < self.rank[y_root]:
            self.parent[x_root] = y_root
            self.size[y_root] += self.size[x_root]
        else:
            self.parent[y_root] = x_root
            self.size[x_root] += self.size[y_root]
            if self.rank[x_root] == self.rank[y_root]:
                self.rank[x_root] += 1
        
        return True


class FunctionClusterer:
    def __init__(self, parser):
        self.parser = parser
        self.gen = ModuleFingerprintGenerator(parser)
        self.fps = self.gen.get_all_fingerprints_for_matching()
    
    def cluster_functions(self, threshold=0.7):
        func_indices = list(self.fps.keys())
        
        if len(func_indices) < 2:
            return {
                'cluster_count': len(func_indices),
                'clusters': [
                    {
                        'cluster_id': i,
                        'size': 1,
                        'representative': idx,
                        'members': [idx],
                        'internal_similarities': [],
                        'average_internal_similarity': 1.0,
                    } for i, idx in enumerate(func_indices)
                ],
                'singleton_count': len(func_indices),
                'threshold': threshold,
            }
        
        uf = UnionFind(func_indices)
        similarities = {}
        
        for i, idx_a in enumerate(func_indices):
            for idx_b in func_indices[i + 1:]:
                fp_a = self.fps[idx_a]
                fp_b = self.fps[idx_b]
                sim = combined_similarity(fp_a, fp_b)
                similarities[(idx_a, idx_b)] = sim['overall_score']
                similarities[(idx_b, idx_a)] = sim['overall_score']
                
                if sim['overall_score'] >= threshold:
                    uf.union(idx_a, idx_b)
        
        clusters_map = defaultdict(list)
        for idx in func_indices:
            root = uf.find(idx)
            clusters_map[root].append(idx)
        
        clusters = []
        cluster_id = 0
        singleton_count = 0
        
        for root, members in clusters_map.items():
            size = len(members)
            if size == 1:
                singleton_count += 1
            
            internal_sims = []
            if size > 1:
                for i, a in enumerate(members):
                    for b in members[i + 1:]:
                        internal_sims.append(similarities.get((a, b), 0.0))
            
            avg_sim = sum(internal_sims) / len(internal_sims) if internal_sims else 1.0
            
            representative = self._select_representative(members, similarities)
            
            clusters.append({
                'cluster_id': cluster_id,
                'size': size,
                'representative': representative,
                'representative_info': self._get_function_info(representative),
                'members': sorted(members),
                'member_info': [self._get_function_info(m) for m in sorted(members)],
                'internal_similarities': [round(s, 6) for s in internal_sims],
                'average_internal_similarity': round(avg_sim, 6),
                'min_internal_similarity': round(min(internal_sims), 6) if internal_sims else 1.0,
                'max_internal_similarity': round(max(internal_sims), 6) if internal_sims else 1.0,
            })
            cluster_id += 1
        
        clusters.sort(key=lambda c: (-c['size'], -c['average_internal_similarity']))
        for i, c in enumerate(clusters):
            c['cluster_id'] = i
        
        return {
            'cluster_count': len(clusters),
            'clusters': clusters,
            'singleton_count': singleton_count,
            'non_singleton_count': len(clusters) - singleton_count,
            'threshold': threshold,
            'total_functions': len(func_indices),
        }
    
    def _select_representative(self, members, similarities):
        if len(members) == 1:
            return members[0]
        
        best_member = members[0]
        best_avg = -1
        
        for member in members:
            sims = []
            for other in members:
                if other != member:
                    sims.append(similarities.get((member, other), 0.0))
            avg = sum(sims) / len(sims) if sims else 0
            if avg > best_avg:
                best_avg = avg
                best_member = member
        
        return best_member
    
    def _get_function_info(self, func_idx):
        fp = self.fps.get(func_idx, {})
        return {
            'index': func_idx,
            'instruction_count': fp.get('instruction_count', 0),
            'fingerprint_hash': fp.get('fingerprint_hash', ''),
            'normalized_opcode_count': len(fp.get('normalized_opcodes', [])),
        }
    
    def cluster_with_multiple_thresholds(self, thresholds=None):
        if thresholds is None:
            thresholds = [0.5, 0.6, 0.7, 0.8, 0.9]
        
        results = {}
        for t in thresholds:
            results[str(t)] = self.cluster_functions(threshold=t)
        
        return {
            'thresholds_analyzed': thresholds,
            'results_by_threshold': results,
        }


def analyze_cluster_patterns(cluster_result):
    clusters = cluster_result['clusters']
    patterns = []
    
    for cluster in clusters:
        if cluster['size'] > 1:
            pattern = {
                'cluster_id': cluster['cluster_id'],
                'size': cluster['size'],
                'avg_similarity': cluster['average_internal_similarity'],
                'possible_cause': _guess_pattern_cause(cluster),
                'members': cluster['members'],
            }
            patterns.append(pattern)
    
    return {
        'pattern_count': len(patterns),
        'patterns': patterns,
        'summary': _generate_summary(patterns, cluster_result),
    }


def _guess_pattern_cause(cluster):
    size = cluster['size']
    avg_sim = cluster['average_internal_similarity']
    
    if size >= 3 and avg_sim >= 0.9:
        return 'Highly similar functions - possibly loop unrolled variants or generated code'
    elif size >= 2 and avg_sim >= 0.8:
        return 'Very similar functions - likely duplicate implementations or wrapper functions'
    elif size >= 2 and avg_sim >= 0.6:
        return 'Moderately similar functions - may share common logic or have similar structure'
    elif size >= 2 and avg_sim >= 0.4:
        return 'Somewhat similar functions - distant relatives or same algorithm different constants'
    else:
        return 'Weak similarity - may be coincidence or very abstract pattern'


def _generate_summary(patterns, cluster_result):
    total_funcs = cluster_result['total_functions']
    non_singleton = cluster_result['non_singleton_count']
    singletons = cluster_result['singleton_count']
    
    duplicate_like = sum(1 for p in patterns if 'duplicate' in p['possible_cause'].lower() or 'Highly' in p['possible_cause'])
    
    parts = []
    if duplicate_like > 0:
        parts.append(f"Found {duplicate_like} cluster(s) with highly similar/duplicate functions")
    
    if non_singleton > 0:
        clustered_funcs = total_funcs - singletons
        parts.append(f"{clustered_funcs}/{total_funcs} functions are in non-singleton clusters")
    
    if not parts:
        parts.append("All functions are distinct (no significant similarity found)")
    
    return '; '.join(parts)
