#!/usr/bin/env python3
import sys
import base64

from wasm_parser import WasmParser, Disassembler, ControlFlowAnalyzer, ModuleStats
from wasm_parser import test_samples

def test_sample(sample):
    print(f"\n{'='*60}")
    print(f"Testing: {sample['name']}")
    print(f"{'='*60}")
    print(f"Description: {sample['description']}")
    print(f"Binary size: {len(sample['binary'])} bytes")
    print(f"Binary hex: {sample['binary'].hex()}")

    try:
        parser = WasmParser(sample['binary'])
        print("\n[PASS] Parsing successful")

        print("\n--- Sections ---")
        for s in parser.get_sections_overview():
            print(f"  {s['name']:12s} offset=0x{s['offset']:04X} size={s['size']:3d} payload_size={s['payload_size']:3d}")

        print("\n--- Type Signatures ---")
        for t in parser.get_type_signatures():
            print(f"  [{t['index']}] {t['signature']}")

        print("\n--- Exports ---")
        for e in parser.get_exports():
            print(f"  {e['name']} -> {e['kind']} #{e['index_target']}")

        print("\n--- Functions ---")
        funcs = parser.get_functions()
        for f in funcs:
            if f.get('is_import'):
                print(f"  [{f['index']}] import {f['module']}.{f['name']} (type {f['type_index']})")
            else:
                print(f"  [{f['index']}] local (type {f['type_index']}) {f['code'].get('instruction_count', 0)} instrs")

        print("\n--- Disassembly ---")
        disassembler = Disassembler(parser)
        for f in funcs:
            if not f.get('is_import'):
                dis = disassembler.disassemble_function(f['index'])
                print(f"\nFunction ${f['index']}:")
                print(dis['wat'])

        print("\n--- Control Flow Graph ---")
        analyzer = ControlFlowAnalyzer(parser)
        for f in funcs:
            if not f.get('is_import'):
                cfg = analyzer.build_cfg(f['index'])
                if 'error' in cfg:
                    print(f"  CFG error: {cfg['error']}")
                else:
                    print(f"  Function ${f['index']}: {cfg['block_count']} blocks, {cfg['edge_count']} edges")
                    for block in cfg['basic_blocks']:
                        print(f"    {block['id']}: {block['instruction_count']} instrs (type={block.get('type', 'code')})")
                    for edge in cfg['edges']:
                        print(f"    {edge['from']} -> {edge['to']} ({edge.get('type', '?')})")

        print("\n--- Statistics ---")
        stats = ModuleStats(parser)
        s = stats.get()
        print(f"  Binary size: {s['binary_size']} bytes")
        print(f"  Functions: {s['function_count']} ({s['local_function_count']} local)")
        print(f"  Total instructions: {s['total_instruction_count']}")
        print(f"  Memory: {s['total_memory_pages']} pages ({s['total_memory_bytes']} bytes)")
        print(f"  Features: {s['features']}")
        print(f"  Top opcodes:")
        for op in s['opcode_top_15'][:5]:
            print(f"    {op['opcode']}: {op['count']} ({op['percentage']}%)")

        return True

    except Exception as e:
        print(f"\n[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    samples = test_samples.get_all_samples()
    print(f"Found {len(samples)} test samples")

    passed = 0
    failed = 0

    for sample in samples:
        if test_sample(sample):
            passed += 1
        else:
            failed += 1

    print(f"\n{'='*60}")
    print(f"Results: {passed} passed, {failed} failed")
    print(f"{'='*60}")

    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
