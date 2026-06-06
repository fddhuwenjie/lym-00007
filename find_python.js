const { execSync, spawnSync } = require('child_process');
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
        path.join(os.homedir(), 'anaconda3', 'python.exe'),
        path.join(os.homedir(), 'anaconda3', 'envs', 'TraeAI-2', 'python.exe'),
        path.join(os.homedir(), 'miniconda3', 'python.exe'),
        path.join(os.homedir(), 'miniconda3', 'envs', 'TraeAI-2', 'python.exe'),
        'C:\\ProgramData\\Anaconda3\\python.exe',
        'C:\\ProgramData\\Anaconda3\\envs\\TraeAI-2\\python.exe',
        'C:\\ProgramData\\Miniconda3\\python.exe',
        'C:\\ProgramData\\Miniconda3\\envs\\TraeAI-2\\python.exe',
    ];

    // Check PATH
    const pathDirs = process.env.PATH.split(';');
    for (const dir of pathDirs) {
        if (dir.includes('WindowsApps')) continue;
        const pyExe = path.join(dir, 'python.exe');
        const py3Exe = path.join(dir, 'python3.exe');
        if (fs.existsSync(pyExe)) candidates.push(pyExe);
        if (fs.existsSync(py3Exe)) candidates.push(py3Exe);
    }

    for (const candidate of candidates) {
        try {
            const result = spawnSync(candidate, ['--version'], { timeout: 2000 });
            if (result.status === 0) {
                const version = result.stdout.toString().trim() || result.stderr.toString().trim();
                if (!version.includes('WindowsApps') && !version.includes('Microsoft')) {
                    console.log(`Found Python: ${candidate}`);
                    console.log(`Version: ${version}`);
                    return candidate;
                }
            }
        } catch (e) {
            // skip
        }
    }

    console.log('Python not found in common locations');
    return null;
}

function runPython(pyExe, script) {
    console.log(`\nRunning: ${pyExe} ${script}`);
    try {
        const result = spawnSync(pyExe, [script], {
            stdio: 'inherit',
            cwd: __dirname
        });
        return result.status;
    } catch (e) {
        console.error(`Error: ${e.message}`);
        return 1;
    }
}

function main() {
    console.log('='.repeat(60));
    console.log('Python Finder');
    console.log('='.repeat(60));

    const pyExe = findPython();
    if (!pyExe) {
        console.error('\nERROR: Python not found!');
        process.exit(1);
    }

    // Install Flask
    console.log('\nInstalling Flask...');
    spawnSync(pyExe, ['-m', 'pip', 'install', 'flask', '--quiet'], { stdio: 'inherit' });

    // Run test first
    console.log('\nRunning validation test...');
    const testResult = runPython(pyExe, path.join(__dirname, 'test_run.py'));
    if (testResult !== 0) {
        console.error('Test failed!');
        process.exit(1);
    }

    console.log('\n' + '='.repeat(60));
    console.log('Starting server on http://localhost:8007');
    console.log('='.repeat(60));

    // Start server
    runPython(pyExe, path.join(__dirname, 'server.py'));
}

main();
