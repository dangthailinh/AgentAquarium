"""School AI for Drawquarium Demo 1.00.5, compiled directly into BP_Fish."""
import struct
from dataclasses import dataclass

from build_slow_swim import HERE, build
from fish_kismet import (
    ARRAY_LIBRARY, SELF, Expr, Function, byte, call, context, double, extend_fish,
    integer, obj, raw, scalar, trait, variable,
)

# Scratch state per actor. These fields have no Kismet readers/writers in stock
# BP_Fish on this hash. They are not part of the saved My Fish Info structure.
GOAL = variable(350)
BODY = variable(390)       # energy, stress, fear
INTEREST = variable(519)   # loneliness, boredom, curiosity
SOCIAL = variable(27)      # trust, confidence, leadership score
BOND = variable(28)
RIVALRY = variable(752)
BANK = variable(8)
LAST_UPDATE = variable(317)
INITIALIZED = variable(506)
GROUPED = variable(284)
SPEED = variable(611)
STATE = variable(363)
SEED = variable(619)
FRIEND = variable(525)
PARENT = variable(528)
HUNGER = variable(408)
VELOCITY = variable(293)
STARTLED = variable(446)
NORMAL = call(111, variable(529), byte(0))
AVOID = call(111, STATE, byte(1))
FREE = call(111, STATE, byte(0))
POSITION = call(68, member=True)
HEADING = call(65, member=True)
TIME = call(185, SELF)
MAGIC = -9382.0


def vec(x, y, z):
    return call(136, scalar(x), scalar(y), scalar(z))


def plus(a, b):
    return call(97, a, b)


def minus(a, b):
    return call(166, a, b)


def scale(v, factor):
    return call(139, v, call(104, scalar(factor)))


def unit(v):
    return call(141, v, raw(struct.pack('<Bf', 0x1e, .0001)))


def sin(angle):
    return call(107, angle)


def clamp(value, lo=0, hi=1):
    return call(116, value, double(lo), double(hi))


def above(value, limit):
    return call(125, value, scalar(limit))


def below(value, limit):
    return call(129, value, scalar(limit))


def either(a, b):
    return call(99, a, b)


def choose(condition, yes, no):
    return call(156, scalar(yes), scalar(no), condition)


def available():
    ready = call(98, NORMAL, call(98, variable(24), variable(259)))
    occupied = either(either(variable(440), variable(441)), either(variable(444), variable(581)))
    return call(98, ready, call(144, occupied))


def has_control():
    return call(98, available(), call(98, FREE, call(144, STARTLED)))


def reset_steering(fn):
    fn.assign(GROUPED, double(0))
    fn.assign(BANK, double(0))
    fn.assign(SPEED, double(2))


def initialize(fn, now, happy, social, cautious):
    fn.jump('init', unless=call(112, INITIALIZED, double(MAGIC)))
    fn.jump('ready')
    fn.label('init')
    fn.assign(INITIALIZED, double(MAGIC))
    fn.assign(BODY, vec(.68 + .27 * happy, 0, 0))
    fn.assign(INTEREST, vec(0, SEED * .4, .7 * (1 - cautious)))
    fn.assign(SOCIAL, vec(.28 * social, 1 - cautious, 0))
    fn.assign(BOND, double(0))
    fn.assign(RIVALRY, double(0))
    fn.assign(LAST_UPDATE, now - .16 * SEED)
    reset_steering(fn)
    fn.label('ready')


@dataclass
class Neighbours:
    count: Expr
    centre: Expr
    heading: Expr
    separation: Expr
    nearest: Expr
    leader: Expr
    leading: Expr
    companion: Expr
    friend_distance: Expr
    rival_distance: Expr


def sense(fn, pos, forward, score, species=None):
    # Iterate the game's actor list on decision ticks only. Read valid neighbours
    # in the same swimming mode, excluding self and any fish currently handled.
    fish = fn.local('array')
    other = fn.local('fish')
    fn.emit(call(80, SELF, obj(1), fish))
    length = fn.local('int')
    fn.assign(length, context(ARRAY_LIBRARY, call(92, fish, member=True), length))
    index = fn.cache(integer(0), 'int')
    count = fn.cache(double(0))
    nearest = fn.cache(double(2000))
    centre = fn.cache(vec(0, 0, 0), 'vector')
    heading = fn.cache(vec(0, 0, 0), 'vector')
    repel = fn.cache(vec(0, 0, 0), 'vector')
    best = fn.cache(score)
    leading = fn.cache(double(1))
    leader = fn.cache(pos, 'vector')
    buddy = fn.cache(pos, 'vector')
    friend_distance = fn.cache(double(2000))
    rival_distance = fn.cache(double(2000))
    location = fn.local('vector')
    direction = fn.local('vector')
    mood = fn.local('vector')

    fn.label('scan')
    fn.jump('scanned', unless=call(130, index, length))
    fn.emit(context(ARRAY_LIBRARY, call(90, fish, index, other, member=True)))
    fn.assign(index, call(96, index, integer(1)))
    fn.jump('scan', unless=call(187, other))
    fn.jump('scan', unless=call(144, call(115, SELF, other)))
    fn.jump('scan', unless=context(other, available()))
    fn.assign(location, context(other, POSITION, location))
    fn.assign(direction, context(other, HEADING, direction))
    delta = fn.cache(minus(pos, location), 'vector')
    # Compress depth for screen-space spacing, but retain a 3D escape direction.
    offset = fn.cache(call(139, delta, vec(.21, 1, 1.12)), 'vector')
    distance = fn.cache(call(169, offset, vec(0, 0, 0)))
    fn.assign(nearest, choose(below(distance, nearest), distance, nearest))
    fn.jump('spaced', unless=below(distance, 104))
    fn.assign(repel, plus(repel, scale(unit(offset), (104 - distance) * 3.45)))
    fn.label('spaced')

    # All neighbours require spacing. In a mixed aquarium only conspecifics
    # contribute to the school centroid, leader and heading.
    if species is not None:
        fn.jump('scan', unless=call(112, context(other, species), species))
    fn.assign(count, count + 1)
    fn.assign(centre, plus(centre, location))
    weight = fn.cache(clamp((260 - distance) / 155))
    fn.assign(heading, plus(heading, scale(direction, weight)))

    fn.assign(mood, context(other, SOCIAL, mood))
    _, _, rank = fn.components(mood)
    fn.jump('ranked', unless=above(rank, best))
    fn.assign(best, rank)
    fn.assign(leader, plus(location, scale(direction, 55)))
    fn.assign(leading, double(0))
    fn.label('ranked')

    is_buddy = either(call(115, FRIEND, other), call(115, PARENT, other))
    fn.jump('stranger', unless=is_buddy)
    fn.assign(buddy, location)
    fn.assign(friend_distance, distance)
    fn.jump('scan')
    fn.label('stranger')
    fn.assign(rival_distance, choose(below(distance, rival_distance), distance, rival_distance))
    fn.jump('scan')
    fn.label('scanned')

    divisor = fn.cache(double(1) / (count + 1))
    fn.assign(centre, scale(plus(centre, pos), divisor))
    fn.assign(heading, unit(plus(heading, scale(forward, .5))))
    return Neighbours(count, centre, heading, repel, nearest, leader, leading, buddy,
                      friend_distance, rival_distance)


def movement_goal(fn):
    # Keep the original goal for feeding, inspecting, avoidance and scripted movement.
    fn.jump('return', unless=call(112, INITIALIZED, double(MAGIC)))
    fn.jump('return', unless=call(98, above(GROUPED, 0), has_control()))
    fn.assign(variable(497, 64, 0, 0x48), GOAL)
    fn.label('return')


def movement(fn: Function, species=None):
    # Use the stock RInterpTo for banking. Replace only the zero look-at roll
    # input, keeping pitch, yaw, native acceleration and the tank clamp intact.
    script = fn.exports[114]
    start = fn.start + 5219
    roll = variable(89, 115, 2, 0).disk
    if script[start:start + len(roll)] != roll:
        raise ValueError('Unexpected MakeRotator roll operand')
    if species is None:
        fn.exports[114] = script[:start] + BANK.disk + script[start + len(roll):]

    fn.jump('other_type', unless=NORMAL)
    now = fn.cache(TIME)
    happy = fn.cache(clamp(trait(0)))
    social = fn.cache(clamp(trait(1)))
    cautious = fn.cache(clamp(trait(2)))
    initialize(fn, now, happy, social, cautious)
    fn.jump('release', unless=available())
    fn.jump('decision', unless=either(AVOID, STARTLED))
    fn.assign(BODY, call(139, BODY, vec(1, 0, 0)))
    fn.assign(BODY, plus(BODY, vec(0, .65 + .35 * cautious, 1)))
    frame_delta = fn.cache(clamp(call(84, SELF), 0, .25))
    fn.assign(SOCIAL, call(139, SOCIAL, vec(1 - .36 * frame_delta, 1 - .8 * frame_delta, 0)))
    fn.jump('release')
    fn.label('decision')
    fn.jump('release', unless=FREE)

    elapsed = fn.cache(now - LAST_UPDATE)
    fn.jump('return', unless=above(elapsed, .105 + .055 * SEED))
    dt = fn.cache(clamp(elapsed, .01, .25))
    fn.assign(LAST_UPDATE, now)
    pos = fn.cache(POSITION, 'vector')
    forward = fn.cache(HEADING, 'vector')
    energy, stress, fear = fn.components(BODY)
    lonely, bored, curious = fn.components(INTEREST)
    trust, confidence, score = fn.components(SOCIAL)
    n = sense(fn, pos, forward, score, species)

    def approach(state, target, rate):
        fn.assign(state, clamp(call(118, state, clamp(target), dt, scalar(rate))))

    crowd = fn.cache(clamp((65 - n.nearest) / 50))
    isolated = fn.cache(clamp((n.nearest - 115) / 190))
    hunger = fn.cache(clamp(HUNGER))
    effort = fn.cache(clamp(VELOCITY / 80))
    approach(fear, double(0), 1.25 - .64 * cautious)
    approach(stress, fear + .48 * crowd + .20 * hunger, .54 + happy * .38)
    approach(energy, 1 - .66 * effort - .28 * stress - .16 * hunger, .3)
    approach(lonely, isolated * (.3 + .7 * social), .65)
    approach(trust, (1 - stress) * (1 - isolated) * (.55 + .45 * social), .18)
    approach(confidence, .48 * (1 - cautious) + .26 * energy + .26 * trust - fear, .8)
    approach(bored, (1 - isolated) * (1 - stress) * (1 - effort * .5), .24)
    approach(curious, (bored * .53 + happy * .47) * confidence * (1 - hunger), .64)
    # Companionship depends on the game's actual friend/parent references.
    # An approaching third fish increases the urge to rejoin a nearby friend.
    familiar = fn.cache(clamp((225 - n.friend_distance) / 145))
    approach(BOND, familiar * social * (1 - fear), .32)
    approach(RIVALRY, BOND * clamp((112 - n.rival_distance) / 76), .9)
    fn.assign(score, .42 * confidence + .25 * happy + .18 * social + .15 * energy - .5 * stress)
    fn.assign(BODY, vec(energy, stress, fear))
    fn.assign(INTEREST, vec(lonely, bored, curious))
    fn.assign(SOCIAL, vec(trust, confidence, score))

    phase = fn.cache(SEED * 360)
    pulse = fn.cache(clamp(sin(now * (91 + 37 * SEED) + phase) * 1.2 + .28))
    tempo = fn.cache(.98 + .68 * energy + .24 * happy + 1.04 * pulse + .68 * lonely + .38 * fear)
    fn.assign(SPEED, clamp(tempo - .50 * stress - .32 * crowd, .80, 3.45))
    if species is None:
        fn.jump('alone', unless=above(n.count, 0))

    # Exploratory turns are phase-shifted per fish. Social fish stay closer,
    # while a confident loner may leave for several seconds and then regroup.
    wave = fn.cache(now * 10.4 + 14 * sin(now * 6.2))
    if species is not None:
        fn.assign(wave, wave + 137.5 * species)
    explore = fn.cache(curious * (1 - .75 * social) * (1 - lonely) *
                       clamp(2.4 * sin(now * 21 + phase) - .95))
    spread = fn.cache(39 + 44 * (1 - social) + 235 * explore)
    target = fn.cache(vec(-905 + 33 * sin(wave + phase),
                          265 * sin(wave) + spread * sin(phase + now * 8),
                          287 + 49 * sin(now * 17 + 36) + spread * .69 * sin(phase + now * 15)),
                      'vector')
    # Curious fish sample the current native wander destination before returning.
    scout = fn.cache(minus(variable(592), pos), 'vector')
    fn.assign(target, plus(target, scale(unit(scout), explore * 330)))
    pull = fn.cache(.25 + social * .42 + lonely + .86 * fear + .23 * trust)
    aim = fn.cache(scale(minus(target, pos), .72 + .48 * n.leading + explore), 'vector')
    fn.assign(aim, plus(aim, scale(minus(n.centre, pos), pull)))
    fn.assign(aim, plus(aim, scale(minus(n.leader, pos), .26 + .2 * social)))
    fn.assign(aim, plus(aim, scale(n.heading, 23 + 36 * social)))
    fn.assign(aim, plus(aim, scale(minus(n.companion, pos), BOND * .45 + RIVALRY * .65)))
    fn.assign(aim, plus(aim, n.separation))
    # Ease changes in course and apply stronger steering when crowded.
    previous = fn.cache(minus(GOAL, pos), 'vector')
    smoothing = fn.cache(choose(above(GROUPED, 0), clamp(1 - dt * (3.4 + 3 * crowd), 0, .83), 0))
    fn.assign(aim, plus(scale(previous, smoothing), scale(aim, 1 - smoothing)))
    x, y, z = fn.components(plus(pos, aim))
    fn.assign(GOAL, vec(clamp(x, -1030, -755), clamp(y, -384, 384), clamp(z, 155, 369)))
    fn.assign(GROUPED, double(1))
    fx, fy, _ = fn.components(forward)
    ax, ay, _ = fn.components(unit(aim))
    bank = fn.cache(clamp((fx * ay - fy * ax) * 16, -13, 13))
    fn.assign(BANK, call(118, BANK, bank, dt, double(4)))
    fn.jump('return')
    fn.label('alone')
    fn.assign(GROUPED, double(0))
    fn.label('other_type')
    fn.assign(BANK, double(0))
    fn.jump('return')
    fn.label('release')
    reset_steering(fn)
    fn.label('return')


def patch(package):
    return extend_fish(package, movement, movement_goal)


if __name__ == '__main__':
    build(patch, HERE / 'SchoolAI', 'SchoolAI', 'Drawquarium 27341318 - School AI')
