import json
import base64
import urllib.request

BASE_URL = "http://localhost:8007"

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
            return json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        print(f"Error: {e}")
        return None

print("=" * 60)
print("Quick Verification of WAT Format")
print("=" * 60)

# Test control_flow
sample = test_endpoint("/api/samples/control_flow")
binary = base64.b64decode(sample['binary_base64'])
disasm = test_endpoint("/api/disassemble?func=0", method="POST", data=binary, binary=True)

print("\ncontrol_flow sample - WAT:")
print(disasm['wat'])

# Check formatting
wat = disasm['wat']
lines = wat.split('\n')

print("\nFormat check:")
for i, line in enumerate(lines):
    leading_spaces = len(line) - len(line.lstrip())
    print(f"  Line {i}: indent={leading_spaces}, content='{line}'")

# Test with_imports
print("\n" + "=" * 60)
print("with_imports sample - Function indices:")
sample2 = test_endpoint("/api/samples/with_imports")
binary2 = base64.b64decode(sample2['binary_base64'])
types = test_endpoint("/api/types", method="POST", data=binary2, binary=True)

for fn in types['functions']:
    print(f"  Function {fn['index']}: is_import={fn.get('is_import')}, type_index={fn.get('type_index')}")

print("\nwith_imports sample - Local function disassembly:")
disasm2 = test_endpoint("/api/disassemble?func=2", method="POST", data=binary2, binary=True)
print(disasm2['wat'])

# Test loop sample
print("\n" + "=" * 60)
print("loop sample - WAT:")
sample3 = test_endpoint("/api/samples/loop")
binary3 = base64.b64decode(sample3['binary_base64'])
disasm3 = test_endpoint("/api/disassemble?func=0", method="POST", data=binary3, binary=True)
print(disasm3['wat'])

print("\n" + "=" * 60)
print("Verification complete!")
print("=" * 60)
