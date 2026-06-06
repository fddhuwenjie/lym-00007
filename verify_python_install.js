const { execSync, spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

function findPython() {
    const candidates = [
        'python',
        'python3',
        'py',
        'C:\\Python39\\python.exe',
        'C:\\Python310\\python.exe',
        'C:\\Python311\\python.exe',
        'C:\\Python312\\python.exe',
        path.join(os.homedir(), 'AppData', 'Local', 'Programs', 'Python', 'Python39', 'python.exe'),
        path.join(os.homedir(), 'AppData', 'Local', 'Programs', 'Python', 'Python310', 'python.exe'),
        path.join(os.homedir(), 'AppData', 'Local', 'Programs', 'Python', 'Python311', 'python.exe'),
        path.join(os.homedir(), 'AppData', 'Local', 'Programs', 'Python', 'Python312', 'python.exe'),
    ];

    for (const candidate of candidates) {
        try {
            const result = execSync(`"${candidate}" --version`, { timeout: 3000, stdio: 'pipe' });
            const output = result.toString().trim();
            if (output && !output.includes('WindowsApps') && !output.includes('Microsoft')) {
                console.log(`Found Python: ${candidate}`);
                console.log(`Version: ${output}`);
                return candidate;
            }
        } catch (e) {
            // skip
        }
    }

    // Check PATH directories
    const pathDirs = process.env.PATH.split(';');
    for (const dir of pathDirs) {
        if (dir.includes('WindowsApps')) continue;
        const pyExe = path.join(dir, 'python.exe');
        if (fs.existsSync(pyExe)) {
            try {
                const result = execSync(`"${pyExe}" --version`, { timeout: 3000, stdio: 'pipe' });
                const output = result.toString().trim();
                if (output && !output.includes('WindowsApps') && !output.includes('Microsoft')) {
                    console.log(`Found Python in PATH: ${pyExe}`);
                    console.log(`Version: ${output}`);
                    return pyExe;
                }
            } catch (e) {
                // skip
            }
        }
    }

    return null;
}

function checkSyntax(pyExe) {
    console.log('\nChecking Python syntax...');
    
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
        'server.py',
    ];

    let allOk = true;
    for (const file of files) {
        const filePath = path.join(__dirname, file);
        try {
            execSync(`"${pyExe}" -m py_compile "${filePath}"`, { stdio: 'pipe' });
            console.log(`  ${file.padEnd(40)} OK`);
        } catch (e) {
            console.log(`  ${file.padEnd(40)} FAIL`);
            console.log(e.stderr ? e.stderr.toString() : e.message);
            allOk = false;
        }
    }

    return allOk;
}

function main() {
    console.log('='.repeat(60));
    console.log('Python Installation Checker');
    console.log('='.repeat(60));

    let pyExe = findPython();
    
    if (!pyExe) {
        console.log('\nPython not found. Waiting for installation...');
        console.log('Checking every 5 seconds... (Ctrl+C to stop)');
        
        let attempts = 0;
        const interval = setInterval(() => {
            attempts++;
            process.stdout.write(`\rAttempt ${attempts}...`);
            pyExe = findPython();
            if (pyExe) {
                clearInterval(interval);
                console.log('\nPython found!');
                proceed(pyExe);
            }
        }, 5000);
    } else {
        proceed(pyExe);
    }
}

function proceed(pyExe) {
    const syntaxOk = checkSyntax(pyExe);
    
    if (!syntaxOk) {
        console.error('\nSyntax errors found!');
        process.exit(1);
    }

    console.log('\n' + '='.repeat(60));
    console.log('Installing Flask...');
    try {
        execSync(`"${pyExe}" -m pip install flask --quiet`, { stdio: 'inherit' });
        console.log('Flask installed successfully.');
    } catch (e) {
        console.log('Flask may already be installed.');
    }

    console.log('\nRunning validation tests...');
    try {
        execSync(`"${pyExe}" "${path.join(__dirname, 'test_run.py')}"`, { stdio: 'inherit' });
    } catch (e) {
        console.error('Tests failed!');
        process.exit(1);
    }

    console.log('\n' + '='.repeat(60));
    console.log('Starting server on http://localhost:8007');
    console.log('='.repeat(60));
    
    const server = spawn(`"${pyExe}"`, [path.join(__dirname, 'server.py')], {
        stdio: 'inherit',
        shell: true
    });
    
    server.on('error', (err) => {
        console.error('Failed to start server:', err);
        process.exit(1);
    });
}

main();
