"""Native hunting decisions and paired BP_Fish poses on the Unreal game clock."""
import struct

from build_school import above, below, clamp, choose, either, vec, sin, TIME
from fish_kismet import ARRAY_LIBRARY, SELF, Expr, call, context, double, integer, join, raw, variable
from fish_state import (
    KIND, LIVE, HEALTH, ENERGY, MASS, ADULT, DANGER, LAST, NAME, MANAGER, LOST, HUNTED,
    FACE_TANK, FALSE, TRUE, ZERO, is_value, is_hunter, all_of, steer, set_other, add_other, read,
    ACTION, PRACTICE, SAFE_UNTIL, HUNTER_REWARD, CAPTURED, PERSONALITY,
)
from balance import catch_scale
from species import CHASE, DASH, AMBUSH, SUCTION
from zen import state, concat, string
import adaptation as motor

# Each side keeps the same start time, attack position, prey position and size.
# No persistent pointer to the other actor is needed after the claim.
(BITE, FED, STYLE, HX, HY, HZ, PX, PY, PZ, SIZE, POSE) = [state(i) for i in range(63,74)]
MATERIAL = variable(330)
SKIN = variable(524)
COLOR = Expr(struct.pack('<BII',0x21,277,0),13)
FACE_RIGHT = raw(struct.pack('<Bddd',0x22,0,-90,0))
ALL_FISH = variable(823,-7)
HIT = variable(183,85,0,0)


def eligible(days):
    return all_of(is_hunter(KIND), above(MASS,.75), below(ENERGY,80),
                  above(days,FED), above(HEALTH,10))


def flee_radius(kind):
    return choose(is_value(kind,AMBUSH),95,choose(is_value(kind,DASH),245,158))


def hunt(fn, days, dt, hiding, pos, distance, target, victim, keeper):
    fn.jump('noChase',unless=all_of(below(distance,530),call(187,victim)))
    x,y,z = fn.components(pos)
    tx,ty,tz = fn.components(target)
    dy = fn.cache(ty-y)
    side = fn.cache(choose(above(dy,0),1,-1))
    width = fn.cache(side*dy)
    dz = fn.cache(tz-z)
    ambush = is_value(KIND,AMBUSH)
    vacuum = is_value(KIND,SUCTION)
    dash = is_value(KIND,DASH)

    # Lurk under the fry, hold suction range, or make space for a level sprint.
    goal_y = fn.cache(choose(ambush,y+.45*dy,choose(vacuum,ty-side*96,
                      choose(dash,ty-side*202,ty))))
    goal_z = fn.cache(choose(ambush,clamp(tz-123,90,170),tz))
    # The species keeps its own strike geometry. Approach from either flank
    # or follow the original intercept route. All three face the same catch roll.
    flank = fn.cache(choose(is_value(ACTION,1),1,choose(is_value(ACTION,2),-1,0)))
    offset = fn.cache(flank*clamp((distance-76)/170)*(50+32*PERSONALITY))
    steer(fn,vec(tx+offset,goal_y-side*offset*.36,goal_z+offset*.58))
    fn.assign(DANGER,double(2))

    spring = all_of(ambush,below(z,227),above(dz,32),below(width,143),below(distance,240))
    pull = all_of(vacuum,below(distance,214),above(width,44))
    sprint = all_of(dash,above(width,106),below(distance,335),below(dz,49),above(dz,-49))
    chase = all_of(is_value(KIND,CHASE),below(distance,138))
    fn.jump('noChase',unless=either(either(spring,pull),either(sprint,chase)))
    # The vegetation, shelter and foam reduce the probability of a successful lock.
    chance = fn.cache(choose(ambush,1.25,choose(dash,1.10,choose(vacuum,.81,1.02))))
    shelter = fn.cache(choose(motor.ACTIVE,read(victim,motor.LOCAL_COVER),hiding))
    fn.jump('noChase',unless=below(call(149),clamp(dt*chance*(1-.84*shelter)*catch_scale(fn,victim,shelter))))
    fn.jump('soloCatch',unless=all_of(motor.ENABLED,above(motor.USED,0),above(motor.OUTCOME_PARTNER,0),
        call(112,motor.OUTCOME_TARGET,read(victim,motor.UID))))
    add_other(fn,keeper,motor.TEAM_KILLS,1)
    fn.label('soloCatch')
    fn.assign(BITE,TIME)
    fn.assign(HUNTER_REWARD,double(1))
    fn.assign(FED,days+11)
    fn.assign(ENERGY,double(100))
    fn.assign(DANGER,ZERO)
    for prop,value in [(STYLE,KIND),(HX,x),(HY,y),(HZ,z),(PX,tx),(PY,ty),(PZ,tz),(SIZE,ADULT*MASS)]:
        fn.assign(prop,value)
        set_other(fn,victim,prop,prop)
    # The actor loop runs on the game thread. Other hunters skip claimed fish.
    set_other(fn,victim,BITE,BITE)
    set_other(fn,victim,CAPTURED,double(1))
    fn.emit(call(253,FALSE,member=True))
    fn.emit(context(victim,call(253,FALSE,member=True)))
    fn.jump('end')


def pose(fn, t):
    # Use the exact Color parameter of the fish's own dynamic material.
    # Import each drawing once, on first use, and restore the original at rest.
    index = fn.cache(choose(below(t,.20),0,choose(below(t,.46),1,choose(below(t,1.17),2,
                     choose(below(t,1.39),3,choose(below(t,1.92),4,0))))))
    fn.jump('posed',unless=call(144,call(112,index,POSE)))
    fn.jump('posed',unless=call(187,MATERIAL))
    fn.assign(POSE,index)
    for number in range(5):
        next_pose = 'pose'+str(number+1)
        fn.jump(next_pose,unless=is_value(index,number))
        texture = SKIN
        if number:
            texture = variable(824,1,number)
            ready = 'readyTexture'+str(number)
            fn.jump(ready,unless=call(144,call(187,texture)))
            tag = call(259,NAME,integer(0),integer(4))
            path = fn.cache(concat(call(186),'fishtextures/',tag,f'-bite{number}.png'),'str')
            fn.emit(join(raw(b'\x5f'),texture,call(173,SELF,path)))
            fn.label(ready)
        fn.jump('posed',unless=call(187,texture))
        fn.emit(context(MATERIAL,call(200,COLOR,texture,member=True)))
        fn.jump('posed')
        fn.label(next_pose)
    fn.label('posed')


def ease(fn, value):
    a = fn.cache(clamp(value))
    return fn.cache(a*a*(3-2*a))


def move(fn, point, facing, size):
    fn.emit(call(70,point,FALSE,HIT,TRUE,member=True))
    fn.jump(facing+'Right',unless=above(PY,HY))
    fn.emit(call(72,FACE_TANK,TRUE,member=True))
    fn.jump(facing+'Turned')
    fn.label(facing+'Right')
    fn.emit(call(72,FACE_RIGHT,TRUE,member=True))
    fn.label(facing+'Turned')
    fn.emit(call(75,call(104,size),member=True))


def animate(fn, now):
    fn.jump('normalPose',unless=above(BITE,0))
    t = fn.cache(now-BITE)
    vacuum = is_value(STYLE,SUCTION)
    dash = is_value(STYLE,DASH)
    spring = is_value(STYLE,AMBUSH)
    side = fn.cache(choose(above(PY,HY),1,-1))
    # UE Y increases to camera left. The painted lips lie about 119 model
    # units ahead of the pivot. Both actors converge on this same point.
    lip = fn.cache(119*SIZE)
    contact_x = fn.cache(choose(vacuum,HX,PX))
    contact_y = fn.cache(choose(vacuum,HY+side*14,PY-side*lip))
    contact_z = fn.cache(choose(vacuum,HZ,PZ+7))
    fn.jump('caught',unless=is_hunter(KIND))
    pose(fn,t)
    start = fn.cache(choose(dash,.68,choose(spring,.56,choose(vacuum,.34,.20))))
    progress = ease(fn,(t-start)/(.99-start))
    windup = fn.cache(sin(180*clamp(t/.84)))
    back = fn.cache(choose(dash,52,choose(spring,10,choose(vacuum,5,16))))
    gulp = fn.cache(sin(180*clamp((t-1.15)/.82)))
    x = fn.cache(HX+(contact_x-HX)*progress)
    y = fn.cache(HY+(contact_y-HY)*progress-side*back*windup-side*8*gulp)
    z = fn.cache(HZ+(contact_z-HZ)*progress-choose(spring,26,3)*windup+11*gulp)
    move(fn,vec(x,y,z),'hunter',SIZE*(1+.15*gulp+.05*windup))
    fn.jump('end',unless=above(t,1.96))
    fn.assign(BITE,ZERO)
    fn.assign(LAST,now)
    fn.emit(call(253,TRUE,member=True))
    fn.jump('end')

    fn.label('caught')
    # Keep the actual fry struggling, then draw it past the teeth into the belly.
    fn.jump('digest',unless=below(t,1.29))
    pull = ease(fn,(t-choose(vacuum,.36,.74))/choose(vacuum,.63,.25))
    swallow = ease(fn,(t-.99)/.30)
    tail = fn.cache((1-pull)*sin(t*1170))
    x = fn.cache(PX+(contact_x-PX)*pull)
    y = fn.cache(PY+(contact_y+side*lip-PY)*pull-side*lip*swallow+side*6*tail)
    z = fn.cache(PZ+(contact_z-7-PZ)*pull+6*tail-4*swallow)
    move(fn,vec(x,y,z),'prey',ADULT*MASS*(1-swallow))
    fn.jump('end')
    fn.label('digest')
    # In the fixed-load protocol only, release the same fish after the bite.
    fn.jump('realCatch',unless=above(PRACTICE,0))
    fn.assign(BITE,ZERO)
    fn.assign(SAFE_UNTIL,now+4)
    fn.emit(call(253,TRUE,member=True))
    move(fn,vec(-900,clamp(0-PY,-335,335),clamp(PZ,100,360)),'released',ADULT*MASS)
    fn.assign(LAST,now-1)
    fn.jump('update')
    fn.label('realCatch')
    fn.emit(call(254,TRUE,member=True))
    fn.assign(LAST,now-1)
    fn.jump('update')
    fn.label('normalPose')


def retire(fn, keeper):
    # Kill Fish invokes the stock removal net. Swallowed fry are transient
    # hatchlings, so unregister them from the same manager array directly.
    fn.jump('alive',unless=all_of(above(BITE,0),below(KIND,CHASE)))
    fn.assign(LIVE,ZERO)
    add_other(fn,keeper,HUNTED,1)
    add_other(fn,keeper,LOST,1)
    item = fn.local('ref')
    fn.emit(join(raw(b'\x5f'),item,SELF))
    fn.emit(context(ARRAY_LIBRARY,call(93,context(MANAGER,ALL_FISH,ALL_FISH),item,member=True)))
    fn.emit(call(257,member=True))
    fn.jump('end')
    fn.label('alive')
