import struct


class WasmStream:
    def __init__(self, data: bytes):
        self.data = data
        self.offset = 0
        self.length = len(data)

    def eof(self) -> bool:
        return self.offset >= self.length

    def pos(self) -> int:
        return self.offset

    def peek_byte(self) -> int:
        if self.eof():
            raise ValueError("Unexpected end of stream")
        return self.data[self.offset]

    def read_byte(self) -> int:
        if self.eof():
            raise ValueError("Unexpected end of stream")
        b = self.data[self.offset]
        self.offset += 1
        return b

    def read_bytes(self, n: int) -> bytes:
        if self.offset + n > self.length:
            raise ValueError("Unexpected end of stream")
        result = self.data[self.offset:self.offset + n]
        self.offset += n
        return result

    def read_u32_leb128(self) -> int:
        result = 0
        shift = 0
        while True:
            b = self.read_byte()
            result |= (b & 0x7F) << shift
            if (b & 0x80) == 0:
                break
            shift += 7
            if shift > 35:
                raise ValueError("Invalid LEB128 encoding")
        return result

    def read_i32_leb128(self) -> int:
        result = 0
        shift = 0
        while True:
            b = self.read_byte()
            result |= (b & 0x7F) << shift
            shift += 7
            if (b & 0x80) == 0:
                if shift < 32 and (b & 0x40):
                    result |= (~0) << shift
                break
            if shift > 35:
                raise ValueError("Invalid LEB128 encoding")
        return result

    def read_i64_leb128(self) -> int:
        result = 0
        shift = 0
        while True:
            b = self.read_byte()
            result |= (b & 0x7F) << shift
            shift += 7
            if (b & 0x80) == 0:
                if shift < 64 and (b & 0x40):
                    result |= (~0) << shift
                break
            if shift > 70:
                raise ValueError("Invalid LEB128 encoding")
        return result

    def read_f32(self) -> float:
        return struct.unpack('<f', self.read_bytes(4))[0]

    def read_f64(self) -> float:
        return struct.unpack('<d', self.read_bytes(8))[0]

    def read_name(self) -> str:
        length = self.read_u32_leb128()
        return self.read_bytes(length).decode('utf-8')

    def read_v128(self) -> list:
        return list(self.read_bytes(16))

    def read_shuffle(self) -> list:
        return list(self.read_bytes(16))

    def read_blocktype(self) -> dict:
        b = self.peek_byte()
        if b == 0x40:
            self.read_byte()
            return {'type': 'empty'}
        elif b in (0x7F, 0x7E, 0x7D, 0x7C, 0x7B, 0x70, 0x6F):
            self.read_byte()
            from .constants import TYPE_CODES
            return {'type': TYPE_CODES[b]}
        else:
            idx = self.read_i32_leb128()
            return {'type': 'typeidx', 'index': idx}

    def read_memarg(self) -> dict:
        align = self.read_u32_leb128()
        offset = self.read_u32_leb128()
        return {'align': align, 'offset': offset}

    def read_typeidx_list(self) -> list:
        count = self.read_u32_leb128()
        return [self.read_u32_leb128() for _ in range(count)]

    def read_labelidx_list(self) -> list:
        count = self.read_u32_leb128()
        labels = [self.read_u32_leb128() for _ in range(count)]
        default_label = self.read_u32_leb128()
        return {'labels': labels, 'default': default_label}

    def read_reftype(self) -> int:
        return self.read_byte()

    def read_lane(self) -> int:
        return self.read_byte()
