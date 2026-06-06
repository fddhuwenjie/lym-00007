import json
import urllib.request

BASE = 'http://localhost:8007'

print('Step 1: Health Check')
r = urllib.request.urlopen(f'{BASE}/api/health')
health = json.loads(r.read())
print(f'  Version: {health["version"]}')
print(f'  Status: {health["status"]}')
print()

print('Step 2: Fingerprints for arithmetic_variants')
r = urllib.request.urlopen(f'{BASE}/api/samples/arithmetic_variants/fingerprints')
data = json.loads(r.read())
print(f'  Functions: {data["function_count"]}')
for idx, fp in data['functions'].items():
    if not fp.get('is_import'):
        print(f'  func_{idx}: hash={fp["fingerprint_hash"][:16]}, instrs={fp["instruction_count"]}')
        print(f'    opcodes: {fp["normalized_opcode_sequence"]}')
print()

print('Step 3: Cluster arithmetic_variants')
r = urllib.request.urlopen(f'{BASE}/api/samples/arithmetic_variants/cluster?threshold=0.7')
data = json.loads(r.read())
print(f'  Total: {data["total_functions"]}, Clusters: {data["cluster_count"]}')
print(f'  Non-singleton: {data["non_singleton_count"]}')
for c in data['clusters']:
    if c['size'] > 1:
        print(f'  Cluster {c["cluster_id"]}: size={c["size"]}, avg={c["average_internal_similarity"]:.4f}')
        print(f'    Members: {c["members"]}')
print()
