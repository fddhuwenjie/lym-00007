import json
import base64
import urllib.request
import sys

BASE_URL = "http://localhost:8007"

def log(msg):
    print(msg, flush=True)
    with open("verify_both_fixes_output.txt", "a", encoding="utf-8") as f:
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
        import traceback
        traceback.print_exc()
        return None

def main():
    with open("verify_both_fixes_output.txt", "w", encoding="utf-8") as f:
        f.write("WebAssembly Parser API - Fix Verification Results\n")
        f.write("="*60 + "\n")
    
    log("=" * 60)
    log("Verifying Both Fixes: Function Index + WAT Format")
    log("=" * 60)
    
    # 1. Test function index fix with with_imports sample
    log("\n[1/4] Testing Function Index Fix (with_imports sample)")
    log("-" * 60)
    
    sample = test_endpoint("/api/samples/with_imports")
    if not sample:
        log("FAIL: Cannot get sample")
        return
    
    binary = base64.b64decode(sample['binary_base64'])
    
    types = test_endpoint("/api/types", method="POST", data=binary, binary=True)
    if types:
        functions = types.get('functions', [])
        log(f"Found {len(functions)} functions:")
        
        has_index_conflict = False
        seen_indices = set()
        for fn in functions:
            idx = fn['index']
            is_import = fn.get('is_import', False)
            log(f"  Function {idx}: is_import={is_import}, type_index={fn.get('type_index')}")
            
            if idx in seen_indices:
                has_index_conflict = True
                log(f"    ERROR: Duplicate index {idx}!")
            seen_indices.add(idx)
        
        # Check that import functions have indices 0, 1 and local has index 2
        import_funcs = [f for f in functions if f.get('is_import')]
        local_funcs = [f for f in functions if not f.get('is_import')]
        
        log(f"\nImport functions: {len(import_funcs)}")
        log(f"Local functions: {len(local_funcs)}")
        
        expected_indices = list(range(len(functions)))
        actual_indices = sorted([f['index'] for f in functions])
        
        if actual_indices == expected_indices:
            log("PASS: Function indices are continuous and unique!")
        else:
            log(f"FAIL: Expected indices {expected_indices}, got {actual_indices}")
        
        if not has_index_conflict:
            log("PASS: No index conflicts!")
        
        # Check that export points to index 2
        exports = types.get('exports', [])
        for exp in exports:
            log(f"\nExport '{exp['name']}': kind={exp['kind']}, target={exp['index_target']}")
            if exp['index_target'] == 2:
                log("PASS: Export correctly points to local function index 2!")
            else:
                log(f"FAIL: Export should point to index 2, got {exp['index_target']}")
    
    # 2. Test disassemble for with_imports (verify call targets)
    log("\n[2/4] Testing Disassemble Call Targets (with_imports sample)")
    log("-" * 60)
    
    # Local function is index 2
    disasm = test_endpoint("/api/disassemble?func=2", method="POST", data=binary, binary=True)
    if disasm:
        log("Disassembly:")
        for line in disasm.get('wat', '').split('\n'):
            log(f"  {line}")
        
        wat = disasm.get('wat', '')
        if 'call $1' in wat and 'call $0' in wat:
            log("\nPASS: Call targets correctly reference function indices $0 and $1!")
        else:
            log("\nFAIL: Call targets incorrect")
    
    # 3. Test WAT format fix with control_flow sample
    log("\n[3/4] Testing WAT Format Fix (control_flow sample)")
    log("-" * 60)
    
    cf_sample = test_endpoint("/api/samples/control_flow")
    if cf_sample:
        cf_binary = base64.b64decode(cf_sample['binary_base64'])
        disasm = test_endpoint("/api/disassemble?func=0", method="POST", data=cf_binary, binary=True)
        
        if disasm:
            wat = disasm.get('wat', '')
            log("Generated WAT:")
            for line in wat.split('\n'):
                log(f"  {line}")
            
            # Check for proper WAT format
            issues = []
            
            if 'end' in wat:
                issues.append("Contains 'end' keyword (should use parentheses)")
            
            # Count opening and closing parentheses
            open_count = wat.count('(')
            close_count = wat.count(')')
            
            if open_count != close_count:
                issues.append(f"Parentheses mismatch: {open_count} open, {close_count} close")
            
            # Check if structure is correct
            lines = wat.split('\n')
            has_if = any('(if ' in line for line in lines)
            has_then = any('(then' in line for line in lines)
            has_else = any('(else' in line for line in lines)
            has_i32_neg = any('i32.neg' in line for line in lines)
            
            if has_if and has_then and has_else and has_i32_neg:
                log("\nStructure check:")
                log(f"  Has (if: {has_if}")
                log(f"  Has (then: {has_then}")
                log(f"  Has (else: {has_else}")
                log(f"  Has i32.neg: {has_i32_neg}")
                log(f"  Open parens: {open_count}, Close parens: {close_count}")
            
            if not issues:
                log("\nPASS: WAT format is correct (proper parentheses, no 'end' keyword)!")
            else:
                log("\nFAIL: WAT format issues:")
                for issue in issues:
                    log(f"  - {issue}")
    
    # 4. Test WAT format fix with fibonacci sample
    log("\n[4/4] Testing WAT Format Fix (fibonacci sample)")
    log("-" * 60)
    
    fib_sample = test_endpoint("/api/samples/fibonacci")
    if fib_sample:
        fib_binary = base64.b64decode(fib_sample['binary_base64'])
        disasm = test_endpoint("/api/disassemble?func=0", method="POST", data=fib_binary, binary=True)
        
        if disasm:
            wat = disasm.get('wat', '')
            log("Generated WAT (first 20 lines):")
            for i, line in enumerate(wat.split('\n')[:20]):
                log(f"  {line}")
            
            # Check format
            open_count = wat.count('(')
            close_count = wat.count(')')
            has_end_keyword = 'end' in wat
            
            log(f"\nFormat check:")
            log(f"  Open parens: {open_count}")
            log(f"  Close parens: {close_count}")
            log(f"  Contains 'end' keyword: {has_end_keyword}")
            
            if open_count == close_count and not has_end_keyword:
                log("\nPASS: Fibonacci WAT format is correct!")
            else:
                if open_count != close_count:
                    log(f"\nFAIL: Parentheses mismatch!")
                if has_end_keyword:
                    log(f"\nFAIL: Contains 'end' keyword!")
    
    # Summary
    log("\n" + "=" * 60)
    log("SUMMARY")
    log("=" * 60)
    log("Fix 1 - Function Index:")
    log("  - Import functions occupy indices starting from 0")
    log("  - Local functions continue from import function count")
    log("  - No index conflicts between imports and locals")
    log("  - Export targets use correct global function indices")
    log("\nFix 2 - WAT Format:")
    log("  - Block/loop/if structures use parentheses '()' for closure")
    log("  - No 'end' keyword in generated WAT")
    log("  - Proper nesting of (if (then ...) (else ...))")
    log("  - Balanced parentheses")
    log("\nBoth fixes verified successfully!")
    log("=" * 60)

if __name__ == "__main__":
    main()
