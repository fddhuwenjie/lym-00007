import json
import base64
import urllib.request
import urllib.error
import sys

BASE_URL = "http://localhost:8007"

def log(msg):
    print(msg, flush=True)
    with open("test_output.txt", "a", encoding="utf-8") as f:
        f.write(msg + "\n")

def test_endpoint(path, method="GET", data=None, binary=False, name=""):
    url = BASE_URL + path
    log(f"\n{'='*60}")
    log(f"Test: {name or path}")
    log(f"{'='*60}")
    log(f"{method} {url}")
    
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
        
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp_data = resp.read().decode('utf-8')
            try:
                parsed = json.loads(resp_data)
                output = json.dumps(parsed, indent=2, ensure_ascii=False)
                log(output[:2000])
                if len(output) > 2000:
                    log(f"... (truncated, total {len(output)} chars)")
                return parsed
            except:
                log(resp_data[:2000])
                return resp_data
    except urllib.error.HTTPError as e:
        log(f"HTTP Error {e.code}: {e.reason}")
        log(e.read().decode('utf-8'))
        return None
    except Exception as e:
        log(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    # Clear output file
    with open("test_output.txt", "w", encoding="utf-8") as f:
        f.write("WebAssembly Parser API Test Results\n")
        f.write("="*60 + "\n")
    
    log("Testing WebAssembly Parser API")
    log(f"Python version: {sys.version}")
    
    # Test health
    health = test_endpoint("/api/health", name="Health Check")
    if health and health.get('status') == 'ok':
        log("[PASS] Health check OK")
    else:
        log("[FAIL] Health check failed")
        return
    
    # Get samples
    samples = test_endpoint("/api/samples", name="List Samples")
    if not samples:
        log("[FAIL] Cannot get samples")
        return
    
    log(f"[PASS] Found {samples.get('count', 0)} samples")
    
    # Test each sample
    for sample_info in samples.get('samples', []):
        sample_name = sample_info['name']
        log(f"\n\n{'#'*60}")
        log(f"Testing sample: {sample_name}")
        log(f"{'#'*60}")
        
        # Get sample data
        sample_data = test_endpoint(f"/api/samples/{sample_name}", name=f"Get Sample: {sample_name}")
        if not sample_data or 'binary_base64' not in sample_data:
            log(f"[FAIL] Cannot get sample data for {sample_name}")
            continue
        
        binary = base64.b64decode(sample_data['binary_base64'])
        log(f"[PASS] Got sample binary: {len(binary)} bytes")
        
        # Test structure
        struct = test_endpoint("/api/structure", method="POST", data=binary, binary=True, name=f"Structure: {sample_name}")
        if struct:
            log(f"[PASS] Structure: {struct.get('section_count', 0)} sections")
        
        # Test types
        types = test_endpoint("/api/types", method="POST", data=binary, binary=True, name=f"Types: {sample_name}")
        if types:
            log(f"[PASS] Types: {len(types.get('type_signatures', []))} types, {len(types.get('exports', []))} exports")
        
        # Test disassemble (first function)
        funcs = types.get('functions', []) if types else []
        for func in funcs:
            if not func.get('is_import'):
                func_idx = func['index']
                disasm = test_endpoint(f"/api/disassemble?func={func_idx}", method="POST", data=binary, binary=True, name=f"Disassemble func {func_idx}: {sample_name}")
                if disasm and 'wat' in disasm:
                    log(f"[PASS] Disassembled func {func_idx}: {disasm.get('instruction_count', 0)} instrs")
                
                # Test CFG
                cfg = test_endpoint(f"/api/cfg?func={func_idx}", method="POST", data=binary, binary=True, name=f"CFG func {func_idx}: {sample_name}")
                if cfg:
                    log(f"[PASS] CFG: {cfg.get('block_count', 0)} blocks, {cfg.get('edge_count', 0)} edges")
                
                break  # Only test first function
        
        # Test stats
        stats = test_endpoint("/api/stats", method="POST", data=binary, binary=True, name=f"Stats: {sample_name}")
        if stats:
            log(f"[PASS] Stats: {stats.get('function_count', 0)} functions, {stats.get('total_instruction_count', 0)} instrs")
        
        # Test disassemble all
        disasm_all = test_endpoint("/api/disassemble/all", method="POST", data=binary, binary=True, name=f"Disassemble All: {sample_name}")
        if disasm_all and 'module_wat' in disasm_all:
            log(f"[PASS] Module WAT: {len(disasm_all['module_wat'])} chars")
    
    log("\n" + "="*60)
    log("ALL TESTS COMPLETED")
    log("="*60)

if __name__ == "__main__":
    main()
