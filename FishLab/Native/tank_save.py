"""Validate BP_Fish snapshots and recreate the live roster in a fresh GVAS copy."""
from contextlib import contextmanager
from dataclasses import dataclass
import math
import msvcrt
import os
from pathlib import Path
import re
import shutil
import struct

from balance import CAPACITY
from lineage import WORLD, FISH, WIDTH
import genetics as genes
import adaptation as motor
from school_fixture import set_population
from species import KEYS
from habitat import BEDS

KEEPER = 'NGO0-00000'
DECOR = [f'NGO9-{i+1:05d}' for i in range(len(BEDS))]


@dataclass
class Snapshot:
    source: Path
    world: list[float]
    fish: dict[str, list[float]]

    def records(self):
        return {KEEPER: self.world, **self.fish}


def parse_row(text, fields):
    name, *parts = text.split('|')
    if len(parts) != len(fields) or any(len(part) > WIDTH for part in parts):
        raise ValueError(f'Incomplete record for {name}')
    values = list(map(float, parts))
    if any(not math.isfinite(v) or abs(v) > 1e12 for v in values):
        raise ValueError(f'Invalid number for {name}')
    return name, values


def validate_genome(name, values, world, seen):
    record = values[24:24+len(genes.RECORD)]
    uid, dam, sire, changed, depth = record[:5]
    partner = 5+len(genes.DNA)
    mate_id, mate_depth, conception = record[partner:partner+3]
    suffix = name[5:]
    if suffix.startswith('g'):
        expected = 2001 + ord(suffix[-1])-ord('A')
    else:
        expected = int(suffix)
        if expected < 10000:
            expected += 100*int(values[0])
    if (uid != expected or uid in seen or uid==mate_id or
            any(not n.is_integer() or n < 0 for n in [*record[:5],mate_id,mate_depth]) or
            bool(dam) != bool(sire) or bool(depth) != bool(sire) or
            (sire and (dam==sire or max(dam,sire)>=uid)) or
            changed > len(genes.DNA) or changed > world[-5] or max(depth,mate_depth)>world[-7] or
            not 0 <= conception <= world[0] or mate_id>=10000+world[2]+world[4] or
            any(abs(v)>1 for v in record[5:partner]+record[partner+3:])):
        raise ValueError(f'Invalid genetic record for {name}')
    seen.add(uid)


def read_snapshot(path):
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    if len(lines) < 2 or lines[-1] != 'END':
        raise ValueError('Missing end of checkpoint')
    legacy = lines[0].startswith('DQ3|')
    upgrade = legacy or lines[0].startswith('DQ4|')
    schema = WORLD[:28]+WORLD[-7:] if upgrade else WORLD
    if legacy:
        schema = schema[:28]+schema[-1:]
    version, world = parse_row(lines[0], schema)
    if legacy:
        # Keep previous saves readable. Living fish receive founder chromosomes
        # on first initialization, with unknown parents and zero recorded depth.
        world[-1:-1] = [0., 1., 0., 0., 0., 0.]
    if upgrade:
        world[28:28] = [0.]*len(motor.WORLD)
    seed, mutations, neutral, cold, fixed = world[-6:-1]
    if (not world[-7].is_integer() or not 0 <= world[-7] <= world[2] or
            not seed.is_integer() or not 1 <= seed <= genes.MAX_SEED or
            not mutations.is_integer() or not 0 <= mutations <= world[2]*len(genes.DNA) or
            any(v not in (0, 1) for v in (neutral, cold, fixed))):
        raise ValueError('Invalid genetics settings')
    age, total, born, lost, bought, inherited, generation, depth, updates = world[:9]
    if (version not in ('DQ3', 'DQ4', 'DQ5') or age < 0 or total != len(lines)-2 or total > CAPACITY or
            total != 42+born+bought-lost or inherited > born or born+bought > 90000 or
            updates != sum(world[9:12]) or depth > generation or world[-1] < 1 or
            any(v < 0 or not v.is_integer() for v in world[1:16]+world[-1:])):
        raise ValueError('Inconsistent population or counters')
    if (any(v < 0 or not v.is_integer() for v in world[28:38]) or
            any(v < 0 for v in world[38:40]) or world[31] > world[10] or
            world[32] > world[11] or world[37] > world[36] or world[35] > updates):
        raise ValueError('Invalid learning counters')
    fish = {}
    seen = set()
    schema = FISH[:56]+FISH[-18:] if upgrade else FISH
    if legacy:
        schema = FISH[:24]+FISH[-18:]
    for line in lines[1:-1]:
        name, values = parse_row(line, schema)
        if legacy:
            values[-18:-18] = [0.]*len(genes.RECORD)
        if upgrade:
            values[-18:-18] = [0.]*len(motor.MEMORY)
        if (any(abs(w)>1 for w in values[-33:-18]) or abs(values[57])>1 or
                any(v < 0 or not v.is_integer() for v in values[56:57]+values[58:59]+values[61:66]) or
                min(values[59:61]) < 0 or values[63] > values[62] or values[62] > values[65]):
            raise ValueError(f'Invalid motor policy for {name}')
        kind, gen, desc, received, steps = values[:5]
        if (not re.fullmatch(r'NGO[1-8ABC]-(?:0000[12]|g101[A-T]|[1-9][0-9]{4})', name)
                or name in fish or kind != KEYS.index(name[3])+1
                or (name[5] in '123456789' and int(name[5:]) >= 10000+born+bought)
                or not 0 <= desc <= gen <= generation or desc > depth or steps > updates
                or any(n < 0 or not n.is_integer() for n in values[:5])
                or received not in (0, 1) or values[10] not in (0, 1)
                or not 0 < values[6] <= 1 or any(abs(q) > 38 for q in values[-18:])):
            raise ValueError(f'Invalid fish record for {name}')
        if not legacy:
            validate_genome(name,values,world,seen)
        fish[name] = values
    return Snapshot(path, world, fish)


def latest(paths):
    valid = []
    failures = []
    for path in paths:
        if path.exists():
            try:
                valid.append(read_snapshot(path))
            except ValueError as exc:
                failures.append(f'{path}: {exc}')
    if failures:
        if not valid:
            raise ValueError('\n'.join(failures))
        print('Skipping incomplete checkpoint', *failures)
    return max(valid, key=lambda s: s.world[-1], default=None)


def rebuild_roster(saved, fish):
    # Only the fresh 46-actor trial copy has this layout. Each ID appears
    # in the native identifier, the drawing path and the luminance path.
    names = [KEEPER, *fish, *DECOR]
    files = [p for p in (saved/'SaveGames').glob('*.sav') if not p.name.startswith('AllSavegames')]
    if len(files) != 2:
        raise ValueError('Expected two copies of the founder tank')
    for path in files:
        data = path.read_bytes()
        start = data.index(b'TexturePath_')-4
        end = data.index(b'Timestamp\0')-4
        if (end-start != 46*2678 or
                struct.unpack_from('<IBI', data, start-9) != (end-start+4, 0, 46)):
            raise ValueError('Unexpected Learn42 array layout')
        templates = {}
        for offset in range(start, end, 2678):
            record = data[offset:offset+2678]
            match = re.search(rb'/fishtextures/([A-Za-z0-9-]{10})\.png\0', record)
            if not match or record.count(match[1]) != 3:
                raise ValueError('Invalid founder texture path')
            templates[match[1].decode('ascii')] = record
        body = bytearray(struct.pack('<I', len(names)))
        for name in names:
            source = name if name in templates else name[:4]+'-00001'
            body.extend(templates[source].replace(source.encode(), name.encode()))
        path.write_bytes(data[:start-9]+struct.pack('<IB', len(body), 0)+body+data[end:])
    set_population(saved, len(names))
    folder = saved/'fishtextures'
    for name,(art,*_) in zip(DECOR[3:],BEDS[3:]):
        shutil.copyfile(Path(__file__).parent/'fish'/f'{art}.png',folder/(name+'.png'))
        shutil.copyfile(folder/'NGO9-00001_lumin.png',folder/(name+'_lumin.png'))
    for name in fish:
        if name[5] in '123456789':
            for suffix in ('.png', '_lumin.png'):
                shutil.copyfile(folder/(name[:4]+'-young'+suffix), folder/(name+suffix))


def prepare_tank(saved, tank):
    for folder in ('Memory', 'Loaded', 'Births', 'Pedigree', 'Entries', 'Deaths', 'Steps'):
        (saved/folder).mkdir()
    previous = latest([tank/'current.txt', tank/'previous.txt'])
    if not previous:
        starters = [f'NGO{key}-{n:05d}' for key in KEYS for n in (1,2)]
        starters.extend(f'NGO{KEYS[i%7]}-g101{chr(65+i)}' for i in range(20))
        rebuild_roster(saved,starters)
    else:
        rebuild_roster(saved, previous.fish)
        for name, values in previous.records().items():
            payload = ''.join(f'{v:>{WIDTH}.6f}' for v in values)
            if len(payload) != WIDTH*len(values):
                raise ValueError('Memory field overflow')
            (saved/'Memory'/f'{name}.txt').write_text(payload, encoding='ascii')
    return previous


def verify_restore(saved, previous):
    for name, expected in previous.records().items():
        path = saved/'Loaded'/f'{name}.txt'
        actual, values = parse_row(path.read_text(encoding='utf-8-sig'), expected)
        if actual != name or values != expected:
            raise ValueError(f'Failed memory round-trip for {name}')


def commit(saved, tank, previous):
    snapshot = latest([saved/'Reef-A.txt', saved/'Reef-B.txt'])
    if snapshot is None:
        return
    if previous:
        verify_restore(saved, previous)
        if snapshot.world[-1] <= previous.world[-1] or snapshot.world[0] < previous.world[0]:
            raise ValueError('Checkpoint out of order')
        if previous.source == tank/'current.txt':
            shutil.copyfile(previous.source, tank/'backup.tmp')
            os.replace(tank/'backup.tmp', tank/'previous.txt')
    shutil.copyfile(snapshot.source, tank/'pending.tmp')
    os.replace(tank/'pending.tmp', tank/'current.txt')
    print(f'Saved {len(snapshot.fish)} fish at day {snapshot.world[0]:.3f} in {tank}')


@contextmanager
def lock_tank(tank):
    tank.mkdir(parents=True, exist_ok=True)
    with (tank/'session.lock').open('a+b') as handle:
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise RuntimeError(f'Tank already open: {tank}') from exc
        yield
