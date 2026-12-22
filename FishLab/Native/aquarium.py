"""Prepare a separate GVAS aquarium and launch the actual installed Drawquarium."""
import argparse
import filecmp
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from school_fixture import make_school, TEMPERAMENTS
from species import FISH, CHASE, prefix, artwork
from tank_save import commit, lock_tank, prepare_tank
from genetics import MAX_SEED
from build_slow_swim import GAME, TOC, SHIPPING_HASH, TOC_HASH, PATCH_NAME, check_file

LOCAL = Path(os.environ['LOCALAPPDATA'])
PROFILE = LOCAL / 'AgentAquarium'
EXE = GAME.parent / 'Drawquarium.exe'
TRAITS = TEMPERAMENTS + (
    (.77, .11, .31, .60, 1.19, .86),
    (.81, .26, .23, .61, 1.15, .97),
    (.90, .16, .18, .58, 1.10, 1.24),
)
assert len(TRAITS) == len(FISH)


def prepare(profile, cohort=False):
    profile.mkdir(parents=True, exist_ok=True)
    if (profile / 'Saved').exists():
        return
    with tempfile.TemporaryDirectory(dir=profile) as temp:
        staged = Path(temp) / 'Saved'
        source = LOCAL / 'Drawquarium/Saved'
        for folder in ('SaveGames', 'fishtextures', 'Config/Windows', 'thumbnails'):
            if (source / folder).is_dir():
                shutil.copytree(source / folder, staged / folder)
        members = [('NGO0-00000', TEMPERAMENTS[0], ROOT / 'fish/0.png')]
        for kind, traits in enumerate(TRAITS, start=1):
            for index in (1, 2):
                members.append((f'{prefix(kind)}-{index:05d}', traits, ROOT / f'fish/{artwork(kind)}.png'))
        if cohort:
            # Keep the 11 breeding pairs. Add fry of the seven prey species.
            # The same ten-character generation IDs are valid for both trials.
            for index in range(20):
                kind = 1 + index % (CHASE-1)
                fish_id = f'{prefix(kind)}-g101{chr(65+index)}'
                members.append((fish_id, TRAITS[kind-1], ROOT / f'fish/{artwork(kind)}.png'))
            assert len(members) == 43  # 42 fish plus the snail
        for index in range(3):
            members.append((f'NGO9-{index+1:05d}', TEMPERAMENTS[0], ROOT / f'fish/{9+index}.png'))
        make_school(staged, members)
        folder = staged / 'fishtextures'
        for kind in range(1, len(FISH) + 1):
            key = prefix(kind)
            for suffix in ('.png', '_lumin.png'):
                shutil.copyfile(folder / f'{key}-00001{suffix}', folder / f'{key}-young{suffix}')
            if kind >= CHASE:
                for frame in range(1, 5):
                    src = ROOT / f'fish/{artwork(kind)}-bite{frame}.png'
                    shutil.copyfile(src, folder / f'{key}-bite{frame}.png')
        staged.rename(profile / 'Saved')


def new_trial(cohort=True):
    # Kill Fish updates the active GVAS even when the new actors use Skip Save.
    # Never play the founder template or overwrite an earlier trial.
    founders = PROFILE / ('Founders-Learn42' if cohort else 'Founders-Hunt')
    prepare(founders, cohort)
    trial = Path(tempfile.mkdtemp(dir=PROFILE, prefix='Trial-'))
    shutil.copytree(founders / 'Saved', trial / 'Saved')
    return trial


def play():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--control', action='store_true', help='Use the fixed policy with 42 fish')
    mode.add_argument('--classic', action='store_true', help='Original 22-fish AgentAquarium trial')
    parser.add_argument('--practice', action='store_true', help='Keep 42 fish for load tests, release catches')
    parser.add_argument('--tank', help='Persistent aquarium name, default main. Control and learning are separate.')
    parser.add_argument('--seed', type=int, help='Genetics seed for a new tank (1..20000)')
    parser.add_argument('--neutral', action='store_true', help='Track chromosomes with phenotype effects disabled')
    parser.add_argument('--no-transfer', action='store_true', help='Learn from zero at birth')
    parser.add_argument('--no-mutation', action='store_true', help='Recombine without mutations')
    parser.add_argument('--fast', action='store_true', help='Start at 8x aquarium speed')
    parser.add_argument('--silent', action='store_true', help='Run without game audio')
    parser.add_argument('--basic',action='store_true',help='Original Q policy in the same planted tank')
    parser.add_argument('--trace',action='store_true',help='Save movement and model samples for research')
    options = parser.parse_args()
    if options.basic and options.control:
        parser.error('Choose either --basic or --control')
    if (options.basic or options.trace) and (options.classic or options.practice):
        parser.error('Policy experiments require a living cohort')
    if options.seed is not None and not 1 <= options.seed <= MAX_SEED:
        parser.error('Expected a genetics seed between 1 and 20000')
    if options.no_transfer and options.control:
        parser.error('Control fish already use the fixed policy')
    if (options.practice or options.classic) and (options.seed is not None or options.neutral or
                                                 options.no_transfer or options.no_mutation):
        parser.error('Genetics options require a live cohort')
    if options.practice and options.classic:
        parser.error('--practice requires a 42-fish cohort')
    if options.tank is not None:
        if options.practice or options.classic or not re.fullmatch('[A-Za-z0-9_-]{1,40}', options.tank):
            parser.error('--tank requires a live cohort and a name with 1-40 letters, digits, - or _')
    check_file(GAME / 'Binaries/Win64/Drawquarium-Win64-Shipping.exe', SHIPPING_HASH)
    check_file(TOC, TOC_HASH)
    for extension in ('pak', 'utoc', 'ucas'):
        name = PATCH_NAME + '.' + extension
        if not filecmp.cmp(ROOT / 'AgentAquarium' / name, TOC.parent / name, shallow=False):
            raise ValueError(f'Check the AgentAquarium package in Content/Paks: {name}')
    if options.classic or options.practice:
        return launch(options)
    mode = 'control' if options.control else 'learn'
    # A dot separates treatment flags from names allowed by --tank.
    if options.basic:
        mode += '.basic'
    if options.neutral:
        mode += '.neutral'
    if options.no_transfer:
        mode += '.cold'
    if options.no_mutation:
        mode += '.fixed'
    tank = PROFILE / 'Tanks' / (mode + '-' + (options.tank or 'main').lower())
    with lock_tank(tank):
        return launch(options, tank)


def launch(options, tank=None):
    profile = new_trial(not options.classic)
    args = [str(EXE), '-UserDir=' + str(profile) + '/', '-NoSteam', '-nosplash', '-windowed']
    if not options.classic:
        args.append('-DQControl42' if options.control else '-DQLearn42')
    if options.practice:
        args.append('-DQPractice')
    if options.silent:
        args.append('-nosound')
    if options.fast:
        args.append('-DQFast')
    if tank:
        saved = profile/'Saved'
        if options.basic:
            args.append('-DQBasic')
        if options.trace:
            (saved/'Trace').mkdir()
            args.append('-DQTrace')
        previous = prepare_tank(saved, tank)
        flags = [options.neutral, options.no_transfer, options.no_mutation]
        if previous:
            if (options.seed is not None and options.seed != previous.world[-6]) or previous.world[-4:-1] != flags:
                raise ValueError('Existing tank has different settings. Use a new --tank name.')
            seed = int(previous.world[-6])
        else:
            seed = options.seed or secrets.randbelow(MAX_SEED)+1
        (saved/'Seed.txt').write_text(str(seed),encoding='ascii')
        for enabled, flag in zip(flags, ['-DQNeutral', '-DQCold', '-DQFixedDNA']):
            if enabled:
                args.append(flag)
        metadata = dict(tank=tank.name,seed=seed,basic=options.basic,trace=options.trace, control=options.control, neutral=options.neutral,
                        cold=options.no_transfer, fixed=options.no_mutation, fast=options.fast,
                        resumed=bool(previous), initial_births=int(previous.world[2]) if previous else 0,
                        initial_deaths=int(previous.world[3]) if previous else 0)
        (saved/'Run.json').write_text(json.dumps(metadata,indent=2), encoding='utf-8')
        if previous:
            args.append('-DQResume')
    print(EXE, profile, flush=True)
    status = subprocess.call(args, cwd=EXE.parent)
    if status == 0 and tank:
        commit(profile/'Saved', tank, previous)
    return status


if __name__ == '__main__':
    sys.exit(play())
