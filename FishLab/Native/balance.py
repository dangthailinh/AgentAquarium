"""Density-dependent feeding, nursery cover and recruitment for live aquaria."""
from build_school import above, below, choose, clamp, either
from fish_kismet import call
from fish_state import (
    AGE, ENERGY, FEMALE, INCUBATE, KIND, LIFESPAN, MASS, NESTS,
    ONE, PERIOD, TOTAL, ZERO, all_of, is_hunter, read, set_other,
)
from genetics import ACTIVE, DAM, SIRE, UID, STATE_COUNT as PROPERTY_COUNT
from zen import state

# Local census is recomputed on every decision, including the first after reload.
(ABUNDANCE, BROODS, FEMALE_WEIGHT, MALE_WEIGHT, SEX_AT_HATCH) = [
    state(PROPERTY_COUNT + i) for i in range(5)]
STATE_COUNT = PROPERTY_COUNT + 5
CAPACITY = 56
MATING_RANGE = 232


def start_census(fn):
    fn.jump('censusReady',unless=all_of(ACTIVE,above(KIND,0)))
    fn.assign(ABUNDANCE,ONE)
    fn.assign(BROODS,ZERO)
    weight = fn.cache(clamp(1-1.35*AGE/LIFESPAN,.01,1))
    fn.assign(FEMALE_WEIGHT,FEMALE*weight)
    fn.assign(MALE_WEIGHT,(1-FEMALE)*weight)
    fn.label('censusReady')


def count_neighbor(fn, other, species):
    fn.jump('differentSchool',unless=all_of(ACTIVE,call(112,KIND,species)))
    fn.assign(ABUNDANCE,ABUNDANCE+1)
    fn.assign(BROODS,BROODS+choose(above(read(other,INCUBATE),0),1,0))
    female = fn.cache(read(other,FEMALE))
    weight = fn.cache(clamp(1-1.35*read(other,AGE)/call(120,read(other,LIFESPAN),ONE),.01,1))
    fn.assign(FEMALE_WEIGHT,FEMALE_WEIGHT+female*weight)
    fn.assign(MALE_WEIGHT,MALE_WEIGHT+(1-female)*weight)
    fn.label('differentSchool')


def mate_score(fn, other, distance):
    # Prefer another partner within reach over a direct parent or offspring.
    # A lone pair can still breed. Keep the actual distance for steering.
    direct = either(call(112,SIRE,read(other,UID)),call(112,UID,read(other,DAM)))
    penalty = choose(all_of(ACTIVE,direct,below(distance,MATING_RANGE)),MATING_RANGE,0)
    outside = choose(all_of(ACTIVE,call(144,below(distance,MATING_RANGE))),2*MATING_RANGE,0)
    return fn.cache(distance+penalty+outside)


def assign_sex(fn, child):
    # Fictional sex allocation at hatching. Prefer the sex with less remaining
    # reproductive life. Break a tie randomly and never change an adult's sex.
    bias = fn.cache(MALE_WEIGHT-FEMALE_WEIGHT)
    tie = choose(above(call(149),.5),1,0)
    female = fn.cache(choose(above(bias,.05),1,choose(below(bias,-.05),0,tie)))
    set_other(fn,child,SEX_AT_HATCH,female+1)
    set_other(fn,child,FEMALE,female)


def food_source(fn, primary, algae, plankton, litter):
    # A small secondary resource buffers feeding gaps. Adult predators can
    # scavenge or filter between catches. The fallback tapers off as energy recovers.
    backup = fn.cache(.42*clamp(plankton/20)+.30*clamp(litter/18)+.28*clamp(algae/20))
    diet = fn.cache(call(120,primary,13.8*backup))
    hunter = all_of(is_hunter(KIND),above(MASS,.75))
    alternative = fn.cache(18.6*backup*clamp((96-ENERGY)/19,.28,1))
    return choose(ACTIVE,choose(hunter,alternative,diet),primary)


def catch_scale(fn, victim, hiding):
    # Scarce fry fit in available cover. More juveniles must forage outside
    # as their species grows. Local cover also affects the final strike roll.
    young = fn.cache(read(victim,FEMALE_WEIGHT)+read(victim,MALE_WEIGHT))
    competition = fn.cache(clamp((young-1.65)/2.3))
    open_water = fn.cache(clamp(1-2.2*hiding))
    exposure = fn.cache(.006+competition*(.21+.12*open_water))
    return choose(ACTIVE,exposure,1)


def space(fn, keeper):
    # Fast breeders cannot monopolize every opening. As space runs out,
    # allow sparse schools to nest first. Reserve slots for incubating eggs.
    occupied = fn.cache(read(keeper,TOTAL)+read(keeper,NESTS))
    count = fn.cache(FEMALE_WEIGHT+MALE_WEIGHT+BROODS)
    pressure = fn.cache(clamp((occupied-32)/24))
    limit = fn.cache(choose(is_hunter(KIND),2.56,2.87)-1.55*pressure)
    return all_of(below(occupied,CAPACITY),below(count,limit))


def recovery(fn, total):
    crowded = fn.cache(clamp((total-30)/26))
    common = fn.cache(clamp((ABUNDANCE-3)/3))
    return PERIOD*(.54+.30*common+.38*common*crowded)
