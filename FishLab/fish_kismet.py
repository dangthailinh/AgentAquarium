"""Small UE 5.6.1 Kismet writer for the inspected Drawquarium BP_Fish package."""
from dataclasses import dataclass
import hashlib
import struct

from build_slow_swim import FISH_HASH


@dataclass(frozen=True)
class Expr:
    disk: bytes
    vm: int  # Script offsets address expanded pointers in the Win64 VM.

    # Scalar operators compile double expressions. Vector math is explicit.
    def __add__(self, other):
        return call(95, self, scalar(other))

    def __sub__(self, other):
        return call(164, self, scalar(other))

    def __mul__(self, other):
        return call(138, self, scalar(other))

    def __truediv__(self, other):
        return call(108, self, scalar(other))

    def __rsub__(self, other):
        return scalar(other) - self

    def __radd__(self, other):
        return self + other

    def __rmul__(self, other):
        return self * other


def raw(value):
    return Expr(value, len(value))


def join(*parts):
    return Expr(b''.join(p.disk for p in parts), sum(p.vm for p in parts))


def field(name, owner=1, number=0):
    return Expr(struct.pack('<IIIi', 1, name, number, owner), 8)


def variable(name, owner=1, number=0, opcode=1):
    return join(raw(bytes([opcode])), field(name, owner, number))


def descriptor(var):
    if var.disk[0] not in (0, 1, 0x48) or len(var.disk) != 17:
        raise ValueError("Expected a property reference")
    return Expr(var.disk[1:], 8)


def double(value):
    return raw(struct.pack('<Bd', 0x37, value))


def scalar(value):
    return value if isinstance(value, Expr) else double(value)


def integer(value):
    return raw(struct.pack('<Bi', 0x1d, value))


def byte(value):
    return raw(bytes([0x24, value]))


def obj(index):
    return Expr(struct.pack('<Bi', 0x20, index), 9)


SELF = raw(b'\x17')
ARRAY_LIBRARY = obj(-228)


def call(index, *args, member=False):
    op = 0x1c if member else 0x68
    return join(Expr(struct.pack('<Bi', op, -index - 1), 9), *args, raw(b'\x16'))


def context(actor, expression, result=None):
    prop = descriptor(result) if result else raw(bytes(8))
    return join(raw(b'\x19'), actor, raw(struct.pack('<I', expression.vm)), prop, expression)


def trait(index):
    # My Fish Info.CharacterTraits from Get Fish Trait, owned by two UserDefinedStructs.
    member = (398, 644, 265, 20, 507, 508)[index]
    return join(raw(b'\x42'), field(member, -338), raw(b'\x42'), field(267, -337), variable(523))


class Function:
    # Local, non-parameter FProperties copied from Swim Movement and Befriend Lonely Fish.
    # The nested ObjectProperty in the array template is part of the outer record.
    templates = {
        'double': (114, 457, 47, 676),
        'vector': (114, 6184, 51, 677),
        'int': (26, 71, 47, 671),
        'array': (26, 316, 98, 144),
        'fish': (26, 467, 51, 63),
    }

    def __init__(self, exports, index, start):
        self.exports = exports
        self.index = index
        self.start = start
        original = exports[index]
        self.memory, self.size = struct.unpack_from('<II', original, start - 8)
        if start + self.size + 12 != len(original) or original[-15:-12] != b'\x04\x0b\x53':
            raise ValueError('Unexpected script boundary')
        self.pc = self.memory - 3
        self.code = bytearray()
        self.properties = []
        self.labels = {}
        self.fixups = []

    def local(self, kind='double'):
        author, pos, length, name = self.templates[kind]
        prop = bytearray(self.exports[author][pos:pos + length])
        number = 101 + len(self.properties)
        if kind in ('array', 'fish'):
            number = 0
        struct.pack_into('<II', prop, 8, name, number)
        self.properties.append(prop)
        return variable(name, self.index + 1, number, 0)

    def emit(self, expr):
        self.code.extend(expr.disk)
        self.pc += expr.vm

    def assign(self, dest, value):
        self.emit(join(raw(b'\x0f'), descriptor(dest), dest, value))

    def cache(self, value, kind='double'):
        dest = self.local(kind)
        self.assign(dest, value)
        return dest

    def components(self, value):
        xyz = [self.local() for _ in range(3)]
        self.emit(call(101, value, *xyz))
        return xyz

    def label(self, name):
        if name in self.labels:
            raise ValueError(name)
        self.labels[name] = self.pc

    def jump(self, name, unless=None):
        self.fixups.append((len(self.code) + 1, name))
        self.emit(raw(struct.pack('<BI', 7 if unless else 6, 0)))
        if unless:
            self.emit(unless)

    def finish(self):
        for offset, name in self.fixups:
            struct.pack_into('<I', self.code, offset, self.labels[name])
        original = self.exports[self.index]
        header = bytearray(original[:self.start - 8])
        count, = struct.unpack_from('<I', header, 14)
        struct.pack_into('<I', header, 14, count + len(self.properties))
        header.extend(b''.join(self.properties))
        header.extend(struct.pack('<II', self.pc + 3, self.size + len(self.code)))
        # Old jumps to EX_Return now enter the extension. Keep the original return and flags.
        self.exports[self.index] = bytes(header + original[self.start:-15] + self.code + original[-15:])
        print(f'Export {self.index}: +{len(self.properties)} locals, +{len(self.code)} bytes, '
              f'{self.pc + 3} VM bytes')


def extend_fish(package, movement, goal):
    if hashlib.sha256(package).hexdigest() != FISH_HASH:
        raise ValueError('Only the inspected BP_Fish from build 27341318 is supported')
    start, = struct.unpack_from('<I', package, 4)
    table, end = struct.unpack_from('<II', package, 32)
    header = bytearray(package[:start])
    exports = []
    cursor = start
    for pos in range(table, end, 72):
        offset, size = struct.unpack_from('<QQ', package, pos)
        if start + offset != cursor:
            raise ValueError('Unexpected export order')
        exports.append(package[cursor:cursor + size])
        cursor += size
    for index, script, append in [(114, 8226, movement), (63, 990, goal)]:
        fn = Function(exports, index, script)
        append(fn)
        fn.finish()
    offset = 0
    for index, data in enumerate(exports):
        struct.pack_into('<QQ', header, table + index * 72, offset, len(data))
        offset += len(data)
    return bytes(header) + b''.join(exports) + package[cursor:]
