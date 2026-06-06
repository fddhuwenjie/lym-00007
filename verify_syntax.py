import ast
import os

files = [
    'wasm_parser/__init__.py',
    'wasm_parser/constants.py',
    'wasm_parser/stream.py',
    'wasm_parser/sections.py',
    'wasm_parser/parser.py',
    'wasm_parser/disassembler.py',
    'wasm_parser/control_flow.py',
    'wasm_parser/stats.py',
    'wasm_parser/test_samples.py',
    'server.py',
]

print("Checking Python syntax...")
all_ok = True
for f in files:
    if os.path.exists(f):
        try:
            with open(f, 'r', encoding='utf-8') as fh:
                source = fh.read()
            ast.parse(source, filename=f)
            print(f"  OK: {f}")
        except SyntaxError as e:
            print(f"  ERROR: {f}: {e}")
            all_ok = False
    else:
        print(f"  MISSING: {f}")
        all_ok = False

if all_ok:
    print("\nAll files have valid syntax.")
else:
    print("\nSome files have syntax errors!")
