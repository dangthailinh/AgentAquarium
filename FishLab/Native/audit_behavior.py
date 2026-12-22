"""Audit fresh DQ5 --trace runs. Uses only Python's standard library."""
import argparse
from collections import defaultdict
import json
from math import hypot, sqrt
from pathlib import Path
from statistics import mean

from audit_selection import audit, check, checkpoint, rows, write_csv

TASKS = ('food', 'hunt', 'escape')
FEATURES = ('lateral', 'vertical', 'refuge', 'persistence', 'lead')


def read_trace(path):
    data = list(rows(path))
    check(data and data[0][0] == 'DQ5' and data[-1] == ('END', []), f'Incomplete {path}')
    world = data[0][1]
    n = int(world[1])
    check(len(data) == 3 + 2*n and data[n+1] == ('MOTION', []), f'Bad roster {path}')
    check(int(path.stem) == world[-1], f'Bad checkpoint ID {path}')
    motion = {}
    for key, values in data[n+2:-1]:
        check(len(values) == 46 and int(key) not in motion, f'Bad sample {key} in {path}')
        motion[int(key)] = values
    fish = []
    for name, values in data[1:n+1]:
        uid = int(values[24])
        check(len(values) == 99 and uid in motion, f'Bad fish {name} in {path}')
        fish.append((uid, values, motion.pop(uid)))
    return world, fish


def outcomes(tank, day, uid, fish, motion):
    # Match the measured displacement to the PREVIOUS command. The command
    # at motion[34:39] is a new, as yet unevaluated, exploration sample.
    group, action, target, partner, role = map(int, motion[2:7])
    check(group in (1, 2, 3) and action in (0, 1, 2), f'Bad action {uid}')
    check((not partner and role == 0) or
          (partner and partner != uid and target and group == 2 and role == (1 if uid < partner else 2)),
          f'Bad role {uid}')
    weights = motion[41:]
    check(all(abs(x) <= 1 for x in weights) and motion[39] != uid, f'Bad actor {uid}')
    return dict(tank=tank, day=day, uid=uid, species=int(fish[0]), depth=int(fish[28]),
                feedback=int(fish[62]), task=TASKS[group-1], action=action, target=target,
                partner=partner, role=role, teacher=int(motion[39]), trained=int(motion[40]),
                dy=motion[7], dz=motion[8], reward=motion[9], **dict(zip(FEATURES, weights)))


def check_change(previous, fish, motion):
    # Adjacent decisions let us check the exact policy that UE used. Intervening
    # decisions, mating overrides and new imitation in this row are confounders.
    if previous is None:
        return None
    old, command = previous
    if fish[65] != old[65]+1 or fish[62] != old[62]+1 or not motion[1]:
        return None
    if (command[13], command[14], command[10]) != (motion[2], motion[3], motion[39]):
        return None
    start = 66 + 5*(int(motion[2])-1)
    base = old[start:start+5]
    check(base == motion[41:], 'Executed policy differs from stored policy')
    if motion[10] and motion[13] == motion[2]:
        return None
    after = fish[start:start+5]
    if not motion[40]:
        check(after == base, 'Unexpected weight change on filtered feedback')
        return 'filtered'
    # All unclipped parameters in this step must follow a single signed
    # multiple of the exploration vector. The multiplier includes advantage.
    deltas = [(cmd-w, new-w) for cmd, w, new in zip(command[34:39], base, after)
              if abs(cmd) < .99999 and abs(new) < .99999]
    if len(deltas) < 2:
        return None
    x, y = max(deltas, key=lambda pair: abs(pair[0]))
    if abs(x) < .01 or abs(y) < 1e-5:
        return None
    check(all(abs(dy*x - dx*y) < 4e-6 for dx, dy in deltas), 'Gradient mismatch')
    return 'reinforced' if x*y > 0 else 'reversed'


def signatures(samples):
    # Continuous policies start at zero. Use a declared threshold on the
    # noise-free parameters and require repeated physical motion. This is
    # descriptive screening, not a test for statistical significance.
    bins = defaultdict(list)
    for sample in samples:
        if hypot(sample['dy'], sample['dz']) < 1:
            continue
        strong = [k for k in FEATURES[:4] if abs(sample[k]) >= .18]
        if len(strong) < 2:
            continue
        key = tuple(sample[k] for k in ('tank', 'uid', 'task', 'action'))
        signature = ' '.join(k + ('+' if sample[k] > 0 else '-') for k in strong)
        bins[key + (signature,)].append(sample)
    result = []
    for (tank, uid, task, action, signature), group in bins.items():
        first, last = group[0], group[-1]
        if len(group) < 3 or last['day'] - first['day'] < 2:
            continue
        averages = {k: round(mean(r[k] for r in group), 5)
                    for k in ('dy', 'dz', 'reward', *FEATURES)}
        result.append(dict(tank=tank, uid=uid, species=first['species'], depth=first['depth'],
                           task=task, action=action, signature=signature, n=len(group),
                           first=first['day'], last=last['day'],
                           positive=sum(r['reward'] > 0 for r in group),
                           taught=sum(r['teacher'] > 0 for r in group),
                           paired=sum(r['partner'] > 0 for r in group), **averages))
    return sorted(result, key=lambda r: (r['task'], -r['n'], r['uid']))


def analyze(folder):
    meta = json.loads((folder/'Run.json').read_text())
    check(meta['trace'] and not meta['control'], 'Use --trace in a new learning tank')
    info, _ = audit(folder)
    world, _ = checkpoint(folder)
    tank = info['tank']
    raw = list(map(int, world[28:31]))
    q = list(map(int, world[9:12]))
    replays = [0, int(world[31]), int(world[32])]
    direct = [n-r for n, r in zip(q, replays)]
    check(direct[1:] == raw[1:] and 0 <= direct[0] <= raw[0], 'Unbalanced log accounting')
    n, copied, trained, paired, kills = map(int, world[33:38])
    check(0 <= kills <= min(world[14], paired) and trained <= sum(direct), 'Invalid counters')
    if meta['basic']:
        check(raw == q and not any(world[31:40]), 'Advanced model in basic cohort')
    samples = []
    population = []
    seen = set()
    previous = {}
    for number in range(1, int(world[-1])+1):
        state, roster = read_trace(folder/'Trace'/f'{number}.txt')
        population.append(dict(tank=tank, day=state[0], alive=int(state[1]), born=int(state[2]),
                               dead=int(state[3]), depth=int(state[-7]), mutations=int(state[-5]),
                               Q=int(state[8]), caught=int(state[14]), escaped=int(state[15]),
                               copies=int(state[34]), paired=int(state[36]), oxygen=state[19],
                               plants=state[20], algae=state[21], plankton=state[22]))
        for uid, fish, motion in roster:
            if not motion[1]:
                continue
            key = (uid, int(fish[62]))
            if key in seen:
                continue
            seen.add(key)
            sample = outcomes(tank, state[0], uid, fish, motion)
            sample['verified_change'] = check_change(previous.get(uid), fish, motion)
            samples.append(sample)
        previous = {uid: (fish, motion) for uid, fish, motion in roster}
    check(state == world, 'Last trace and Reef disagree')
    check(sum(s['trained'] for s in samples) <= trained, 'Duplicate training samples')
    patterns = signatures(samples)
    summary = dict(tank=tank, seed=info['seed'], basic=meta['basic'], days=world[0],
                   alive=int(world[1]), born=int(world[2]), deaths=int(world[3]),
                   depth=int(world[-7]), mutations=int(world[-5]), transfers=int(world[5]),
                   meals=int(world[13]), catches=int(world[14]), escapes=int(world[15]))
    for name, counts in [('raw', raw), ('online', direct), ('replay', replays), ('Q', q)]:
        summary.update({name+'_'+task: count for task, count in zip(TASKS, counts)})
    summary.update(actor_updates=trained, tutor_copies=copied, paired=paired, after_pair=kills,
                   predictions=n, rmse=sqrt(world[38]/n) if n else None,
                   still=sqrt(world[39]/n) if n else None, samples=len(samples),
                   patterns=len(patterns), fish_with_patterns=len({r['uid'] for r in patterns}))
    for category in ('filtered', 'reinforced', 'reversed'):
        summary[category] = sum(s['verified_change'] == category for s in samples)
    return summary, population, samples, patterns


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('saved', type=Path, nargs='+')
    parser.add_argument('--out', type=Path, help='New output directory')
    args = parser.parse_args()
    results = defaultdict(list)
    for folder in args.saved:
        summary, population, samples, patterns = analyze(folder)
        print(json.dumps(summary))
        results['summary'].append(summary)
        results['timeline'].extend(population)
        results['feedback'].extend(samples)
        results['patterns'].extend(patterns)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        for name, records in results.items():
            if records:
                write_csv(args.out/(name+'.csv'), records)


if __name__ == '__main__':
    main()
