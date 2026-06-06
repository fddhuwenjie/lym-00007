import sys
print(f"Python executable: {sys.executable}")
print(f"Python version: {sys.version}")

# Test importing our modules
try:
    from wasm_parser import WasmParser, test_samples
    print("Import successful!")
    
    # Test parsing a simple sample
    sample = test_samples.create_simple_arithmetic()
    print(f"Testing sample: {sample['name']}")
    
    parser = WasmParser(sample['binary'])
    sections = parser.get_sections_overview()
    print(f"Sections: {len(sections)}")
    for s in sections:
        print(f"  - {s['name']} at offset 0x{s['offset']:X}, size {s['size']}")
    
    print("\nAll tests passed!")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

sys.exit(0)
