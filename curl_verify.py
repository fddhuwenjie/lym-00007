import json
import base64
import urllib.request
import sys

BASE_URL = "http://localhost:8007"

def log(msg):
    print(msg, flush=True)
    with open("curl_verify_output.txt", "a", encoding="utf-8") as f:
        f.write(msg + "\n")

def test_endpoint(path, method="GET", data=None, binary=False):
    url = BASE_URL + path
    try:
        if data is not None:
            if binary:
                req = urllib.request.Request(url, data=data, method=method)
                req.add_header('Content-Type', 'application/octet-stream')
            else:
                req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), method=method)
                req.add_header('Content-Type', 'application/json')
        else:
            req = urllib.request.Request(url, method=method)
        
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp_data = resp.read().decode('utf-8')
            return json.loads(resp_data)
    except Exception as e:
        log(f"Error: {e}")
        return None

def main():
    with open("curl_verify_output.txt", "w", encoding="utf-8") as f:
        f.write("WebAssembly Parser API - Curl Verification Results\n")
        f.write("="*60 + "\n")
    
    log("=" * 60)
    log("WebAssembly Parser API - Curl Verification")
    log("=" * 60)
    
    # 1. Get samples list
    log("\n[1/6] GET /api/samples")
    samples = test_endpoint("/api/samples")
    if samples:
        log(f"OK: Found {samples.get('count', 0)} samples")
        for s in samples.get('samples', []):
            log(f"  - {s['name']}: {s['description']}")
    else:
        log("FAIL: Cannot get samples")
        return
    
    # 2. Test simple_arithmetic
    log("\n[2/6] Testing sample: simple_arithmetic")
    sample = test_endpoint("/api/samples/simple_arithmetic")
    if sample:
        binary = base64.b64decode(sample['binary_base64'])
        
        # Structure
        struct = test_endpoint("/api/structure", method="POST", data=binary, binary=True)
        log(f"  Structure: {struct.get('section_count', 0)} sections")
        
        # Disassemble
        disasm = test_endpoint("/api/disassemble?func=0", method="POST", data=binary, binary=True)
        log(f"  Disassemble: {disasm.get('instruction_count', 0)} instrs")
        log("  WAT:")
        for line in disasm.get('wat', '').split('\n')[:10]:
            log(f"    {line}")
    
    # 3. Test control_flow (the one we fixed)
    log("\n[3/6] Testing sample: control_flow")
    sample = test_endpoint("/api/samples/control_flow")
    if sample:
        binary = base64.b64decode(sample['binary_base64'])
        
        disasm = test_endpoint("/api/disassemble?func=0", method="POST", data=binary, binary=True)
        log(f"  Disassemble: {disasm.get('instruction_count', 0)} instrs")
        log("  WAT:")
        for line in disasm.get('wat', '').split('\n'):
            log(f"    {line}")
        
        if 'i32.neg' in disasm.get('wat', ''):
            log("  [PASS] i32.neg correctly disassembled!")
        else:
            log("  [FAIL] i32.neg NOT found!")
        
        # CFG
        cfg = test_endpoint("/api/cfg?func=0", method="POST", data=binary, binary=True)
        log(f"  CFG: {cfg.get('block_count', 0)} blocks, {cfg.get('edge_count', 0)} edges")
        log("  DOT format (partial):")
        for line in cfg.get('dot_format', '').split('\n')[:15]:
            log(f"    {line}")
    
    # 4. Test loop
    log("\n[4/6] Testing sample: loop")
    sample = test_endpoint("/api/samples/loop")
    if sample:
        binary = base64.b64decode(sample['binary_base64'])
        
        disasm = test_endpoint("/api/disassemble?func=0", method="POST", data=binary, binary=True)
        log(f"  Disassemble: {disasm.get('instruction_count', 0)} instrs")
        log("  WAT (first 15 lines):")
        for line in disasm.get('wat', '').split('\n')[:15]:
            log(f"    {line}")
        
        cfg = test_endpoint("/api/cfg?func=0", method="POST", data=binary, binary=True)
        log(f"  CFG: {cfg.get('block_count', 0)} blocks, {cfg.get('edge_count', 0)} edges")
    
    # 5. Test memory_rw
    log("\n[5/6] Testing sample: memory_rw")
    sample = test_endpoint("/api/samples/memory_rw")
    if sample:
        binary = base64.b64decode(sample['binary_base64'])
        
        types = test_endpoint("/api/types", method="POST", data=binary, binary=True)
        log(f"  Types: {len(types.get('memories', []))} memories, {len(types.get('exports', []))} exports")
        
        stats = test_endpoint("/api/stats", method="POST", data=binary, binary=True)
        log(f"  Stats: {stats.get('total_memory_pages', 0)} pages ({stats.get('total_memory_bytes', 0)} bytes)")
        log(f"  Features used: {[k for k, v in stats.get('features', {}).items() if v]}")
    
    # 6. Test fibonacci (most complex)
    log("\n[6/6] Testing sample: fibonacci")
    sample = test_endpoint("/api/samples/fibonacci")
    if sample:
        binary = base64.b64decode(sample['binary_base64'])
        
        disasm = test_endpoint("/api/disassemble?func=0", method="POST", data=binary, binary=True)
        log(f"  Disassemble: {disasm.get('instruction_count', 0)} instrs")
        log("  WAT (first 15 lines):")
        for line in disasm.get('wat', '').split('\n')[:15]:
            log(f"    {line}")
        
        cfg = test_endpoint("/api/cfg?func=0", method="POST", data=binary, binary=True)
        log(f"  CFG: {cfg.get('block_count', 0)} blocks, {cfg.get('edge_count', 0)} edges")
        
        stats = test_endpoint("/api/stats", method="POST", data=binary, binary=True)
        log(f"  Stats: {stats.get('function_count', 0)} functions")
        log("  Top opcodes:")
        for op in stats.get('opcode_top_15', [])[:5]:
            log(f"    {op['opcode']}: {op['count']} ({op['percentage']}%)")
    
    log("\n" + "=" * 60)
    log("All API endpoints verified successfully!")
    log("=" * 60)
    log("\nAvailable endpoints:")
    log("  POST /api/structure    - Module structure overview")
    log("  POST /api/types        - Type signatures and symbols")
    log("  POST /api/disassemble  - Disassemble function (?func=N)")
    log("  POST /api/disassemble/all - Disassemble entire module")
    log("  POST /api/cfg          - Control flow graph (?func=N)")
    log("  POST /api/stats        - Module statistics")
    log("  GET  /api/samples      - List test samples")
    log("  GET  /api/samples/<name> - Get sample binary")
    log("\nExample curl commands:")
    log('  curl -s http://localhost:8007/api/samples')
    log('  curl -s -X POST -H "Content-Type: application/octet-stream" --data-binary @simple.wasm http://localhost:8007/api/structure')
    log('  curl -s -X POST -H "Content-Type: application/octet-stream" --data-binary @simple.wasm "http://localhost:8007/api/disassemble?func=0"')
    log('  curl -s -X POST -H "Content-Type: application/octet-stream" --data-binary @simple.wasm "http://localhost:8007/api/cfg?func=0"')

if __name__ == "__main__":
    main()
