"""Compile individual, online temporal-difference learning into the native BP_Fish."""
from build_school import TIME, SEED, above, below, clamp, choose, either, vec, plus, scale, minus, unit, sin
from fish_kismet import call, double
from fish_state import (
    KIND, MASS, ENERGY, STRESS, MODE, PRACTICE, DANGER,
    ACTION, PREVIOUS, RANGE, PATCH_DISTANCE, UPDATES, PERSONALITY, FOOD_Y, FOOD_Z,
    FOOD_MEMORY, RISK_Y, RISK_Z, FEAR, LAST_MEAL, CAPTURED, ESCAPES, FINDS, SHOW_AI,
    LEARNED_MOVES, CHASE_STEPS, FLEE_STEPS, FOOD_STEPS, TRIAL_HITS, HUNTER_REWARD,
    PELLET, Q_START, TRUE, FALSE, ZERO, ONE, is_value, all_of, add_other, steer, read,
)
from zen import state, string, row as log_row, save, concat, digits
from genetics import PLASTIC, UID, ACTIVE
import adaptation as motor

# Six observations, three tactics each. Only this fish can write its Q values.
# 1/2 food far/near, 3/4 pursuit far/near, 5/6 threat far/near.
ROWS = [[state(Q_START + 3*r + a) for a in range(3)] for r in range(6)]
LEARN = is_value(MODE,2)
EXPERIMENT = above(MODE,0)


def initialize(fn):
    args = fn.cache(call(260),'str')
    def option(name):
        return call(175,args,string(name),TRUE,FALSE)
    fn.assign(MODE,choose(option('-DQLearn42'),2,choose(option('-DQControl42'),1,0)))
    fn.assign(PRACTICE,choose(all_of(EXPERIMENT,option('-DQPractice')),1,0))
    fn.assign(SHOW_AI,choose(EXPERIMENT,1,0))
    fn.assign(PERSONALITY,clamp(SEED))
    motor.configure(fn)


def patch_distance(fn, pos, days):
    # Local abundance peaks over the drawn algae, grass and substrate.
    # Plankton instead drifts across the middle of the water column.
    x,y,z = fn.components(pos)
    adult = above(MASS,.4)
    grazes = all_of(adult,is_value(KIND,1))
    plants = all_of(adult,is_value(KIND,5))
    detritus = all_of(adult,either(is_value(KIND,4),is_value(KIND,7)))
    ty = fn.cache(choose(grazes,301,choose(plants,-318,choose(detritus,119,265*sin(days*13)))))
    tz = fn.cache(choose(either(grazes,plants),114,choose(detritus,95,282+44*sin(days*19))))
    dist = fn.cache(call(169,pos,vec(-900,ty,tz)))
    return x,y,z,ty,tz,dist


def reward(fn, keeper, distance, threat, prey):
    # Credit follows the previous tactic, never the new decision. Actual food
    # intake, distance gained, successful contact and removal have separate terms.
    was_fleeing = above(PREVIOUS,4.5)
    was_hunting = all_of(above(PREVIOUS,2.5),below(PREVIOUS,4.5))
    escaped = all_of(was_fleeing,above(threat,2900),below(CAPTURED,.5),below(MASS,.56))
    fn.jump('noEscape',unless=escaped)
    add_other(fn,keeper,ESCAPES,1)
    fn.label('noEscape')
    fn.jump('noRelease',unless=all_of(above(PRACTICE,0),above(CAPTURED,0)))
    add_other(fn,keeper,TRIAL_HITS,1)
    fn.label('noRelease')
    food = fn.cache(clamp((PATCH_DISTANCE-distance)/75,-1,1)+LAST_MEAL*1.4-.12)
    pursuit = fn.cache(choose(below(prey,2900),clamp((RANGE-prey)/88,-1,1)-.18,-.18))
    escape = fn.cache(choose(escaped,3,clamp((threat-RANGE)/64,-1,1)-.25))
    score = fn.cache(choose(was_fleeing,escape,choose(was_hunting,pursuit,food))-.35*STRESS)
    fn.assign(score,choose(above(HUNTER_REWARD,0),6,choose(above(CAPTURED,0),-7,score)))
    fn.assign(HUNTER_REWARD,ZERO)
    fn.assign(CAPTURED,ZERO)
    return score


def combat_updates(fn, keeper):
    hunting = fn.cache(read(keeper,CHASE_STEPS)-read(keeper,motor.START_HUNT))
    escaping = fn.cache(read(keeper,FLEE_STEPS)-read(keeper,motor.START_ESCAPE))
    return hunting, escaping


def replay(fn, keeper, alpha):
    # One delayed replay per decision, only for an underrepresented class.
    # Use the original transition, recomputing the bootstrap from today's Q.
    fn.jump('noReplay',unless=all_of(motor.ENABLED,above(motor.R_GROUP,1),
            below(motor.R_USES,6),below(motor.TICKS-motor.R_AGE,14)))
    chase = is_value(motor.R_GROUP,2)
    hunting, escaping = combat_updates(fn,keeper)
    count = fn.cache(choose(chase,hunting,escaping))
    other = fn.cache(choose(chase,escaping,hunting))
    fn.jump('noReplay',unless=below(count+3,other*.95))
    best = fn.cache(ZERO)
    for i,(a,b,c) in enumerate(ROWS,1):
        fn.assign(best,choose(is_value(motor.R_STATE,i),call(120,a,call(120,b,c)),best))
    target = fn.cache(motor.R_SCORE+.82*best)
    for index,q in enumerate(v for values in ROWS for v in values):
        label = 'replaySlot'+str(index)
        fn.jump(label,unless=is_value(motor.R_SLOT,index))
        fn.assign(q,clamp(q+.45*alpha*(target-q),-38,38))
        fn.jump('countReplay')
        fn.label(label)
    fn.label('countReplay')
    fn.assign(motor.R_USES,motor.R_USES+1)
    fn.assign(UPDATES,UPDATES+1)
    add_other(fn,keeper,UPDATES,1)
    for counter,stats,condition in [(CHASE_STEPS,motor.RE_HUNT,chase),
                                    (FLEE_STEPS,motor.RE_ESCAPE,call(144,chase))]:
        add_other(fn,keeper,counter,choose(condition,1,0))
        add_other(fn,keeper,stats,choose(condition,1,0))
    fn.label('noReplay')


def learn(fn, keeper, observation, score, terminal, pos):
    # Resolve three current action values once. The generated switch avoids
    # adding dynamic arrays, pointer references or per-frame model allocations.
    values = [fn.cache(ZERO) for _ in range(3)]
    for index,row in enumerate(ROWS,1):
        label = 'observe'+str(index)
        fn.jump(label,unless=is_value(observation,index))
        for value,q in zip(values,row):
            fn.assign(value,q)
        fn.jump('observed')
        fn.label(label)
    fn.label('observed')
    best = fn.cache(call(120,values[0],call(120,values[1],values[2])))
    fn.jump('decide',unless=above(PREVIOUS,0))
    fn.assign(motor.TICKS,motor.TICKS+1)
    previous_group = fn.cache(motor.group(PREVIOUS))
    for i,counter in enumerate((motor.RAW_EAT,motor.RAW_HUNT,motor.RAW_ESCAPE),1):
        add_other(fn,keeper,counter,choose(is_value(previous_group,i),1,0))
    slot = fn.cache((PREVIOUS-1)*3+ACTION)
    target = fn.cache(choose(terminal,-7,score+.82*best))
    alpha = fn.cache(.24+.12*PLASTIC)
    replay(fn,keeper,alpha)
    # Keep first/terminal samples and every real combat event. Thin repeated
    # food transitions for both learners. A floor permits prey-only tanks.
    hunting, escaping = combat_updates(fn,keeper)
    seen = fn.cache(read(keeper,motor.RAW_EAT)-read(keeper,motor.START_RAW))
    budget = fn.cache(read(keeper,motor.START_FOOD)+8+.48*(hunting+escaping)+.009*seen)
    skip = all_of(motor.ENABLED,above(UPDATES,0),call(144,terminal),is_value(previous_group,1),
                  call(144,below(read(keeper,FOOD_STEPS),budget)))
    accepted = fn.cache(choose(skip,0,1))
    motor.credit(fn,keeper,score,pos,above(accepted,0))
    fn.jump('decide',unless=above(accepted,0))
    fn.jump('directUpdate',unless=all_of(motor.ENABLED,above(previous_group,1),call(144,terminal)))
    for field,value in [(motor.R_GROUP,previous_group),(motor.R_AGE,motor.TICKS),
                        (motor.R_STATE,observation),(motor.R_SLOT,slot),
                        (motor.R_SCORE,score),(motor.R_USES,ZERO)]:
        fn.assign(field,value)
    fn.label('directUpdate')
    old = fn.local()
    updated = fn.local()
    for i,q in enumerate(q for row in ROWS for q in row):
        label = 'credit'+str(i)
        fn.jump(label,unless=is_value(slot,i))
        fn.assign(old,q)
        fn.assign(q,clamp(q+alpha*(target-q),-38,38))
        fn.assign(updated,q)
        fn.jump('credited')
        fn.label(label)
    fn.jump('decide')
    fn.label('credited')
    # Record the first TD update for independent replay, including inherited priors.
    fn.jump('countUpdate',unless=all_of(ACTIVE,below(UPDATES,.5)))
    trace = log_row(fn,digits(UID),[slot,old,score,best,choose(terminal,1,0),target,alpha,updated])
    fn.emit(save(concat('Steps/',digits(UID),'.txt'),trace))
    fn.label('countUpdate')
    fn.assign(UPDATES,UPDATES+1)
    add_other(fn,keeper,UPDATES,1)
    for prop,low,high in [(FOOD_STEPS,0,3),(CHASE_STEPS,2,5),(FLEE_STEPS,4,7)]:
        add_other(fn,keeper,prop,choose(all_of(above(PREVIOUS,low),below(PREVIOUS,high)),1,0))
    fn.label('decide')
    # Greedy selection uses the same snapshot as the bootstrap target.
    greedy = fn.cache(choose(call(112,best,values[0]),0,choose(call(112,best,values[1]),1,2)))
    epsilon = fn.cache(.055+double(.26)/(1+UPDATES/15)+.06*PERSONALITY)
    fn.assign(ACTION,greedy)
    clock = fn.cache(choose(motor.ENABLED,motor.TICKS,UPDATES))
    # Per-fish exploration should not consume the game's catch or birth RNG.
    # Two phase sequences depend only on this individual's seed and step.
    explore = fn.cache(sin(35791*sin(clock*71.319+PERSONALITY*733)))
    draw = fn.cache(sin(41927*sin(clock*131.71+PERSONALITY*1817+46)))
    # For a uniform phase the p-quantile of its sine is sin(180p - 90).
    fn.jump('exploit',unless=below(explore,sin(180*epsilon-90)))
    fn.assign(ACTION,choose(below(draw,-.5),0,choose(below(draw,.5),1,2)))
    fn.jump('chosen')
    fn.label('exploit')
    # Count only departures from instinct chosen by learned values, not exploration.
    add_other(fn,keeper,LEARNED_MOVES,choose(all_of(above(greedy,0),call(144,terminal)),1,0))
    fn.label('chosen')


def decide(fn, keeper, pos, patch, threat, strike, prey, pursuing, terminal):
    _,y,z,ty,tz,distance = patch
    danger = below(threat,2900)
    observation = fn.cache(choose(danger,choose(below(threat,98),6,5),
                           choose(pursuing,choose(below(prey,155),4,3),
                                  choose(below(distance,128),2,1))))
    fn.jump('classicPolicy',unless=EXPERIMENT)
    # Cache before reward clears the event. A released fry starts a new episode.
    ending = fn.cache(choose(either(terminal,above(CAPTURED,0)),1,0))
    score = reward(fn,keeper,distance,threat,prey)
    fn.jump('fixedPolicy',unless=LEARN)
    learn(fn,keeper,observation,score,above(ending,0),pos)
    fn.assign(FEAR,FEAR*.89)
    fn.assign(FOOD_MEMORY,FOOD_MEMORY*.972)
    fn.jump('rememberRisk',unless=above(LAST_MEAL,0))
    fn.assign(FOOD_Y,y)
    fn.assign(FOOD_Z,z)
    fn.assign(FOOD_MEMORY,ONE)
    fn.label('rememberRisk')
    fn.jump('fixedPolicy',unless=danger)
    _,sy,sz = fn.components(strike)
    fn.assign(RISK_Y,sy)
    fn.assign(RISK_Z,sz)
    fn.assign(FEAR,ONE)
    fn.label('fixedPolicy')
    fn.assign(PREVIOUS,observation)
    fn.assign(RANGE,choose(danger,threat,prey))
    fn.assign(PATCH_DISTANCE,distance)
    fn.jump('classicPolicy',unless=below(observation,3))
    # Forage by following a gradient, revisiting a rewarding position, or
    # going around a remembered danger zone. The fixed policy tracks the patch.
    revisit = all_of(is_value(ACTION,1),above(FOOD_MEMORY,.22))
    avoid = is_value(ACTION,2)
    turn = fn.cache(choose(above(y,RISK_Y),1,-1))
    detour = fn.cache(choose(avoid,turn*(74+90*FEAR),0))
    # Spread out along the edge of a patch. Satiated fish patrol a wider area.
    radius = fn.cache(choose(above(ENERGY,97),138,68))
    phase = fn.cache(360*PERSONALITY+TIME*13)
    gy = fn.cache(choose(revisit,FOOD_Y,ty)+detour+radius*sin(phase))
    gz = fn.cache(choose(revisit,FOOD_Z,tz)+choose(avoid,choose(above(z,RISK_Z),65,-65),0)
                  +.57*radius*sin(phase+90))
    fn.assign(DANGER,double(.35))
    steer(fn,vec(-900,gy,gz))
    fn.label('classicPolicy')
    fn.jump('notThreatened',unless=danger)
    fn.assign(DANGER,ONE)
    away = fn.cache(plus(pos,scale(unit(minus(pos,strike)),150)),'vector')
    ax,ay,az = fn.components(away)
    # Break upward, dive toward cover, or use the direct escape vector.
    steer(fn,vec(ax,choose(is_value(ACTION,2),ay*.55-143,ay),
                 choose(is_value(ACTION,1),z+161,choose(is_value(ACTION,2),96,az))))
    fn.label('notThreatened')


def intake(fn, keeper, patch, ration):
    _,_,_,_,_,distance = patch
    fn.assign(LAST_MEAL,ZERO)
    fn.jump('standardRation',unless=EXPERIMENT)
    local = fn.cache(clamp(1-distance/330))
    fn.assign(ration,ration*(.56+.44*local))
    meal = all_of(below(distance,113),above(ration,.55),above(TIME,PELLET))
    fn.jump('standardRation',unless=meal)
    fn.assign(PELLET,TIME+2.5)
    fn.assign(LAST_MEAL,ONE)
    add_other(fn,keeper,FINDS,1)
    fn.label('standardRation')
