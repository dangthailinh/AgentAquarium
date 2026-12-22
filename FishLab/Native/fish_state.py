"""Shared BP_Fish properties and Kismet operations for the aquarium and hunts."""
import struct

from build_school import above
from fish_kismet import Function, raw, join, call, context, double, descriptor, variable
from zen import state, member, string, flag

# All state is actor-local. Only the shopkeeper owns the shared water and economy.
(KIND, INIT, LAST, AGE, MASS, ENERGY, HEALTH, ACCLIMATE, FEMALE, REST, INCUBATE,
 GENERATION, RATE, OXYGEN, TEMP, PLANTS, ALGAE, PLANKTON, MULM, SILT, SHELTER,
 COINS, PICK, PAGE, PUMP, LABELS, TOTAL, BORN, LOST, NESTS, BIOMASS, HUNTED,
 OPTIMUM, TOLERANCE, NEED_O2, MATURITY, GROWTH, PERIOD, HATCH, LIFESPAN,
 ADULT, DEPTH, DANGER, LIVE, BROOD, CONTROLS, PRICE, SEL_COUNT,
 NUTRIENT, LAST_BUY, PLANT_EATERS, CLEANERS, GRAZERS, FILTERS, BUILDERS,
 DIGGERS, FOAM, ADJUST, STRESS, AIM_X, AIM_Y, AIM_Z, PURCHASES) = [state(i) for i in range(63)]
# Fields 63..73 are the synchronized bite poses in hunt.py.
(MODE, PRACTICE, ACTION, PREVIOUS, RANGE, PATCH_DISTANCE, UPDATES, PERSONALITY,
 FOOD_Y, FOOD_Z, FOOD_MEMORY, RISK_Y, RISK_Z, FEAR, LAST_MEAL, CAPTURED,
 ESCAPES, FINDS, LEARNERS, SHOW_AI, LEARNED_MOVES, CHASE_STEPS, FLEE_STEPS,
 FOOD_STEPS, SAFE_UNTIL, TRIAL_HITS, HUNTER_REWARD, PELLET) = [state(i) for i in range(74,102)]
Q_START = 102
MANAGER = variable(503)
INFO = variable(523)
NAME = member(368)
IN_TANK = context(MANAGER, variable(822,-7))
TRUE = flag(True)
FALSE = flag(False)
ZERO = double(0)
ONE = double(1)
HABITAT = -1
MAX_FISH = 42
DAY_SECONDS = 8
# EX_RotationConst stores pitch, yaw and roll as doubles in this UE5 build.
FACE_TANK = raw(struct.pack('<Bddd',0x22,0,90,0))
Function.templates['ref'] = (26,467,51,63)


def is_value(value, number):
    return call(112,value,double(number))


def all_of(*conditions):
    result = conditions[0]
    for other in conditions[1:]:
        result = call(98,result,other)
    return result


def has(text):
    return call(175,NAME,string(text),TRUE,FALSE)


def read(actor, prop):
    return context(actor,prop)


def set_other(fn, actor, prop, value):
    fn.emit(join(raw(b'\x0f'),descriptor(prop),context(actor,prop,prop),value))


def add_other(fn, actor, prop, amount):
    set_other(fn,actor,prop,read(actor,prop)+amount)


def is_hunter(kind):
    return above(kind,7.5)


def steer(fn, target):
    for coord, value in zip((AIM_X,AIM_Y,AIM_Z),fn.components(target)):
        fn.assign(coord,value)
