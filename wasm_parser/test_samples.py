def _leb128_u(value: int) -> bytes:
    result = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            result.append(byte | 0x80)
        else:
            result.append(byte)
            break
    return bytes(result)


def _leb128_s(value: int) -> bytes:
    result = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if (value == 0 and not (byte & 0x40)) or (value == -1 and (byte & 0x40)):
            result.append(byte)
            break
        result.append(byte | 0x80)
    return bytes(result)


def _encode_string(s: str) -> bytes:
    encoded = s.encode('utf-8')
    return _leb128_u(len(encoded)) + encoded


def _encode_section(section_id: int, content: bytes) -> bytes:
    return bytes([section_id]) + _leb128_u(len(content)) + content


def _encode_header() -> bytes:
    return b'\x00asm' + b'\x01\x00\x00\x00'


def create_simple_arithmetic() -> dict:
    """
    (module
      (type $0 (func (param i32 i32) (result i32))
      (func $0 (type $0)
        local.get 0
        local.get 1
        i32.add
        i32.const 2
        i32.mul
        i32.const 10
        i32.sub
      )
      (export "add_mul_sub" (func $0))
    )
    """
    type_section = bytes([
        0x01,
        0x60, 0x02, 0x7F, 0x7F, 0x01, 0x7F
    ])

    func_section = bytes([0x01, 0x00])

    export_section = (
        bytes([0x01]) +
        _encode_string("add_mul_sub") +
        bytes([0x00, 0x00])
    )

    func_body = bytes([
        0x00,
        0x20, 0x00,
        0x20, 0x01,
        0x6A,
        0x41, 0x02,
        0x6C,
        0x41, 0x0A,
        0x6B,
        0x0B
    ])
    code_section = bytes([0x01]) + _leb128_u(len(func_body)) + func_body

    wasm = _encode_header()
    wasm += _encode_section(1, type_section)
    wasm += _encode_section(3, func_section)
    wasm += _encode_section(7, export_section)
    wasm += _encode_section(10, code_section)

    return {
        'name': 'simple_arithmetic',
        'description': 'Simple arithmetic: (a + b) * 2 - 10',
        'wat_source': '''(module
  (func $add_mul_sub (param i32 i32) (result i32)
    local.get 0
    local.get 1
    i32.add
    i32.const 2
    i32.mul
    i32.const 10
    i32.sub)
  (export "add_mul_sub" (func 0)))''',
        'binary': wasm,
        'hex': wasm.hex()
    }


def create_control_flow() -> dict:
    """
    (module
      (type $0 (func (param i32) (result i32)))
      (func $0 (type $0)
        local.get 0
        i32.const 0
        i32.gt_s
        if (result i32)
          local.get 0
          i32.const 1
          i32.add
        else
          local.get 0
          i32.neg
        end
      )
      (export "abs" (func $0))
    )
    """
    type_section = bytes([
        0x01,
        0x60, 0x01, 0x7F, 0x01, 0x7F
    ])

    func_section = bytes([0x01, 0x00])

    export_section = (
        bytes([0x01]) +
        _encode_string("abs") +
        bytes([0x00, 0x00])
    )

    func_body = bytes([
        0x00,
        0x20, 0x00,
        0x41, 0x00,
        0x4A,
        0x04, 0x7F,
        0x20, 0x00,
        0x41, 0x01,
        0x6A,
        0x05,
        0x20, 0x00,
        0x8B,
        0x0B,
        0x0B
    ])
    code_section = bytes([0x01]) + _leb128_u(len(func_body)) + func_body

    wasm = _encode_header()
    wasm += _encode_section(1, type_section)
    wasm += _encode_section(3, func_section)
    wasm += _encode_section(7, export_section)
    wasm += _encode_section(10, code_section)

    return {
        'name': 'control_flow',
        'description': 'Control flow: absolute value with if/else',
        'wat_source': '''(module
  (func $abs (param i32) (result i32)
    local.get 0
    i32.const 0
    i32.gt_s
    if (result i32)
      local.get 0
      i32.const 1
      i32.add
    else
      local.get 0
      i32.neg
    end)
  (export "abs" (func 0)))''',
        'binary': wasm,
        'hex': wasm.hex()
    }


def create_memory_rw() -> dict:
    """
    (module
      (memory $0 1)
      (type $0 (func (param i32 i32)))
      (type $1 (func (param i32) (result i32))
      (func $0 (type $0)
        local.get 0
        local.get 1
        i32.store offset=0
      )
      (func $1 (type $1)
        local.get 0
        i32.load offset=0
      )
      (export "write" (func $0))
      (export "read" (func $1))
      (data (i32.const 0) "\00\00\00\00")
    )
    """
    type_section = bytes([
        0x02,
        0x60, 0x02, 0x7F, 0x7F, 0x00,
        0x60, 0x01, 0x7F, 0x01, 0x7F
    ])

    func_section = bytes([0x02, 0x00, 0x01])

    memory_section = bytes([
        0x01, 0x00, 0x01
    ])

    export_section = (
        bytes([0x02]) +
        _encode_string("write") + bytes([0x00, 0x00]) +
        _encode_string("read") + bytes([0x00, 0x01])
    )

    func0_body = bytes([
        0x00,
        0x20, 0x00,
        0x20, 0x01,
        0x36, 0x02, 0x00,
        0x0B
    ])
    func1_body = bytes([
        0x00,
        0x20, 0x00,
        0x28, 0x02, 0x00,
        0x0B
    ])
    code_section = (
        bytes([0x02]) +
        _leb128_u(len(func0_body)) + func0_body +
        _leb128_u(len(func1_body)) + func1_body
    )

    data_expr = bytes([0x41, 0x00, 0x0B])
    data_content = bytes([0x00, 0x00, 0x00, 0x00])
    data_section = (
        bytes([0x01, 0x00]) +
        data_expr +
        _leb128_u(len(data_content)) +
        data_content
    )

    wasm = _encode_header()
    wasm += _encode_section(1, type_section)
    wasm += _encode_section(3, func_section)
    wasm += _encode_section(5, memory_section)
    wasm += _encode_section(7, export_section)
    wasm += _encode_section(10, code_section)
    wasm += _encode_section(11, data_section)

    return {
        'name': 'memory_rw',
        'description': 'Memory read/write operations with initial data',
        'wat_source': '''(module
  (memory 1)
  (func $write (param i32 i32)
    local.get 0
    local.get 1
    i32.store)
  (func $read (param i32) (result i32)
    local.get 0
    i32.load)
  (export "write" (func 0))
  (export "read" (func 1))
  (data (i32.const 0 "\\00\\00\\00\\00"))''',
        'binary': wasm,
        'hex': wasm.hex()
    }


def create_loop() -> dict:
    """
    (module
      (type $0 (func (param i32) (result i32)))
      (func $0 (type $0)
        i32.const 0
        local.set 1
        block
          loop
            local.get 0
            i32.const 1
            i32.gt_s
            br_if 1
            local.get 1
            local.get 0
            i32.add
            local.set 1
            local.get 0
            i32.const 1
            i32.sub
            local.set 0
            br 0
          end
        end
        local.get 1
      )
      (local i32)
      (export "sum" (func $0))
    )
    """
    type_section = bytes([
        0x01,
        0x60, 0x01, 0x7F, 0x01, 0x7F
    ])

    func_section = bytes([0x01, 0x00])

    export_section = (
        bytes([0x01]) +
        _encode_string("sum") +
        bytes([0x00, 0x00])
    )

    locals_encoding = bytes([
        0x01, 0x01, 0x7F
    ])
    func_body = bytes([
        0x01, 0x01, 0x7F,
        0x41, 0x00,
        0x21, 0x01,
        0x02, 0x40,
        0x03, 0x40,
        0x20, 0x00,
        0x41, 0x01,
        0x4A,
        0x0D, 0x01,
        0x20, 0x01,
        0x20, 0x00,
        0x6A,
        0x21, 0x01,
        0x20, 0x00,
        0x41, 0x01,
        0x6B,
        0x21, 0x00,
        0x0C, 0x00,
        0x0B,
        0x0B,
        0x20, 0x01,
        0x0B
    ])
    code_section = bytes([0x01]) + _leb128_u(len(func_body)) + func_body

    wasm = _encode_header()
    wasm += _encode_section(1, type_section)
    wasm += _encode_section(3, func_section)
    wasm += _encode_section(7, export_section)
    wasm += _encode_section(10, code_section)

    return {
        'name': 'loop',
        'description': 'Loop: sum from 1 to N using loop/block',
        'wat_source': '''(module
  (func $sum (param i32 i32) (result i32)
    (local i32)
    i32.const 0
    local.set 1
    block
      loop
        local.get 0
        i32.const 1
        i32.gt_s
        br_if 1
        local.get 1
        local.get 0
        i32.add
        local.set 1
        local.get 0
        i32.const 1
        i32.sub
        local.set 0
        br 0
      end
    end
    local.get 1)
  (export "sum" (func 0)))''',
        'binary': wasm,
        'hex': wasm.hex()
    }


def create_multi_function() -> dict:
    """
    (module
      (type $0 (func (param i32) (result i32)))
      (type $1 (func (param i32) (result i32)))
      (func $0 (type $0)
        local.get 0
        call $1
        i32.const 1
        i32.add
      )
      (func $1 (type $1)
        local.get 0
        i32.const 2
        i32.mul
      )
      (export "double_plus_one" (func $0))
      (export "double" (func $1))
    )
    """
    type_section = bytes([
        0x02,
        0x60, 0x01, 0x7F, 0x01, 0x7F,
        0x60, 0x01, 0x7F, 0x01, 0x7F
    ])

    func_section = bytes([0x02, 0x00, 0x01])

    export_section = (
        bytes([0x02]) +
        _encode_string("double_plus_one") + bytes([0x00, 0x00]) +
        _encode_string("double") + bytes([0x00, 0x01])
    )

    func0_body = bytes([
        0x00,
        0x20, 0x00,
        0x10, 0x01,
        0x41, 0x01,
        0x6A,
        0x0B
    ])
    func1_body = bytes([
        0x00,
        0x20, 0x00,
        0x41, 0x02,
        0x6C,
        0x0B
    ])
    code_section = (
        bytes([0x02]) +
        _leb128_u(len(func0_body)) + func0_body +
        _leb128_u(len(func1_body)) + func1_body
    )

    wasm = _encode_header()
    wasm += _encode_section(1, type_section)
    wasm += _encode_section(3, func_section)
    wasm += _encode_section(7, export_section)
    wasm += _encode_section(10, code_section)

    return {
        'name': 'multi_function',
        'description': 'Multiple functions with calls: double(x) * 2 + 1',
        'wat_source': '''(module
  (func $double_plus_one (param i32) (result i32)
    local.get 0
    call $double
    i32.const 1
    i32.add)
  (func $double (param i32) (result i32)
    local.get 0
    i32.const 2
    i32.mul)
  (export "double_plus_one" (func 0))
  (export "double" (func 1))''',
        'binary': wasm,
        'hex': wasm.hex()
    }


def create_fibonacci() -> dict:
    """
    Bonus test: Fibonacci with br_table
    (module
      (type $0 (func (param i32) (result i32)))
      (func $0 (type $0)
        local.get 0
        i32.const 2
        i32.lt_u
        if
          local.get 0
        else
          local.get 0
          i32.const 1
          i32.sub
          call $0
          local.get 0
          i32.const 2
          i32.sub
          call $0
          i32.add
        end
      )
      (export "fib" (func $0))
    )
    """
    type_section = bytes([
        0x01,
        0x60, 0x01, 0x7F, 0x01, 0x7F
    ])

    func_section = bytes([0x01, 0x00])

    export_section = (
        bytes([0x01]) +
        _encode_string("fib") +
        bytes([0x00, 0x00])
    )

    func_body = bytes([
        0x00,
        0x20, 0x00,
        0x41, 0x02,
        0x49,
        0x04, 0x7F,
        0x20, 0x00,
        0x05,
        0x20, 0x00,
        0x41, 0x01,
        0x6B,
        0x10, 0x00,
        0x20, 0x00,
        0x41, 0x02,
        0x6B,
        0x10, 0x00,
        0x6A,
        0x0B,
        0x0B
    ])
    code_section = bytes([0x01]) + _leb128_u(len(func_body)) + func_body

    wasm = _encode_header()
    wasm += _encode_section(1, type_section)
    wasm += _encode_section(3, func_section)
    wasm += _encode_section(7, export_section)
    wasm += _encode_section(10, code_section)

    return {
        'name': 'fibonacci',
        'description': 'Recursive Fibonacci with if/else',
        'wat_source': '''(module
  (func $fib (param i32) (result i32)
    local.get 0
    i32.const 2
    i32.lt_u
    if (result i32)
      local.get 0
    else
      local.get 0
      i32.const 1
      i32.sub
      call 0
      local.get 0
      i32.const 2
      i32.sub
      call 0
      i32.add
    end)
  (export "fib" (func 0)))''',
        'binary': wasm,
        'hex': wasm.hex()
    }


def create_with_imports() -> dict:
    """
    (module
      (type $0 (func (param i32) (result i32)))
      (type $1 (func (param i32 i32) (result i32)))
      (import "env" "log" (func $0 (type $0)))
      (import "env" "add" (func $1 (type $1)))
      (func $2 (param i32 i32) (result i32)
        local.get 0
        local.get 1
        call $1
        call $0
      )
      (export "compute" (func $2))
    )
    """
    type_section = bytes([
        0x02,
        0x60, 0x01, 0x7F, 0x01, 0x7F,
        0x60, 0x02, 0x7F, 0x7F, 0x01, 0x7F
    ])

    import_section = bytes([
        0x02,
    ]) + _encode_string("env") + _encode_string("log") + bytes([0x00, 0x00]) + \
        _encode_string("env") + _encode_string("add") + bytes([0x00, 0x01])

    func_section = bytes([0x01, 0x01])

    export_section = (
        bytes([0x01]) +
        _encode_string("compute") +
        bytes([0x00, 0x02])
    )

    func_body = bytes([
        0x00,
        0x20, 0x00,
        0x20, 0x01,
        0x10, 0x01,
        0x10, 0x00,
        0x0B
    ])
    code_section = bytes([0x01]) + _leb128_u(len(func_body)) + func_body

    wasm = _encode_header()
    wasm += _encode_section(1, type_section)
    wasm += _encode_section(2, import_section)
    wasm += _encode_section(3, func_section)
    wasm += _encode_section(7, export_section)
    wasm += _encode_section(10, code_section)

    return {
        'name': 'with_imports',
        'description': 'Module with 2 imported functions and 1 local function',
        'wat_source': '''(module
  (type $0 (func (param i32) (result i32)))
  (type $1 (func (param i32 i32) (result i32)))
  (import "env" "log" (func $0 (type $0)))
  (import "env" "add" (func $1 (type $1)))
  (func $2 (param i32 i32) (result i32)
    local.get 0
    local.get 1
    call $1
    call $0
  )
  (export "compute" (func $2)))''',
        'binary': wasm,
        'hex': wasm.hex()
    }


def create_mutual_recursion() -> dict:
    """
    (module
      (import "env" "log" (func $log (param i32)))
      (type $t0 (func (param i32) (result i32)))
      (type $t1 (func (param i32)))
      (table $t 10 funcref)
      (func $is_even (param i32) (result i32)
        local.get 0
        i32.eqz
        if (result i32)
          i32.const 1
        else
          local.get 0
          i32.const 1
          i32.sub
          call $is_odd
        end
      )
      (func $is_odd (param i32) (result i32)
        local.get 0
        i32.eqz
        if (result i32)
          i32.const 0
        else
          local.get 0
          i32.const 1
          i32.sub
          call $is_even
        end
      )
      (func $factorial (param i32) (result i32)
        local.get 0
        i32.const 2
        i32.lt_u
        if (result i32)
          i32.const 1
        else
          local.get 0
          local.get 0
          i32.const 1
          i32.sub
          call $factorial
          i32.mul
        end
      )
      (func $call_via_table (param i32) (result i32)
        local.get 0
        call_indirect (type $t0)
      )
      (func $main (param i32) (result i32)
        local.get 0
        call $is_even
        local.tee 1
        call $log
        local.get 0
        call $factorial
        local.get 1
        call $call_via_table
        i32.add
      )
      (elem (i32.const 0) $is_even $is_odd $factorial)
      (export "is_even" (func $is_even))
      (export "is_odd" (func $is_odd))
      (export "factorial" (func $factorial))
      (export "main" (func $main))
    )
    """
    type_section = bytes([
        0x03,
        0x60, 0x01, 0x7F, 0x01, 0x7F,
        0x60, 0x01, 0x7F, 0x00,
        0x60, 0x00, 0x01, 0x7F
    ])

    import_section = bytes([
        0x01,
    ]) + _encode_string("env") + _encode_string("log") + bytes([0x00, 0x01])

    func_section = bytes([0x05, 0x00, 0x00, 0x00, 0x00, 0x00])

    table_section = bytes([
        0x01, 0x70, 0x00, 0x0A
    ])

    export_section = (
        bytes([0x04]) +
        _encode_string("is_even") + bytes([0x00, 0x01]) +
        _encode_string("is_odd") + bytes([0x00, 0x02]) +
        _encode_string("factorial") + bytes([0x00, 0x03]) +
        _encode_string("main") + bytes([0x00, 0x05])
    )

    elem_section = (
        bytes([0x01, 0x00, 0x41, 0x00, 0x0B, 0x03, 0x01, 0x02, 0x03])
    )

    func_is_even = bytes([
        0x00,
        0x20, 0x00,
        0x45,
        0x04, 0x7F,
        0x41, 0x01,
        0x05,
        0x20, 0x00,
        0x41, 0x01,
        0x6B,
        0x10, 0x02,
        0x0B,
        0x0B
    ])

    func_is_odd = bytes([
        0x00,
        0x20, 0x00,
        0x45,
        0x04, 0x7F,
        0x41, 0x00,
        0x05,
        0x20, 0x00,
        0x41, 0x01,
        0x6B,
        0x10, 0x01,
        0x0B,
        0x0B
    ])

    func_factorial = bytes([
        0x00,
        0x20, 0x00,
        0x41, 0x02,
        0x49,
        0x04, 0x7F,
        0x41, 0x01,
        0x05,
        0x20, 0x00,
        0x20, 0x00,
        0x41, 0x01,
        0x6B,
        0x10, 0x03,
        0x6C,
        0x0B,
        0x0B
    ])

    func_call_via_table = bytes([
        0x00,
        0x20, 0x00,
        0x11, 0x00, 0x00,
        0x0B
    ])

    func_main_body = bytes([
        0x01, 0x01, 0x7F,
        0x20, 0x00,
        0x10, 0x01,
        0x22, 0x01,
        0x10, 0x00,
        0x20, 0x00,
        0x10, 0x03,
        0x20, 0x01,
        0x10, 0x04,
        0x6A,
        0x0B
    ])

    code_section = (
        bytes([0x05]) +
        _leb128_u(len(func_is_even)) + func_is_even +
        _leb128_u(len(func_is_odd)) + func_is_odd +
        _leb128_u(len(func_factorial)) + func_factorial +
        _leb128_u(len(func_call_via_table)) + func_call_via_table +
        _leb128_u(len(func_main_body)) + func_main_body
    )

    wasm = _encode_header()
    wasm += _encode_section(1, type_section)
    wasm += _encode_section(2, import_section)
    wasm += _encode_section(3, func_section)
    wasm += _encode_section(4, table_section)
    wasm += _encode_section(7, export_section)
    wasm += _encode_section(9, elem_section)
    wasm += _encode_section(10, code_section)

    return {
        'name': 'mutual_recursion',
        'description': 'Mutual recursion: is_even/is_odd, self-recursion: factorial, plus call_indirect via table',
        'wat_source': '''(module
  (import "env" "log" (func $log (param i32)))
  (type $t0 (func (param i32) (result i32)))
  (type $t1 (func (param i32)))
  (table $t 10 funcref)
  (func $is_even (param i32) (result i32)
    local.get 0
    i32.eqz
    if (result i32)
      i32.const 1
    else
      local.get 0
      i32.const 1
      i32.sub
      call $is_odd
    end)
  (func $is_odd (param i32) (result i32)
    local.get 0
    i32.eqz
    if (result i32)
      i32.const 0
    else
      local.get 0
      i32.const 1
      i32.sub
      call $is_even
    end)
  (func $factorial (param i32) (result i32)
    local.get 0
    i32.const 2
    i32.lt_u
    if (result i32)
      i32.const 1
    else
      local.get 0
      local.get 0
      i32.const 1
      i32.sub
      call $factorial
      i32.mul
    end)
  (func $call_via_table (param i32) (result i32)
    local.get 0
    call_indirect (type $t0))
  (func $main (param i32) (result i32)
    (local i32)
    local.get 0
    call $is_even
    local.tee 1
    call $log
    local.get 0
    call $factorial
    local.get 1
    call $call_via_table
    i32.add)
  (elem (i32.const 0) $is_even $is_odd $factorial)
  (export "is_even" (func $is_even))
  (export "is_odd" (func $is_odd))
  (export "factorial" (func $factorial))
  (export "main" (func $main)))''',
        'binary': wasm,
        'hex': wasm.hex()
    }


def create_fibonacci_iterative() -> dict:
    """
    (module
      (type $0 (func (param i32) (result i32)))
      (func $0 (type $0)
        (local i32 i32 i32)
        local.get 0
        i32.const 2
        i32.lt_u
        if (result i32)
          local.get 0
        else
          i32.const 0
          local.set 1
          i32.const 1
          local.set 2
          i32.const 2
          local.set 3
          block
            loop
              local.get 3
              local.get 0
              i32.gt_u
              br_if 1
              local.get 1
              local.get 2
              i32.add
              local.set 4
              local.get 2
              local.set 1
              local.get 4
              local.set 2
              local.get 3
              i32.const 1
              i32.add
              local.set 3
              br 0
            end
          end
          local.get 2
        end
      )
      (export "fib_iter" (func $0))
    )
    """
    type_section = bytes([
        0x01,
        0x60, 0x01, 0x7F, 0x01, 0x7F
    ])

    func_section = bytes([0x01, 0x00])

    export_section = (
        bytes([0x01]) +
        _encode_string("fib_iter") +
        bytes([0x00, 0x00])
    )

    func_body = bytes([
        0x03, 0x01, 0x7F, 0x01, 0x7F, 0x01, 0x7F,
        0x20, 0x00,
        0x41, 0x02,
        0x49,
        0x04, 0x7F,
        0x20, 0x00,
        0x05,
        0x41, 0x00,
        0x21, 0x01,
        0x41, 0x01,
        0x21, 0x02,
        0x41, 0x02,
        0x21, 0x03,
        0x02, 0x40,
        0x03, 0x40,
        0x20, 0x03,
        0x20, 0x00,
        0x4A,
        0x0D, 0x01,
        0x20, 0x01,
        0x20, 0x02,
        0x6A,
        0x21, 0x04,
        0x20, 0x02,
        0x21, 0x01,
        0x20, 0x04,
        0x21, 0x02,
        0x20, 0x03,
        0x41, 0x01,
        0x6A,
        0x21, 0x03,
        0x0C, 0x00,
        0x0B,
        0x0B,
        0x20, 0x02,
        0x0B,
        0x0B
    ])
    code_section = bytes([0x01]) + _leb128_u(len(func_body)) + func_body

    wasm = _encode_header()
    wasm += _encode_section(1, type_section)
    wasm += _encode_section(3, func_section)
    wasm += _encode_section(7, export_section)
    wasm += _encode_section(10, code_section)

    return {
        'name': 'fibonacci_iterative',
        'description': 'Iterative Fibonacci (homologous to fibonacci recursive)',
        'wat_source': '''(module
  (func $fib_iter (param i32) (result i32)
    (local i32 i32 i32)
    local.get 0
    i32.const 2
    i32.lt_u
    if (result i32)
      local.get 0
    else
      i32.const 0
      local.set 1
      i32.const 1
      local.set 2
      i32.const 2
      local.set 3
      block
        loop
          local.get 3
          local.get 0
          i32.gt_u
          br_if 1
          local.get 1
          local.get 2
          i32.add
          local.set 4
          local.get 2
          local.set 1
          local.get 4
          local.set 2
          local.get 3
          i32.const 1
          i32.add
          local.set 3
          br 0
        end
      end
      local.get 2
    end)
  (export "fib_iter" (func 0)))''',
        'binary': wasm,
        'hex': wasm.hex()
    }


def create_arithmetic_variants() -> dict:
    """
    Multiple functions with same arithmetic pattern but different constants.
    For testing clustering of similar functions.
    
    (module
      (type $0 (func (param i32 i32) (result i32)))
      
      ;; func0: (a + b) * 3 - 5
      (func $0 (type $0)
        local.get 0
        local.get 1
        i32.add
        i32.const 3
        i32.mul
        i32.const 5
        i32.sub
      )
      
      ;; func1: (a + b) * 7 - 11  (same structure, different constants)
      (func $1 (type $0)
        local.get 0
        local.get 1
        i32.add
        i32.const 7
        i32.mul
        i32.const 11
        i32.sub
      )
      
      ;; func2: (a + b) * 4 - 8  (same structure, different constants)
      (func $2 (type $0)
        local.get 0
        local.get 1
        i32.add
        i32.const 4
        i32.mul
        i32.const 8
        i32.sub
      )
      
      ;; func3: (a * b) + 2  (different structure)
      (func $3 (type $0)
        local.get 0
        local.get 1
        i32.mul
        i32.const 2
        i32.add
      )
      
      ;; func4: (a - b) * 6 + 9  (similar to func0/1/2 but sub instead of final sub)
      (func $4 (type $0)
        local.get 0
        local.get 1
        i32.sub
        i32.const 6
        i32.mul
        i32.const 9
        i32.add
      )
      
      (export "calc0" (func $0))
      (export "calc1" (func $1))
      (export "calc2" (func $2))
      (export "calc3" (func $3))
      (export "calc4" (func $4))
    )
    """
    type_section = bytes([
        0x01,
        0x60, 0x02, 0x7F, 0x7F, 0x01, 0x7F
    ])

    func_section = bytes([0x05, 0x00, 0x00, 0x00, 0x00, 0x00])

    export_section = (
        bytes([0x05]) +
        _encode_string("calc0") + bytes([0x00, 0x00]) +
        _encode_string("calc1") + bytes([0x00, 0x01]) +
        _encode_string("calc2") + bytes([0x00, 0x02]) +
        _encode_string("calc3") + bytes([0x00, 0x03]) +
        _encode_string("calc4") + bytes([0x00, 0x04])
    )

    func0_body = bytes([
        0x00,
        0x20, 0x00,
        0x20, 0x01,
        0x6A,
        0x41, 0x03,
        0x6C,
        0x41, 0x05,
        0x6B,
        0x0B
    ])

    func1_body = bytes([
        0x00,
        0x20, 0x00,
        0x20, 0x01,
        0x6A,
        0x41, 0x07,
        0x6C,
        0x41, 0x0B,
        0x6B,
        0x0B
    ])

    func2_body = bytes([
        0x00,
        0x20, 0x00,
        0x20, 0x01,
        0x6A,
        0x41, 0x04,
        0x6C,
        0x41, 0x08,
        0x6B,
        0x0B
    ])

    func3_body = bytes([
        0x00,
        0x20, 0x00,
        0x20, 0x01,
        0x6C,
        0x41, 0x02,
        0x6A,
        0x0B
    ])

    func4_body = bytes([
        0x00,
        0x20, 0x00,
        0x20, 0x01,
        0x6B,
        0x41, 0x06,
        0x6C,
        0x41, 0x09,
        0x6A,
        0x0B
    ])

    code_section = (
        bytes([0x05]) +
        _leb128_u(len(func0_body)) + func0_body +
        _leb128_u(len(func1_body)) + func1_body +
        _leb128_u(len(func2_body)) + func2_body +
        _leb128_u(len(func3_body)) + func3_body +
        _leb128_u(len(func4_body)) + func4_body
    )

    wasm = _encode_header()
    wasm += _encode_section(1, type_section)
    wasm += _encode_section(3, func_section)
    wasm += _encode_section(7, export_section)
    wasm += _encode_section(10, code_section)

    return {
        'name': 'arithmetic_variants',
        'description': 'Multiple functions with same arithmetic pattern (a+b)*C-D but different constants - for clustering test',
        'wat_source': '''(module
  (type $0 (func (param i32 i32) (result i32)))
  (func $calc0 (type $0)
    local.get 0 local.get 1 i32.add i32.const 3 i32.mul i32.const 5 i32.sub)
  (func $calc1 (type $0)
    local.get 0 local.get 1 i32.add i32.const 7 i32.mul i32.const 11 i32.sub)
  (func $calc2 (type $0)
    local.get 0 local.get 1 i32.add i32.const 4 i32.mul i32.const 8 i32.sub)
  (func $calc3 (type $0)
    local.get 0 local.get 1 i32.mul i32.const 2 i32.add)
  (func $calc4 (type $0)
    local.get 0 local.get 1 i32.sub i32.const 6 i32.mul i32.const 9 i32.add)
  (export "calc0" (func 0))
  (export "calc1" (func 1))
  (export "calc2" (func 2))
  (export "calc3" (func 3))
  (export "calc4" (func 4)))''',
        'binary': wasm,
        'hex': wasm.hex()
    }


def create_arithmetic_variants_opt() -> dict:
    """
    Optimized variant of arithmetic_variants - same logic, slightly reordered.
    For cross-module similarity testing.
    
    (module
      (type $0 (func (param i32 i32) (result i32)))
      
      ;; Same as calc0 but with local.tee optimization
      (func $0 (type $0)
        local.get 0
        local.get 1
        i32.add
        local.tee 2
        i32.const 3
        i32.mul
        i32.const 5
        i32.sub
      )
      
      ;; Same as calc1 with different register allocation
      (func $1 (type $0)
        (local i32)
        local.get 0
        local.get 1
        i32.add
        local.set 2
        local.get 2
        i32.const 7
        i32.mul
        i32.const 11
        i32.sub
      )
      
      ;; Same as calc3
      (func $2 (type $0)
        local.get 0
        local.get 1
        i32.mul
        i32.const 2
        i32.add
      )
      
      (export "opt_calc0" (func $0))
      (export "opt_calc1" (func $1))
      (export "opt_calc2" (func $2))
    )
    """
    type_section = bytes([
        0x01,
        0x60, 0x02, 0x7F, 0x7F, 0x01, 0x7F
    ])

    func_section = bytes([0x03, 0x00, 0x00, 0x00])

    export_section = (
        bytes([0x03]) +
        _encode_string("opt_calc0") + bytes([0x00, 0x00]) +
        _encode_string("opt_calc1") + bytes([0x00, 0x01]) +
        _encode_string("opt_calc2") + bytes([0x00, 0x02])
    )

    func0_body = bytes([
        0x01, 0x01, 0x7F,
        0x20, 0x00,
        0x20, 0x01,
        0x6A,
        0x22, 0x02,
        0x41, 0x03,
        0x6C,
        0x41, 0x05,
        0x6B,
        0x0B
    ])

    func1_body = bytes([
        0x01, 0x01, 0x7F,
        0x20, 0x00,
        0x20, 0x01,
        0x6A,
        0x21, 0x02,
        0x20, 0x02,
        0x41, 0x07,
        0x6C,
        0x41, 0x0B,
        0x6B,
        0x0B
    ])

    func2_body = bytes([
        0x00,
        0x20, 0x00,
        0x20, 0x01,
        0x6C,
        0x41, 0x02,
        0x6A,
        0x0B
    ])

    code_section = (
        bytes([0x03]) +
        _leb128_u(len(func0_body)) + func0_body +
        _leb128_u(len(func1_body)) + func1_body +
        _leb128_u(len(func2_body)) + func2_body
    )

    wasm = _encode_header()
    wasm += _encode_section(1, type_section)
    wasm += _encode_section(3, func_section)
    wasm += _encode_section(7, export_section)
    wasm += _encode_section(10, code_section)

    return {
        'name': 'arithmetic_variants_opt',
        'description': 'Optimized variant of arithmetic_variants - same logic, different register allocation (homologous pair)',
        'wat_source': '''(module
  (type $0 (func (param i32 i32) (result i32)))
  (func $opt_calc0 (type $0) (local i32)
    local.get 0 local.get 1 i32.add local.tee 2 i32.const 3 i32.mul i32.const 5 i32.sub)
  (func $opt_calc1 (type $0) (local i32)
    local.get 0 local.get 1 i32.add local.set 2 local.get 2 i32.const 7 i32.mul i32.const 11 i32.sub)
  (func $opt_calc2 (type $0)
    local.get 0 local.get 1 i32.mul i32.const 2 i32.add)
  (export "opt_calc0" (func 0))
  (export "opt_calc1" (func 1))
  (export "opt_calc2" (func 2)))''',
        'binary': wasm,
        'hex': wasm.hex()
    }


def get_all_samples() -> list:
    return [
        create_simple_arithmetic(),
        create_control_flow(),
        create_memory_rw(),
        create_loop(),
        create_multi_function(),
        create_fibonacci(),
        create_with_imports(),
        create_mutual_recursion(),
        create_fibonacci_iterative(),
        create_arithmetic_variants(),
        create_arithmetic_variants_opt(),
    ]


def get_sample_by_name(name: str):
    for sample in get_all_samples():
        if sample['name'] == name:
            return sample
    return None
