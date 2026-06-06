import json
import base64
import urllib.request
import sys

BASE_URL = "http://localhost:8007"

def log(msg):
    print(msg, flush=True)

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
        import traceback
        traceback.print_exc()
        return None

def main():
    log("=" * 60)
    log("Verifying fix for i32.neg operation")
    log("=" * 60)
    
    # Get control_flow sample
    sample = test_endpoint("/api/samples/control_flow")
    if not sample:
        log("FAIL: Cannot get sample")
        return
    
    binary = base64.b64decode(sample['binary_base64'])
    log(f"Binary size: {len(binary)} bytes")
    log(f"Binary hex (code section): {sample['binary_hex'][60:]}")
    
    # Check the operation code in the binary
    # The else branch should have i32.neg (0x8B)
    code_start = sample['binary_hex'].find('2000')  # local.get 0 in else branch
    if code_start != -1:
        op_hex = sample['binary_hex'][code_start+4:code_start+6]
        log(f"Operation code after local.get 0 in else: 0x{op_hex}")
        log(f"Expected: 0x8B (i32.neg)")
        log(f"Got: 0x{op_hex}")
    
    # Test disassemble
    log("\n--- Testing Disassemble ---")
    disasm = test_endpoint("/api/disassemble?func=0", method="POST", data=binary, binary=True)
    if disasm and 'wat' in disasm:
        log("Disassembly result:")
        log(disasm['wat'])
        
        if 'i32.neg' in disasm['wat']:
            log("\n✅ PASS: i32.neg found in disassembly!")
        else:
            log("\n❌ FAIL: i32.neg NOT found in disassembly!")
            if 'i32.ctz' in disasm['wat']:
                log("  Found i32.ctz instead (wrong opcode)")
    
    # Test CFG
    log("\n--- Testing CFG ---")
    cfg = test_endpoint("/api/cfg?func=0", method="POST", data=binary, binary=True)
    if cfg:
        log(f"CFG: {cfg.get('block_count', 0)} blocks, {cfg.get('edge_count', 0)} edges")
        log("DOT format (first 500 chars):")
        log(cfg.get('dot_format', '')[:500])
        log("\n✅ PASS: CFG generated successfully!")
    
    # Test stats
    log("\n--- Testing Stats ---")
    stats = test_endpoint("/api/stats", method="POST", data=binary, binary=True)
    if stats:
        log(f"Stats: {stats.get('function_count', 0)} functions, {stats.get('total_instruction_count', 0)} instructions")
        log("Top opcodes:")
        for op in stats.get('opcode_top_15', [])[:5]:
            log(f"  {op['opcode']}: {op['count']} ({op['percentage']}%)")
        
        if any(op['opcode'] == 'i32.neg' for op in stats.get('opcode_top_15', [])):
            log("\n✅ PASS: i32.neg found in opcode stats!")
        else:
            log("\n❌ FAIL: i32.neg NOT found in opcode stats!")
    
    # Test with all samples quickly
    log("\n" + "=" * 60)
    log("Quick test of all samples")
    log("=" * 60)
    
    samples_list = test_endpoint("/api/samples")
    if samples_list:
        for s in samples_list.get('samples', []):
            name = s['name']
            sample_data = test_endpoint(f"/api/samples/{name}")
            if sample_data:
                binary_data = base64.b64decode(sample_data['binary_base64'])
                
                # Test structure
                struct = test_endpoint("/api/structure", method="POST", data=binary_data, binary=True)
                if struct:
                    log(f"✅ {name}: structure OK ({struct.get('section_count', 0)} sections)")
                else:
                    log(f"❌ {name}: structure FAILED")
                
                # Test types
                types = test_endpoint("/api/types", method="POST", data=binary_data, binary=True)
                if types:
                    log(f"✅ {name}: types OK ({len(types.get('type_signatures', []))} types)")
                else:
                    log(f"❌ {name}: types FAILED")
                
                # Test disassemble
                funcs = types.get('functions', []) if types else []
                for fn in funcs:
                    if not fn.get('is_import'):
                        disasm = test_endpoint(f"/api/disassemble?func={fn['index']}", method="POST", data=binary_data, binary=True)
                        if disasm:
                            log(f"✅ {name}: disassemble func {fn['index']} OK ({disasm.get('instruction_count', 0)} instrs)")
                        else:
                            log(f"❌ {name}: disassemble func {fn['index']} FAILED")
                        break
                
                # Test stats
                stats = test_endpoint("/api/stats", method="POST", data=binary_data, binary=True)
                if stats:
                    log(f"✅ {name}: stats OK ({stats.get('total_instruction_count', 0)} instrs)")
                else:
                    log(f"❌ {name}: stats FAILED")
    
    log("\n" + "=" * 60)
    log("All verification completed!")
    log("=" * 60)

if __name__ == "__main__":
    main()
