"""Create an isolated comparison tank from the one-fish GVAS sample."""
import re
import shutil
import struct
import time
from pathlib import Path

# Happy, Social, Cautious, Appetite, MaxBodySize, MaxSpeed.
TEMPERAMENTS = (
    (.86, .82, .14, .50, 1.20, 1.12),
    (.65, .96, .46, .60, 1.12, 1.06),
    (.80, .90, .65, .40, 1.04, .98),
    (.78, .77, .45, .44, 1.15, .99),
    (.60, .92, .78, .58, 1.02, 1.08),
    (.84, .81, .25, .57, 1.20, 1.03),
    (.72, .93, .55, .48, 1.10, 1.07),
    (.93, .29, .22, .52, 1.13, 1.11),
)


def make_school(saved: Path, members=None):
    """Only call on a new throwaway copy. Reject other schemas and populated tanks."""
    fish_files = [f for f in (saved / 'SaveGames').glob('*.sav') if not f.name.startswith('AllSavegames')]
    if len(fish_files) != 2 or any(f.stat().st_size != 4671 for f in fish_files):
        raise ValueError('This fixture requires the original 1-fish sample.')
    original = fish_files[0].read_bytes()
    first = original.index(b'TexturePath_') - 4
    end = original.index(b'Timestamp\x00') - 4
    if struct.unpack_from('<IBI', original, first - 9) != (end - first + 4, 0, 1):
        raise ValueError('Unexpected aquarium array layout')
    template = original[first:end]
    basename = re.search(rb'/fishtextures/([^\x00/]+)\.png\x00', template).group(1)
    if len(basename) != 10 or template.count(basename) != 3:
        raise ValueError('Unknown texture path layout')
    ticks = int(time.time() * 10_000_000) + 621355968000000000
    copies = []
    if members is None:
        members = [(f'Shoal-{i + 1:04d}', traits, None) for i, traits in enumerate(TEMPERAMENTS)]
    for index, (name, traits, image) in enumerate(members):
        if not re.fullmatch(r'[A-Za-z0-9-]{10}', name) or len(traits) != 6:
            raise ValueError('Invalid aquarium member')
        record = bytearray(template.replace(basename, name.encode('ascii')))
        for field, value in zip(('Happy', 'Social', 'Cautious', 'Appetite', 'MaxBodySize', 'MaxSpeed'), traits):
            match = re.search(field.encode() + rb'_\d+_[A-F0-9]{32}\0....DoubleProperty\0.{9}', record, re.S)
            struct.pack_into('<d', record, match.end(), value)
        for field, date in [(b'LastFed_', ticks), (b'Birth_', ticks - 12 * 864000000000)]:
            anchor = record.index(b'/Script/CoreUObject\x00', record.index(field))
            struct.pack_into('<q', record, anchor + len(b'/Script/CoreUObject\x00') + 9, date)
        # The original sample has a single fish. Keep only one first-fish flag.
        if index:
            record[record.index(b'CharacterTraits_') - 5] = 0
        record[record.index(b'FishDisplayName_') - 5] = 0
        copies.append(record)
        for suffix in ('.png', '_lumin.png'):
            folder = saved / 'fishtextures'
            source = image if image and suffix == '.png' else folder / (basename.decode() + suffix)
            shutil.copyfile(source, folder / (name + suffix))
    body = struct.pack('<I', len(copies)) + b''.join(copies)
    for file in fish_files:
        raw = file.read_bytes()
        if raw[first:end] != template:
            raise ValueError('Aquarium A and B differ')
        file.write_bytes(raw[:first-9] + struct.pack('<IB', len(body), 0) + body + raw[end:])
    set_population(saved, len(copies))


def set_population(saved, count):
    for file in (saved / 'SaveGames').glob('AllSavegames_*.sav'):
        raw = bytearray(file.read_bytes())
        matches = list(re.finditer(rb'Fish_7_[A-F0-9]{32}\0....IntProperty\0.{9}', raw, re.S))
        if len(matches) != 2:
            raise ValueError('Unexpected global counter layout')
        for m in matches:
            struct.pack_into('<i', raw, m.end(), count)
        file.write_bytes(raw)
