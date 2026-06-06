const fs = require('fs');
const path = require('path');
const os = require('os');

function search(dir, depth = 0) {
    if (depth > 6) return;
    try {
        const items = fs.readdirSync(dir);
        for (const item of items) {
            const full = path.join(dir, item);
            try {
                const stat = fs.statSync(full);
                if (stat.isDirectory()) {
                    if (item === 'TraeAI-2' || item === 'envs') {
                        console.log('Found env dir:', full);
                    }
                    search(full, depth + 1);
                } else if (item === 'python.exe' && !full.includes('WindowsApps')) {
                    console.log('Found Python:', full);
                }
            } catch (e) {
                // skip
            }
        }
    } catch (e) {
        // skip
    }
}

console.log('Searching for Python and TraeAI-2...');
search(os.homedir());
console.log('Done searching home dir.');
search('E:\\');
console.log('Done searching E:');
