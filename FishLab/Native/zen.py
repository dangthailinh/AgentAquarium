"""Zen extensions for the pinned UE 5.6.1 BP_Fish, including script imports and actor state."""
import hashlib
import struct
import subprocess

from build_slow_swim import TOC, RETOC, FISH_HASH
from fish_kismet import Function, variable, Expr, raw, field, join, call, SELF, integer, context

IMPORTS = [
    'Engine.GameplayStatics.GetPlayerController',
    'Engine.PlayerController.WasInputKeyJustPressed',
    'InputCore.Key',
    'Engine.KismetStringLibrary.Conv_IntToString',
    'Engine.TextRenderComponent.SetWorldSize',
    'Engine.SceneComponent.SetAbsolute',
    'Engine.Actor.SetActorEnableCollision',
    'Engine.Actor.SetActorHiddenInGame',
    'Engine.KismetStringLibrary.Conv_StringToDouble',
    'Engine.KismetStringLibrary.Right',
    'Engine.Actor.K2_DestroyActor',
    'Engine.PlayerController.IsInputKeyDown',
    'Engine.KismetStringLibrary.Mid',
    'Engine.KismetSystemLibrary.GetCommandLine',
    'Drawquarium.WorkshopItemLibrary.SaveStringToTXTFile',
    'Drawquarium.WorkshopItemLibrary.LoadTextFile',
    'Engine.KismetStringLibrary.Conv_DoubleToString',
    'Engine.KismetStringLibrary.EqualEqual_StrStr',
    'Engine.KismetMathLibrary.Conv_IntToDouble',
]


def read_names(data, start):
    count, length = struct.unpack_from('<II', data, start)
    headers = start + 16 + 8 * count
    chars = headers + 2 * count
    pos = chars
    names = []
    for i in range(count):
        h = struct.unpack_from('>H', data, headers + 2*i)[0]
        size = (h & 32767) * (1 + (h >> 15))
        names.append(data[pos:pos+size].decode('utf-16-le' if h & 32768 else 'utf-8'))
        pos += size
    if pos != chars + length:
        raise ValueError('Name batch size mismatch')
    return names, pos


def script_ids():
    data = (TOC.parent / 'global.ucas').read_bytes()
    names, pos = read_names(data, 0)
    count, = struct.unpack_from('<I', data, pos)
    objects = {}
    for index, _, key, outer, _ in struct.iter_unpack('<IIQQQ', data[pos+4:pos+4+32*count]):
        objects[key] = (names[index & 0x3fffffff], outer)
    def resolve(key):
        if key not in objects:
            return ''
        name, parent = objects[key]
        return (resolve(parent) + '.' + name).lstrip('.')
    return {resolve(k): k for k in objects}


def add_names(head):
    # Copy exact hashed FNames from BP_Manager. Keep batch expansion 8-byte aligned.
    rows = subprocess.check_output([RETOC, 'list', TOC, '--path', '--store'], text=True)
    row, = [r for r in rows.splitlines() if '/BP_Manager.uasset ' in r]
    manager = subprocess.check_output([RETOC, 'get', TOC, row.split()[1]])
    src, _ = read_names(manager, 60)
    names, end = read_names(head, 60)
    if len(names) != 820:
        raise ValueError('Unexpected BP_Fish names')
    extra = ['Spawn Fish', 'Kill Fish', 'In Aquarium', 'All Fish', 'Textures']
    hashes = b''.join(manager[76+8*src.index(n):84+8*src.index(n)] for n in extra)
    sizes = b''.join(struct.pack('>H',len(n)) for n in extra)
    chars = ''.join(extra).encode('ascii')
    p = 76 + 8*len(names)
    q = p + 2*len(names)
    new = bytearray(head[:p] + hashes + head[p:q] + sizes + head[q:end] + chars + head[end:])
    delta = len(new)-len(head)
    if delta % 8:
        raise ValueError('Bad batch alignment')
    struct.pack_into('<II',new,60,len(names)+len(extra),end-q+len(chars))
    for i in [1,5,6,7,8,9,10,11,12,13,14]:
        old, = struct.unpack_from('<I',head,4*i)
        struct.pack_into('<I',new,4*i,old+delta)
    return new


def patch_fish(package, hooks, state_count=0, manager=False, textures=0):
    if hashlib.sha256(package).hexdigest() != FISH_HASH:
        raise ValueError('This mod requires Drawquarium 27341318')
    start, = struct.unpack_from('<I',package,4)
    imports, table, end = struct.unpack_from('<III',package,28)
    head = bytearray(package[:start])
    symbols = script_ids()
    for i, name in enumerate(IMPORTS, 247):
        offset = imports + 8*i
        if head[offset:offset+8] != b'\xff'*8:
            raise ValueError('Expected unused script import')
        struct.pack_into('<Q',head,offset,symbols['/Script/'+name])
    exports = []
    cursor = start
    for pos in range(table,end,72):
        offset, length = struct.unpack_from('<QQ',head,pos)
        if start+offset != cursor:
            raise ValueError('Non-contiguous package')
        exports.append(package[cursor:cursor+length])
        cursor += length
    if state_count:
        cls = bytearray(exports[0])
        if struct.unpack_from('<I',cls,652)[0] != 189:
            raise ValueError('Changed class')
        props = bytearray()
        for i in range(state_count):
            prop = cls[7050:7097]
            struct.pack_into('<II',prop,8,676,701+i)
            props.extend(prop)
        # Copy My Fish Texture's UTexture2D property so the GC tracks cached poses.
        for i in range(textures):
            prop = cls[4868:4919]
            if struct.unpack_from('<II',prop,8) != (524,0):
                raise ValueError('Changed texture field')
            struct.pack_into('<II',prop,8,824,i+1)
            props.extend(prop)
        state_count += textures
        struct.pack_into('<I',cls,652,189+state_count)
        exports[0] = bytes(cls[:10140] + props + cls[10140:])
        # The penultimate unversioned CDO fragment begins at AActor field 0
        # (189 in BP_Fish). Skip new zero-default properties before that field.
        defaults = bytearray(exports[1])
        if defaults[60:64] != bytes.fromhex('02023b03'):
            raise ValueError('Unexpected default property fragments')
        # Each unversioned fragment has seven skip bits. A pure skip fragment
        # consumes no data or zero-mask bits and can precede the actor fields.
        skip_groups, defaults[60] = divmod(2 + state_count, 127)
        defaults[60:60] = b'\x7f\x00' * skip_groups
        exports[1] = bytes(defaults)
    for index, start_code, hook in hooks:
        fn = Function(exports,index,start_code)
        hook(fn)
        fn.finish()
    offset = 0
    for i, data in enumerate(exports):
        struct.pack_into('<QQ',head,table + i*72,offset,len(data))
        offset += len(data)
    if manager:
        head = add_names(head)
    return bytes(head) + b''.join(exports) + package[cursor:]


def state(index):
    return variable(676, 1, 701+index)


def member(index, base=variable(523)):
    return join(raw(b'\x42'),field(index,-337),base)


def string(text):
    return raw(b'\x1f'+text.encode('ascii')+b'\0')


def concat(*parts):
    items = [string(v) if isinstance(v,str) else v for v in parts]
    result = items[0]
    for item in items[1:]:
        result = call(174,result,item)
    return result


def digits(value):
    return call(250, call(121, value))


def key(name, held=False):
    # FKey is a name plus a transient detail cache on this Win64 build.
    button = join(Expr(struct.pack('<Bii',0x2f,-250,24),13),
                  call(177,string(name)),raw(b'\x30'))
    return context(call(247,SELF,integer(0)),call(258 if held else 248,button,member=True))


def virtual(name, *args):
    return join(Expr(struct.pack('<BII',0x45,name,0),13), *args, raw(b'\x16'))


def flag(value):
    return raw(b'\x27' if value else b'\x28')


def native_fish():
    return call(175,member(680),string('/fishtextures/NGO'),flag(True),flag(False))


Function.templates.update({
    'str': (64, 316, 47, 105),
    'text': (64, 363, 47, 108),
    'info': (51, 2755, 51, 478),
})


def write_member(fn, base, index, value):
    fn.emit(join(raw(b'\x0f'),field(index,-337),member(index,base),value))


def show_tag(fn, text, size=10):
    tag = variable(679)
    caption = fn.cache(text, 'str')
    rendered = fn.cache(call(198,caption), 'text')
    fn.emit(context(tag,call(211,flag(True),flag(False),member=True)))
    fn.emit(context(tag,call(251,raw(struct.pack('<Bf',0x1e,size)),member=True)))
    fn.emit(context(tag,call(213,rendered,member=True)))
    # Copy Name Tag's K2_SetWorldRotation with the same hit-result local.
    fn.emit(Expr(fn.exports[84][fn.start+294:fn.start+374],68))
    fn.emit(context(tag,call(212,call(104,raw(struct.pack('<Bd',0x37,1.0))),member=True)))


def row(fn, name, values):
    # Keep the nested Kismet call depth bounded even for a long fish record.
    result = fn.cache(name,'str')
    for start in range(0,len(values),6):
        parts = [piece for v in values[start:start+6] for piece in ('|',call(263,v))]
        fn.assign(result,concat(result,*parts))
    return result


def save(path, content):
    return call(261,concat(call(186),path),content)
