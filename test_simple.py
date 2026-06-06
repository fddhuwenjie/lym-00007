import json
import base64
import urllib.request

BASE = 'http://localhost:8007'

# Test control_flow
req = urllib.request.Request(BASE + '/api/samples/control_flow')
with urllib.request.urlopen(req) as r:
    sample = json.loads(r.read())

binary = base64.b64decode(sample['binary_base64'])
req = urllib.request.Request(BASE + '/api/disassemble?func=0', data=binary, method='POST')
req.add_header('Content-Type', 'application/octet-stream')
with urllib.request.urlopen(req) as r:
    disasm = json.loads(r.read())

print('control_flow WAT:')
print(disasm['wat'])
print()
print('--- Format check ---')
wat = disasm['wat']
open_p = wat.count('(')
close_p = wat.count(')')
print(f'Open parens: {open_p}, Close parens: {close_p}')
print(f'Has "end": {"end" in wat}')
print(f'Balanced: {open_p == close_p}')
print()

# Test with_imports function indices
req = urllib.request.Request(BASE + '/api/samples/with_imports')
with urllib.request.urlopen(req) as r:
    sample2 = json.loads(r.read())

binary2 = base64.b64decode(sample2['binary_base64'])
req = urllib.request.Request(BASE + '/api/types', data=binary2, method='POST')
req.add_header('Content-Type', 'application/octet-stream')
with urllib.request.urlopen(req) as r:
    types = json.loads(r.read())

print('with_imports - Functions:')
for fn in types['functions']:
    print(f'  Function {fn["index"]}: is_import={fn.get("is_import")}, type_index={fn.get("type_index")}')
print()

# Test with_imports disassemble
req = urllib.request.Request(BASE + '/api/disassemble?func=2', data=binary2, method='POST')
req.add_header('Content-Type', 'application/octet-stream')
with urllib.request.urlopen(req) as r:
    disasm2 = json.loads(r.read())

print('with_imports - Local function WAT:')
print(disasm2['wat'])
print()

# Test loop sample
req = urllib.request.Request(BASE + '/api/samples/loop')
with urllib.request.urlopen(req) as r:
    sample3 = json.loads(r.read())

binary3 = base64.b64decode(sample3['binary_base64'])
req = urllib.request.Request(BASE + '/api/disassemble?func=0', data=binary3, method='POST')
req.add_header('Content-Type', 'application/octet-stream')
with urllib.request.urlopen(req) as r:
    disasm3 = json.loads(r.read())

print('loop sample WAT:')
print(disasm3['wat'])
print()
open_p3 = disasm3['wat'].count('(')
close_p3 = disasm3['wat'].count(')')
print(f'Open parens: {open_p3}, Close parens: {close_p3}, Balanced: {open_p3 == close_p3}')
print(f'Has "end": {"end" in disasm3["wat"]}')

print()
print('=' * 60)
print('ALL TESTS COMPLETED')
print('=' * 60)
