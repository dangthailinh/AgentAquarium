"""Replay the genetic draws and the first Q updates from a fresh DQ4 or DQ5 experiment."""
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean

LOCI = ('growth', 'thermal', 'oxygen', 'thrust', 'vigilance', 'plasticity')


def check(ok, message):
    if not ok:
        raise ValueError(message)


def close(values, expected, label):
    # Conv_DoubleToString writes six decimals. Inputs and outputs were rounded.
    check(len(values) == len(expected) and all(abs(x-y) <= 2e-6 for x,y in zip(values,expected)),
          f'{label}: {values} versus {expected}')


def rows(path):
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        name,*numbers = line.split('|')
        values = list(map(float,numbers))
        check(all(math.isfinite(x) for x in values),f'{path} nonfinite')
        yield name,values


def draws(seed, uid):
    value = seed*100000 + (uid+10*uid**2)%100000
    for i in range(52):
        value = value*48271 % 2147483647
        if i >= 4:
            yield value/2147483647


def meiosis(seed, uid, parents, fixed):
    stream = draws(seed,uid)
    inherited = []
    mutated = 0
    for i in range(12):
        parent = parents[i%2]
        allele = parent[2*(i//2)+int(next(stream)>=.5)]
        probability = next(stream)
        sign = -1 if next(stream)<.5 else 1
        step = sign*(.04+.18*next(stream))
        if probability<.04 and not fixed:
            allele += step if -1 < allele+step < 1 else -step
            mutated += 1
        inherited.append(allele)
    return inherited,mutated


def traits(dna):
    return [(dna[i]+dna[i+1])/2 for i in range(0,12,2)]


def checkpoint(saved):
    valid = []
    for path in saved.glob('Reef-*.txt'):
        data = list(rows(path))
        if not data or data[0][0] not in ('DQ4','DQ5') or data[-1]!=('END',[]):
            continue
        world = data[0][1]
        roster = data[1:-1]
        nw,nf = (35,74) if data[0][0]=='DQ4' else (47,99)
        check(len(world)==nw and len(roster)==world[1] and all(len(v)==nf for _,v in roster),
              f'{path} schema or population')
        valid.append((world,roster))
    check(valid,f'{saved} needs a complete Reef snapshot')
    return max(valid,key=lambda pair:pair[0][-1])


def check_transfer(path, expected_mother, expected_child, enabled):
    (mother,prior),(child,record) = rows(path)
    check((mother,child)==(expected_mother,expected_child),f'{path} family mismatch')
    received = int(enabled and prior[3]>0)
    close(record[:4],[prior[1]+1,prior[2]+1,0,received],path)
    expected = [v*factor*received for v,factor in zip(prior[4:],[1,1,.35,1,1,.35]+[.4]*18)]
    check(len(expected)==24,f'{path} missing values')
    close(record[4:],expected,path)
    return received,record[-18:]


def check_learning(path, uid, prior, plasticity):
    (key,values), = rows(path)
    slot,old,reward,best,terminal,target,alpha,updated = values
    check(int(key)==uid and slot.is_integer() and 0<=slot<18 and terminal in (0,1),path)
    expected = -7 if terminal else reward+.82*best
    close([old,target,alpha],[prior[int(slot)],expected,.24+.12*plasticity],path)
    close([updated],[min(38,max(-38,old+(.24+.12*plasticity)*(target-old)))],path)


def audit(saved):
    meta = json.loads((saved/'Run.json').read_text())
    check(not meta['resumed'],'Use a fresh tank for a complete founder cohort')
    world,roster = checkpoint(saved)
    age,live,born,lost,bought,transfers = world[:6]
    depth,seed,total_changes,neutral,cold,fixed = map(int,world[-7:-1])
    check([seed,neutral,cold,fixed]==[meta[k] for k in ('seed','neutral','cold','fixed')], 'settings')
    check(live==42+born-lost and bought==0,'Expected a closed population')
    check(world[8]==sum(world[9:12]),'Q counters')
    living = {int(v[24]):(name,v) for name,v in roster}
    check(len(living)==live and len(set(name for name,_ in roster))==live,'Duplicate ID')
    entries = {}
    for path in (saved/'Entries').glob('*.txt'):
        (name,values), = rows(path)
        uid = int(values[0])
        if uid>=10000+born:
            continue  # events after the last complete save
        check(len(values)==18 and int(path.stem)==uid and uid not in entries, path)
        check(all(-1<=x<=1 for x in values[6:]),path)
        entries[uid] = name,values
        if uid<10000:
            stream = draws(seed,uid)
            close(values[6:],[next(stream)*1.6-.8 for _ in range(12)],path)
    check(len(entries)==42+born,'Missing entries')
    offspring = Counter()
    changes = received = steps = 0
    individuals = []
    for uid,(name,entry) in sorted(entries.items()):
        _,kind,female,generation,level,initial_age,*dna = entry
        prior = [0.]*18
        dam = sire = mutations = transfer = day = 0
        if uid>=10000:
            file = f'{uid-9999}.txt'
            path = saved/'Pedigree'/file
            (mother,p),(child,c) = rows(path)
            day,conceived,species,dam,sire,mdepth,fdepth = p[:7]
            dam,sire = int(dam),int(sire)
            check(0<=conceived<=day<=age+1e-6 and species==kind and child==name,path)
            check(0<dam<uid and 0<sire<uid and entries[dam][0]==mother,path)
            parents = []
            for index,(parent,sex,d) in enumerate([(dam,1,mdepth),(sire,0,fdepth)]):
                _,record = entries[parent]
                check(record[1:3]==[kind,sex] and record[4]==d,path)
                close(p[7+12*index:19+12*index],record[6:],path)
                parents.append(record[6:])
                offspring[parent] += 1
            expected,mutations = meiosis(seed,uid,parents,fixed)
            close(c,[uid,dam,sire,max(mdepth,fdepth)+1,mutations,*expected],path)
            close([level,*dna],[c[3],*c[5:]],path)
            changes += mutations
            transfer,prior = check_transfer(saved/'Births'/file,mother,name,not meta['control'] and not cold)
            received += transfer
        died = cause = ''
        if uid in living:
            key,values = living[uid]
            check(key==name and values[3]==transfer and values[10]==female,name)
            close(values[24:41],[uid,dam,sire,mutations,level,*dna],name)
            updates = values[4]
        else:
            (key,death), = rows(saved/'Deaths'/f'{uid}.txt')
            check(key==name and death[0]==uid and death[1]<=age+1e-6,name)
            died,cause,updates = death[1],int(death[3]),death[6]
            close(death[7:],dna,name)
        z = traits(dna)
        if updates:
            check(not meta['control'],f'{name} unexpected Q updates')
            check_learning(saved/'Steps'/f'{uid}.txt',uid,prior,0 if neutral else z[-1])
            steps += 1
        individuals.append(dict(uid=uid,name=name,species=int(kind),female=int(female),
            F=int(generation),depth=int(level),dam=dam,sire=sire,mutations=mutations,
            transferred=transfer,entry_day=day,initial_age=initial_age,death_day=died,
            cause=cause,updates=int(updates),**dict(zip(LOCI,z))))
    for fish in individuals:
        fish['offspring'] = offspring[fish['uid']]
    parents = {f['uid']:(f['dam'],f['sire']) for f in individuals}
    direct_pairs = 0
    for fish in individuals:
        if fish['sire']:
            dam,sire = parents[fish['uid']]
            if dam in parents[sire] or sire in parents[dam]:
                direct_pairs += 1
    observed_depth = max(f['depth'] for f in individuals)
    check((changes,received,observed_depth)==(total_changes,transfers,depth),'Genetic counters')
    check(sum(f['updates'] for f in individuals)==world[8],'Missing individual updates')
    check(sum(f['cause']==1 for f in individuals)==world[14],'Predation counters')
    result = dict(tank=meta['tank'],seed=seed,day=age,live=int(live),born=int(born),dead=int(lost),
        F=int(world[6]),depth=depth,mutations=changes,transfers=received,updates=int(world[8]),
        first_updates=steps,hunts=int(world[14]),species=len({r[0] for _,r in roster}),
        direct_pair_births=direct_pairs)
    # Within-species reproductive selection differential on the 42 initial fish.
    # Weight each species by the number of recorded founder parent contributions.
    founders = individuals[:42]
    total = sum(f['offspring'] for f in founders)
    for locus in LOCI:
        center = {k:mean(f[locus] for f in founders if f['species']==k) for k in range(1,12)}
        shift = sum(f['offspring']*(f[locus]-center[f['species']]) for f in founders)
        result['S_'+locus] = round(shift/total,6) if total else None
    return result,individuals


def write_csv(path, records):
    with path.open('w',encoding='utf-8-sig',newline='') as output:
        writer = csv.DictWriter(output,fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('saved',type=Path,nargs='+',help='Trial-.../Saved or extracted experiment folders')
    parser.add_argument('--out',type=Path,help='New folder for population and individual CSV files')
    args = parser.parse_args()
    results = []
    fish = []
    for folder in args.saved:
        summary,records = audit(folder)
        print(json.dumps(summary))
        folder = folder.resolve()
        run = folder.parent.name if folder.name=='Saved' else folder.name
        results.append(dict(run=run,**summary))
        fish.extend(dict(run=run,tank=summary['tank'],**r) for r in records)
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        write_csv(args.out/'populations.csv',results)
        write_csv(args.out/'individuals.csv',fish)
