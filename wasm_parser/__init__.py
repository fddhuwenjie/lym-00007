from .parser import WasmParser
from .disassembler import Disassembler
from .control_flow import ControlFlowAnalyzer
from .call_graph import CallGraphAnalyzer
from .stats import ModuleStats
from .function_fingerprint import ModuleFingerprintGenerator, FunctionFingerprint
from .similarity_matcher import (
    CrossModuleMatcher, combined_similarity, cosine_similarity, jaccard_similarity,
    lcs_with_alignment, levenshtein_distance, edit_distance_similarity,
    skeleton_sequence_similarity
)
from .function_clustering import FunctionClusterer, analyze_cluster_patterns
from . import test_samples

__all__ = [
    'WasmParser',
    'Disassembler',
    'ControlFlowAnalyzer',
    'CallGraphAnalyzer',
    'ModuleStats',
    'ModuleFingerprintGenerator',
    'FunctionFingerprint',
    'CrossModuleMatcher',
    'combined_similarity',
    'cosine_similarity',
    'jaccard_similarity',
    'lcs_with_alignment',
    'levenshtein_distance',
    'edit_distance_similarity',
    'skeleton_sequence_similarity',
    'FunctionClusterer',
    'analyze_cluster_patterns',
    'test_samples'
]

__version__ = '1.1.0'
