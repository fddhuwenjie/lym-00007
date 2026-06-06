from .parser import WasmParser
from .disassembler import Disassembler
from .control_flow import ControlFlowAnalyzer
from .stats import ModuleStats
from . import test_samples

__all__ = [
    'WasmParser',
    'Disassembler',
    'ControlFlowAnalyzer',
    'ModuleStats',
    'test_samples'
]

__version__ = '1.0.0'
