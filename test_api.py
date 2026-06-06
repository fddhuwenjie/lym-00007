import json
import base64
import urllib.request
import urllib.error

BASE_URL = "http://localhost:8007"

def test_endpoint(path, method="GET", data=None, binary=False):
    url = BASE_URL + path
    print(f"\n{'='*60}")
    print(f"Testing: {method} {url}")
    print(f"{'='*60}")
    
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
            try:
                parsed = json.loads(resp_data)
                print(json.dumps(parsed, indent=2, ensure_ascii=False)[:3000])
                if len(json.dumps(parsed)) > 3000:
                    print(f"\n... (truncated, total {len(json.dumps(parsed))} chars)")
                return parsed
            except:
                print(resp_data[:3000])
                return resp_data
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code}: {e.reason}")
        print(e.read().decode('utf-8'))
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None

def main():
    print("Testing WebAssembly Parser API")
    print("=" * 60)
    
    # 1. Test health endpoint
    test_endpoint("/api/health")
    
    # 2. Test samples list
    samples_resp = test_endpoint("/api/samples")
    
    if samples_resp and 'samples' in samples_resp:
        # Get the first sample's binary data
        sample_name = samples_resp['samples'][0]['name']
        sample_resp = test_endpoint(f"/api/samples/{sample_name}")
        
        if sample_resp and 'binary_base64' in sample_resp:
            binary_data = base64.b64decode(sample_resp['binary_base64'])
            print(f"\nUsing sample: {sample_name} ({len(binary_data)} bytes)")
            
            # 3. Test structure endpoint with binary data
            test_endpoint("/api/structure", method="POST", data=binary_data, binary=True)
            
            # 4. Test types endpoint
            test_endpoint("/api/types", method="POST", data=binary_data, binary=True)
            
            # 5. Test disassemble endpoint
            test_endpoint("/api/disassemble?func=0", method="POST", data=binary_data, binary=True)
            
            # 6. Test disassemble all
            disasm_all = test_endpoint("/api/disassemble/all", method="POST", data=binary_data, binary=True)
            if disasm_all and 'module_wat' in disasm_all:
                print("\n--- Module WAT (first 1500 chars) ---")
                print(disasm_all['module_wat'][:1500])
            
            # 7. Test CFG endpoint
            cfg = test_endpoint("/api/cfg?func=0", method="POST", data=binary_data, binary=True)
            if cfg and 'dot_format' in cfg:
                print("\n--- Graphviz DOT Format (first 800 chars) ---")
                print(cfg['dot_format'][:800])
            
            # 8. Test stats endpoint
            stats = test_endpoint("/api/stats", method="POST", data=binary_data, binary=True)
    
    # Test with a more complex sample (fibonacci)
    print("\n" + "="*60)
    print("Testing with fibonacci sample (more complex)")
    print("="*60)
    
    fib_resp = test_endpoint("/api/samples/fibonacci")
    if fib_resp and 'binary_base64' in fib_resp:
        binary_data = base64.b64decode(fib_resp['binary_base64'])
        
        # Test structure
        struct = test_endpoint("/api/structure", method="POST", data=binary_data, binary=True)
        
        # Test CFG for fibonacci (has recursion and if/else)
        cfg = test_endpoint("/api/cfg?func=0", method="POST", data=binary_data, binary=True)
        
        # Test disassemble
        disasm = test_endpoint("/api/disassemble?func=0", method="POST", data=binary_data, binary=True)
        
        # Test stats
        stats = test_endpoint("/api/stats", method="POST", data=binary_data, binary=True)
    
    # Test with memory_rw sample
    print("\n" + "="*60)
    print("Testing with memory_rw sample")
    print("="*60)
    
    mem_resp = test_endpoint("/api/samples/memory_rw")
    if mem_resp and 'binary_base64' in mem_resp:
        binary_data = base64.b64decode(mem_resp['binary_base64'])
        test_endpoint("/api/types", method="POST", data=binary_data, binary=True)
        test_endpoint("/api/stats", method="POST", data=binary_data, binary=True)
    
    # Test with multi_function sample
    print("\n" + "="*60)
    print("Testing with multi_function sample")
    print("="*60)
    
    multi_resp = test_endpoint("/api/samples/multi_function")
    if multi_resp and 'binary_base64' in multi_resp:
        binary_data = base64.b64decode(multi_resp['binary_base64'])
        test_endpoint("/api/disassemble?func=0", method="POST", data=binary_data, binary=True)
        test_endpoint("/api/disassemble?func=1", method="POST", data=binary_data, binary=True)
    
    # Test with loop sample
    print("\n" + "="*60)
    print("Testing with loop sample (CFG with loop/block)")
    print("="*60)
    
    loop_resp = test_endpoint("/api/samples/loop")
    if loop_resp and 'binary_base64' in loop_resp:
        binary_data = base64.b64decode(loop_resp['binary_base64'])
        test_endpoint("/api/cfg?func=0", method="POST", data=binary_data, binary=True)
        test_endpoint("/api/disassemble?func=0", method="POST", data=binary_data, binary=True)
    
    print("\n" + "="*60)
    print("All tests completed!")
    print("="*60)

if __name__ == "__main__":
    main()
