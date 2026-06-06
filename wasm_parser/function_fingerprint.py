import hashlib
from collections import Counter, defaultdict


CONSTANT_CATEGORIES = {
    'zero': 'CONST_ZERO',
    'one': 'CONST_ONE',
    'small_positive': 'CONST_SMALL_POS',
    'small_negative': 'CONST_SMALL_NEG',
    'medium_positive': 'CONST_MED_POS',
    'medium_negative': 'CONST_MED_NEG',
    'large': 'CONST_LARGE',
    'float_special': 'CONST_FLOAT_SPECIAL',
    'float_normal': 'CONST_FLOAT_NORMAL',
}

OPCODE_NORMALIZATION_MAP = {
    'local.get': 'LOCAL_GET',
    'local.set': 'LOCAL_SET',
    'local.tee': 'LOCAL_TEE',
    'global.get': 'GLOBAL_GET',
    'global.set': 'GLOBAL_SET',
    'br': 'BR',
    'br_if': 'BR_IF',
    'br_table': 'BR_TABLE',
    'call': 'CALL',
    'call_indirect': 'CALL_INDIRECT',
    'i32.const': 'CONST_I32',
    'i64.const': 'CONST_I64',
    'f32.const': 'CONST_F32',
    'f64.const': 'CONST_F64',
}

STRUCTURE_OPCODES = {
    'block', 'loop', 'if', 'else', 'end',
    'br', 'br_if', 'br_table', 'return'
}


def _categorize_constant(value, value_type):
    if value_type in ('f32', 'f64'):
        import math
        if math.isnan(value) or math.isinf(value):
            return CONSTANT_CATEGORIES['float_special']
        if value == 0.0:
            return CONSTANT_CATEGORIES['zero']
        if abs(value) < 1e-6 or abs(value) > 1e6:
            return CONSTANT_CATEGORIES['float_normal']
        return CONSTANT_CATEGORIES['float_normal']
    
    abs_val = abs(value)
    if value == 0:
        return CONSTANT_CATEGORIES['zero']
    if value == 1:
        return CONSTANT_CATEGORIES['one']
    if value == -1:
        return CONSTANT_CATEGORIES['small_negative']
    if 0 < value <= 16:
        return CONSTANT_CATEGORIES['small_positive']
    if -16 <= value < 0:
        return CONSTANT_CATEGORIES['small_negative']
    if 16 < value <= 256:
        return CONSTANT_CATEGORIES['medium_positive']
    if -256 <= value < -16:
        return CONSTANT_CATEGORIES['medium_negative']
    return CONSTANT_CATEGORIES['large']


def _normalize_instruction(instr):
    opcode = instr['opcode']
    optype = instr.get('operand_type', 'none')
    operands = instr.get('operands', {})

    if opcode in OPCODE_NORMALIZATION_MAP:
        normalized = OPCODE_NORMALIZATION_MAP[opcode]
        if opcode in ('i32.const', 'i64.const', 'f32.const', 'f64.const'):
            value = operands.get('value', 0)
            val_type = opcode.split('.')[0]
            const_cat = _categorize_constant(value, val_type)
            return f"{normalized}:{const_cat}"
        return normalized
    
    parts = opcode.split('.')
    if len(parts) == 2:
        base_type, op = parts
        if base_type in ('i32', 'i64', 'f32', 'f64'):
            if op in ('add', 'sub', 'mul', 'div_s', 'div_u', 'rem_s', 'rem_u'):
                return f"{base_type.upper()}_{op.upper().replace('_', '')}"
            elif op in ('eq', 'ne', 'lt_s', 'lt_u', 'gt_s', 'gt_u', 'le_s', 'le_u'):
                suffix = op.replace('_s', '').replace('_u', '')
                signed = '_S' if '_s' in op else ('_U' if '_u' in op else '')
                return f"{base_type.upper()}_CMP_{suffix.upper()}{signed}"
            elif op in ('and', 'or', 'xor', 'shl', 'shr_s', 'shr_u'):
                return f"{base_type.upper()}_BIT_{op.upper().replace('_', '')}"
            elif op in ('eqz'):
                return f"{base_type.upper()}_CMP_EQZ"
            elif op in ('load', 'store', 'load8_s', 'load8_u', 'load16_s', 'load16_u',
                        'store8', 'store16', 'load32_s', 'load32_u', 'store32',
                        'load64', 'store64'):
                width = ''.join(c for c in op if c.isdigit())
                if 'load' in op:
                    suffix = '_S' if '_s' in op else ('_U' if '_u' in op else '')
                    return f"{base_type.upper()}_LOAD_{width if width else 'FULL'}{suffix}"
                else:
                    return f"{base_type.upper()}_STORE_{width if width else 'FULL'}"
            elif op in ('const'):
                return f"CONST_{base_type.upper()}"
    
    return opcode.upper()


def _extract_opcode_sequence(instructions):
    return [_normalize_instruction(instr) for instr in instructions]


def _extract_raw_opcodes(instructions):
    return [instr['opcode'] for instr in instructions]


def _build_ngram_histogram(opcodes, n=3):
    if len(opcodes) < n:
        return {}
    ngrams = Counter()
    for i in range(len(opcodes) - n + 1):
        gram = tuple(opcodes[i:i+n])
        ngrams[gram] += 1
    return dict(ngrams)


def _extract_structure_skeleton(instructions):
    skeleton = []
    label_stack = []
    for instr in instructions:
        opcode = instr['opcode']
        if opcode in STRUCTURE_OPCODES:
            if opcode == 'block':
                skeleton.append('BLOCK_START')
                label_stack.append('block')
            elif opcode == 'loop':
                skeleton.append('LOOP_START')
                label_stack.append('loop')
            elif opcode == 'if':
                skeleton.append('IF_START')
                label_stack.append('if')
            elif opcode == 'else':
                skeleton.append('ELSE')
            elif opcode == 'end':
                if label_stack:
                    closed = label_stack.pop()
                    if closed == 'block':
                        skeleton.append('BLOCK_END')
                    elif closed == 'loop':
                        skeleton.append('LOOP_END')
                    elif closed == 'if':
                        skeleton.append('IF_END')
                else:
                    skeleton.append('END')
            elif opcode == 'br':
                skeleton.append('BR')
            elif opcode == 'br_if':
                skeleton.append('BR_IF')
            elif opcode == 'br_table':
                skeleton.append('BR_TABLE')
            elif opcode == 'return':
                skeleton.append('RETURN')
    return skeleton


def _extract_constant_categories(instructions):
    categories = []
    for instr in instructions:
        opcode = instr['opcode']
        if opcode in ('i32.const', 'i64.const', 'f32.const', 'f64.const'):
            value = instr.get('operands', {}).get('value', 0)
            val_type = opcode.split('.')[0]
            cat = _categorize_constant(value, val_type)
            categories.append(cat)
    return categories


def _normalize_vector(v):
    magnitude = sum(v * v for v in v.values()) ** 0.5
    if magnitude == 0:
        return {}
    return {k: v / magnitude for k, v in v.items()}


def _hash_string(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


class FunctionFingerprint:
    def __init__(self, parser, func_idx):
        self.parser = parser
        self.func_idx = func_idx
        self.fn = parser.get_function_by_index(func_idx)
        self.instructions = []
        self.normalized_opcodes = []
        self.raw_opcodes = []
        self.fingerprint_hash = None
        self.ngram_histograms = {}
        self.structure_skeleton = []
        self.constant_categories = []
        self.normalized_structure_signature = {}
        self._compute()
    
    def _compute(self):
        if not self.fn or self.fn.get('is_import', False):
            self.fingerprint_hash = _hash_string(f"import_{self.func_idx}")
            return
        
        self.instructions = self.fn.get('code', {}).get('instructions', [])
        self.raw_opcodes = _extract_raw_opcodes(self.instructions)
        self.normalized_opcodes = _extract_opcode_sequence(self.instructions)
        self.structure_skeleton = _extract_structure_skeleton(self.instructions)
        self.constant_categories = _extract_constant_categories(self.instructions)
        
        for n in [2, 3, 4]:
            self.ngram_histograms[n] = _build_ngram_histogram(self.normalized_opcodes, n)
        
        all_opcodes_counter = Counter(self.normalized_opcodes)
        self.normalized_structure_signature = _normalize_vector(dict(all_opcodes_counter))
        
        sig_parts = [
            ','.join(self.normalized_opcodes),
            ','.join(self.structure_skeleton),
            ','.join(sorted(self.constant_categories)),
        ]
        combined = '|'.join(sig_parts)
        self.fingerprint_hash = _hash_string(combined)
    
    def to_dict(self):
        if self.fn and self.fn.get('is_import', False):
            return {
                'function_index': self.func_idx,
                'is_import': True,
                'fingerprint_hash': self.fingerprint_hash,
                'name': self.fn.get('name', f'import_{self.func_idx}'),
                'module': self.fn.get('module', 'unknown'),
            }
        
        ngram_stats = {}
        for n, hist in self.ngram_histograms.items():
            normalized = _normalize_vector(hist)
            ngram_stats[f'{n}_gram'] = {
                'count': len(hist),
                'histogram': {', '.join(k): v for k, v in hist.items()},
                'normalized': {', '.join(k): round(v, 6) for k, v in normalized.items()},
                'top_k': sorted(
                    [(', '.join(k), v) for k, v in hist.items()],
                    key=lambda x: x[1],
                    reverse=True
                )[:10]
            }
        
        return {
            'function_index': self.func_idx,
            'is_import': False,
            'fingerprint_hash': self.fingerprint_hash,
            'instruction_count': len(self.instructions),
            'normalized_opcode_sequence': self.normalized_opcodes,
            'raw_opcode_sequence': self.raw_opcodes,
            'structure_skeleton': self.structure_skeleton,
            'constant_categories': self.constant_categories,
            'ngram_histograms': ngram_stats,
            'normalized_structure_signature': {
                k: round(v, 6) for k, v in self.normalized_structure_signature.items()
            },
            'structure_signature_hash': _hash_string(
                ','.join(self.structure_skeleton)
            ),
            'constant_signature_hash': _hash_string(
                ','.join(sorted(self.constant_categories))
            ),
        }


class ModuleFingerprintGenerator:
    def __init__(self, parser):
        self.parser = parser
        self.fingerprints = {}
        self._generate_all()
    
    def _generate_all(self):
        functions = self.parser.get_functions()
        for fn in functions:
            idx = fn['index']
            fp = FunctionFingerprint(self.parser, idx)
            self.fingerprints[idx] = fp
    
    def get_fingerprint(self, func_idx):
        return self.fingerprints.get(func_idx)
    
    def to_dict(self):
        return {
            'function_count': len(self.fingerprints),
            'functions': {
                str(idx): fp.to_dict() for idx, fp in self.fingerprints.items()
            }
        }
    
    def get_all_fingerprints_for_matching(self):
        result = {}
        for idx, fp in self.fingerprints.items():
            if fp.fn and not fp.fn.get('is_import', False):
                result[idx] = {
                    'normalized_opcodes': fp.normalized_opcodes,
                    'raw_opcodes': fp.raw_opcodes,
                    'structure_skeleton': fp.structure_skeleton,
                    'ngram_histograms': fp.ngram_histograms,
                    'normalized_structure_signature': fp.normalized_structure_signature,
                    'constant_categories': fp.constant_categories,
                    'fingerprint_hash': fp.fingerprint_hash,
                    'instruction_count': len(fp.instructions),
                }
        return result
