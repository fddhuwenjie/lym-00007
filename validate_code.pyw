# This script validates our parser code
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wasm_parser import WasmParser, Disassembler, ControlFlowAnalyzer, ModuleStats
from wasm_parser import test_samples

def main():
    print("=" * 60)
    print("WASM Parser Validation")
    print("=" * 60)
    
    samples = test_samples.get_all_samples()
    print(f"\nFound {len(samples)} test samples")
    
    all_passed = True
    
    for sample in samples:
        print(f"\n--- Testing: {sample['name']} ---")
        print(f"  Binary size: {len(sample['binary'])} bytes")
        print(f"  Binary hex: {sample['hex']}")
        
        try:
            parser = WasmParser(sample['binary'])
            print("  [✓] Parsing successful")
            
            sections = parser.get_sections_overview()
            print(f"  [✓] Found {len(sections)} sections")
            
            types = parser.get_type_signatures()
            print(f"  [✓] Found {len(types)} type signatures")
            
            exports = parser.get_exports()
            print(f"  [✓] Found {len(exports)} exports")
            
            functions = parser.get_functions()
            print(f"  [✓] Found {len(functions)} functions")
            
            disassembler = Disassembler(parser)
            for f in functions:
                if not f.get('is_import'):
                    dis = disassembler.disassemble_function(f['index'])
                    print(f"  [✓] Disassembled function ${f['index']} ({dis.get('instruction_count', 0)} instrs)")
            
            analyzer = ControlFlowAnalyzer(parser)
            for f in functions:
                if not f.get('is_import'):
                    cfg = analyzer.build_cfg(f['index'])
                    if 'error' not in cfg:
                        print(f"  [✓] CFG for function ${f['index']}: {cfg['block_count']} blocks, {cfg['edge_count']} edges")
            
            stats = ModuleStats(parser)
            s = stats.get()
            print(f"  [✓] Stats: {s['total_instruction_count']} total instructions, {s['function_count']} functions")
            
        except Exception as e:
            print(f"  [✗] FAILED: {e}")
            import traceback
            traceback.print_exc()
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("ALL TESTS PASSED!")
        print("=" * 60)
        return 0
    else:
        print("SOME TESTS FAILED!")
        print("=" * 60)
        return 1

if __name__ == '__main__':
    exit_code = main()
    input("\nPress Enter to exit...")
    sys.exit(exit_code)
