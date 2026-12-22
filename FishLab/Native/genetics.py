"""Diploid, unlinked loci compiled into BP_Fish. All traits are dimensionless."""
from build_school import above, below, choose, clamp
from fish_kismet import call, integer
from fish_state import (
    KIND, MODE, NAME, ONE, PRACTICE, Q_START, TRUE, FALSE, ZERO, all_of,
    has, read, set_other, add_other,
)
from zen import concat, state, string

LOCI = ('growth', 'thermal', 'oxygen', 'thrust', 'vigilance', 'plasticity')
MUTATION_RATE = .04
MODULUS = 2147483647
MAX_SEED = 20000
START = Q_START + 18  # Follow the six Q states with three actions each.
# Numeric IDs are unique within a tank. Keep a frozen copy of the father's
# chromosomes while the mother broods, even if he subsequently dies.
(UID, DAM, SIRE, MUTATIONS, MATE_ID, MATE_DEPTH, DEPTH, CONCEIVED, SEED,
 TOTAL_MUTATIONS, NEUTRAL, COLD, FIXED, FAST) = [state(START+i) for i in range(14)]
DNA = [state(START+14+i) for i in range(2*len(LOCI))]
PATERNAL = [state(START+14+len(DNA)+i) for i in range(len(DNA))]
STATE_COUNT = START + 14 + 2*len(DNA)
RECORD = [UID, DAM, SIRE, MUTATIONS, DEPTH, *DNA, MATE_ID, MATE_DEPTH, CONCEIVED, *PATERNAL]
SETTINGS = [DEPTH, SEED, TOTAL_MUTATIONS, NEUTRAL, COLD, FIXED]
ACTIVE = all_of(above(MODE,0), below(PRACTICE,.5))


def phenotype(index):
    a,b = DNA[2*index:2*index+2]
    return (a+b)*.5*(1-NEUTRAL)


GROW, WARM, EFFICIENT, THRUST, ALERT, PLASTIC = map(phenotype, range(len(LOCI)))


def configure(fn):
    args = fn.cache(call(260),'str')
    for field,flag in [(NEUTRAL,'-DQNeutral'),(COLD,'-DQCold'),(FIXED,'-DQFixedDNA'),(FAST,'-DQFast')]:
        fn.assign(field,choose(call(175,args,string(flag),TRUE,FALSE),1,0))
    # Shared seed written by the launcher. Never consume the game's ecological RNG.
    payload = fn.local('str')
    fn.assign(SEED,ONE)
    fn.jump('seedReady',unless=call(262,concat(call(186),'Seed.txt'),payload))
    fn.assign(SEED,clamp(call(255,payload),1,MAX_SEED))
    fn.label('seedReady')


def stream(fn, uid):
    # Park-Miller 48271. Products fit exactly in a double and the quotient fits int32.
    # Permute serials modulo 100000 so adjacent births do not get constant
    # inter-sibling offsets. x+10*x*x is bijective modulo powers of 2 and 5.
    mix = fn.cache(uid+10*uid*uid)
    key = fn.cache(mix-call(265,call(121,mix/100000))*100000)
    current = fn.cache(SEED*100000+key)
    product = fn.local()

    def draw():
        fn.assign(product,current*48271)
        quotient = call(265,call(121,product/MODULUS))
        fn.assign(current,product-quotient*MODULUS)
        return fn.cache(current/MODULUS)

    for _ in range(4):
        draw()
    return draw


def founder(fn):
    fn.jump('dnaReady',unless=all_of(ACTIVE,above(KIND,0),below(UID,.5)))
    serial = fn.cache(call(255,call(259,NAME,integer(5),integer(5))))
    fn.assign(UID,choose(above(serial,9999),serial,KIND*100+serial))
    # The 20 starter fry have letter suffixes A..T and no known parents.
    fn.jump('founderGenes',unless=has('-g101'))
    for i in range(20):
        fn.assign(UID,choose(has('-g101'+chr(65+i)),2001+i,UID))
    fn.label('founderGenes')
    draw = stream(fn,UID)
    for allele in DNA:
        fn.assign(allele,draw()*1.6-.8)
    fn.label('dnaReady')


def conceive(fn, father, days):
    fn.jump('paired',unless=ACTIVE)
    fn.assign(MATE_ID,read(father,UID))
    fn.assign(MATE_DEPTH,read(father,DEPTH))
    fn.assign(CONCEIVED,days)
    for target,allele in zip(PATERNAL,DNA):
        fn.assign(target,read(father,allele))
    fn.label('paired')


def inherit(fn, child, keeper, code):
    # A pending egg imported from DQ3 has no recorded sire. Treat it as a new
    # genetic founder rather than assigning a different male at hatching.
    uid = fn.cache(call(255,call(259,code,integer(5),integer(5))))
    set_other(fn,child,UID,uid)
    draw = stream(fn,uid)
    fn.jump('twoParents',unless=below(MATE_ID,.5))
    for allele in DNA:
        set_other(fn,child,allele,draw()*1.6-.8)
    fn.jump('genesDone')
    fn.label('twoParents')
    set_other(fn,child,DAM,UID)
    set_other(fn,child,SIRE,MATE_ID)
    depth = fn.cache(call(120,DEPTH,MATE_DEPTH)+1)
    set_other(fn,child,DEPTH,depth)
    set_other(fn,keeper,DEPTH,call(120,depth,read(keeper,DEPTH)))
    changes = fn.cache(ZERO)
    for i,allele in enumerate(DNA):
        source = PATERNAL if i%2 else DNA
        start = i-i%2
        value = fn.cache(choose(below(draw(),.5),source[start],source[start+1]))
        event = fn.cache(choose(below(draw(),MUTATION_RATE),1-FIXED,0))
        sign = choose(below(draw(),.5),-1,1)
        step = sign*(.04+.18*draw())
        # Reverse an outward step at the boundary, so each event changes the allele.
        candidate = fn.cache(value+step)
        inside = all_of(above(candidate,-1),below(candidate,1))
        delta = choose(inside,step,0-step)
        set_other(fn,child,allele,value+event*delta)
        fn.assign(changes,changes+event)
    set_other(fn,child,MUTATIONS,changes)
    add_other(fn,keeper,TOTAL_MUTATIONS,changes)
    fn.label('genesDone')
