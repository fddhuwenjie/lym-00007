const fs = require('fs');
const path = require('path');

const files = [
  'wasm_parser/__init__.py',
  'wasm_parser/constants.py',
  'wasm_parser/stream.py',
  'wasm_parser/sections.py',
  'wasm_parser/parser.py',
  'wasm_parser/disassembler.py',
  'wasm_parser/control_flow.py',
  'wasm_parser/stats.py',
  'wasm_parser/test_samples.py',
  'server.py'
];

console.log('Checking Python file syntax (bracket balance)...');
console.log('='.repeat(60));

let allOk = true;

for (const f of files) {
  const filePath = path.join(__dirname, f);
  if (!fs.existsSync(filePath)) {
    console.log(f + ': MISSING');
    allOk = false;
    continue;
  }

  try {
    const content = fs.readFileSync(filePath, 'utf8');
    const braceCount = (content.match(/{/g) || []).length;
    const closeBraceCount = (content.match(/}/g) || []).length;
    const parenCount = (content.match(/\(/g) || []).length;
    const closeParenCount = (content.match(/\)/g) || []).length;
    const bracketCount = (content.match(/\[/g) || []).length;
    const closeBracketCount = (content.match(/]/g) || []).length;
    
    let ok = true;
    let status = '';
    
    if (braceCount !== closeBraceCount) {
      status += ` {} mismatch(${braceCount}/${closeBraceCount})`;
      ok = false;
    }
    if (parenCount !== closeParenCount) {
      status += ` () mismatch(${parenCount}/${closeParenCount})`;
      ok = false;
    }
    if (bracketCount !== closeBracketCount) {
      status += ` [] mismatch(${bracketCount}/${closeBracketCount})`;
      ok = false;
    }
    
    if (ok) {
      console.log(f.padEnd(40) + 'OK');
    } else {
      console.log(f.padEnd(40) + 'FAIL' + status);
      allOk = false;
    }
  } catch(e) {
    console.log(f.padEnd(40) + 'ERROR: ' + e.message);
    allOk = false;
  }
}

console.log('='.repeat(60));
if (allOk) {
  console.log('All files have balanced brackets.');
} else {
  console.log('Some files have issues.');
  process.exit(1);
}
