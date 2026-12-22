"""Online motor policies, demonstrations, motion forecasts and pursuit signals in BP_Fish."""
from build_school import TIME, above, below, choose, clamp, either, sin
from fish_kismet import call, double, join, raw
from fish_state import (
    ACTION, AIM_Y, AIM_Z, BROOD, DANGER, FALSE, KIND, LAST, MODE, ONE, PERSONALITY,
    PREVIOUS, TRUE, ZERO, add_other, all_of, is_hunter, is_value, read, set_other,
)
from genetics import ACTIVE, PLASTIC, UID
from balance import STATE_COUNT as START
from zen import state, string

# No UObject references survive a decision. Actor-local indices follow the DNA fields.
(ADVANCED, TRACE, TICKS, APPLIED, GROUP, OPPONENT, PARTNER, ROLE, TRIAL,
 LAST_Y, LAST_Z, VEL_Y, VEL_Z, PRED_Y, PRED_Z, SEEN, GAIN, PRED_N, ERROR,
 BASE_ERROR, ADOPTIONS, TEACHER, DEMO_TIME, DEMO_GROUP, DEMO_SCORE, OUTCOME_TUTOR,
 BIAS_Y, BIAS_Z, PREV_BIAS, MOTOR_N, LAST_RETURN, ACTOR_STEPS, LOCAL_COVER,
 CURRENT, REFUGE_Y, CUE_Y, CUE_Z, BONUS, EXEC_Y, EXEC_Z, ORIGIN_Y, ORIGIN_Z,
 MOVED_Y, MOVED_Z, USED, OUTCOME_GROUP, OUTCOME_ROLE, OUTCOME_TARGET, OUTCOME_PARTNER,
 LOCAL_TEMP, LOCAL_O2, DEMO_STEP, LAST_DEMO, MARK, MARK_TIME, JOINT,
 RAW_EAT, RAW_HUNT, RAW_ESCAPE, RE_HUNT, RE_ESCAPE, MODEL_STEPS, COPIES,
 TACTICS, PAIRS, TEAM_KILLS, SCHOOL_ERROR, STILL_ERROR, READY, R_SLOT, R_SCORE,
 R_STATE, R_AGE, R_USES, R_GROUP, OLD_SCORE, LAST_ACTION, TRAIN,
 OFFSET_Y, OFFSET_Z, COV, POWER, ACTION_CLOCK) = [state(START+i) for i in range(83)]
PARAMS = 5
POLICY = [[state(START+83+j*PARAMS+i) for i in range(PARAMS)] for j in range(3)]
NOISE = [state(START+98+i) for i in range(PARAMS)]
COMMAND = [state(START+103+i) for i in range(PARAMS)]
EXAMPLE = [state(START+108+i) for i in range(PARAMS)]
APPLIED_WEIGHTS = [state(START+113+i) for i in range(PARAMS)]
PREVIOUS_WEIGHTS = [state(START+118+i) for i in range(PARAMS)]
# Session offsets keep historical DQ3/DQ4 exposure from starving new training.
START_FOOD, START_HUNT, START_ESCAPE, START_RAW = [state(START+123+i) for i in range(4)]
STATE_COUNT = START+127
WORLD = [RAW_EAT,RAW_HUNT,RAW_ESCAPE,RE_HUNT,RE_ESCAPE,MODEL_STEPS,COPIES,
         TACTICS,PAIRS,TEAM_KILLS,SCHOOL_ERROR,STILL_ERROR]
MEMORY = [TICKS,GAIN,PRED_N,ERROR,BASE_ERROR,ADOPTIONS,MOTOR_N,ACTOR_STEPS,JOINT,
          ACTION_CLOCK,*[v for policy in POLICY for v in policy]]
TRACE_FIELDS = [TRIAL,USED,OUTCOME_GROUP,LAST_ACTION,OUTCOME_TARGET,OUTCOME_PARTNER,
                OUTCOME_ROLE,MOVED_Y,MOVED_Z,LAST_RETURN,TEACHER,OPPONENT,ROLE,
                GROUP,ACTION,BIAS_Y,BIAS_Z,OFFSET_Y,OFFSET_Z,LOCAL_COVER,CURRENT,
                LOCAL_TEMP,LOCAL_O2,REFUGE_Y,CUE_Y,CUE_Z,APPLIED,EXEC_Y,EXEC_Z,
                ORIGIN_Y,ORIGIN_Z,SEEN,PARTNER,PREV_BIAS,*COMMAND,
                OUTCOME_TUTOR,TRAIN,*PREVIOUS_WEIGHTS]
ENABLED = above(ADVANCED,.5)


def configure(fn):
    args = fn.cache(call(260),'str')
    basic = call(175,args,string('-DQBasic'),TRUE,FALSE)
    fn.assign(ADVANCED,choose(all_of(ACTIVE,is_value(MODE,2),call(144,basic)),1,0))
    fn.assign(TRACE,choose(all_of(ACTIVE,call(175,args,string('-DQTrace'),TRUE,FALSE)),1,0))


def group(observation):
    return choose(above(observation,4),3,choose(above(observation,2),2,1))


def neighbors(fn):
    # A demonstrator, a hunting partner and the nearest threatening individual.
    return fn.local('ref'),fn.local('ref'),fn.local('ref'),fn.cache(double(3000)),fn.cache(double(3000))


def consider(fn, links, other, dist, kind):
    tutor,partner,_,near,school = links
    fn.jump('peersDone',unless=all_of(ENABLED,below(dist,310)))
    # Only recently observed, positively rewarded movements of a compatible fish.
    compatible = either(call(112,KIND,kind),all_of(is_hunter(KIND),is_hunter(kind)))
    fn.jump('checkPair',unless=all_of(compatible,below(dist,near),
        above(read(other,DEMO_SCORE),.28),below(TIME-read(other,DEMO_TIME),1.6),
        call(144,call(112,LAST_DEMO,read(other,DEMO_STEP)))))
    fn.assign(near,dist)
    fn.emit(join(raw(b'\x5f'),tutor,other))
    fn.label('checkPair')
    fn.jump('peersDone',unless=all_of(is_hunter(KIND),is_hunter(kind),below(dist,school),
        is_value(read(other,GROUP),2),above(read(other,APPLIED),0),
        below(TIME-read(other,LAST),1.1),above(read(other,OPPONENT),0)))
    fn.assign(school,dist)
    fn.emit(join(raw(b'\x5f'),partner,other))
    fn.label('peersDone')


def priority(other, dist):
    # A short-lived broadcast changes target choice, never the physical strike range.
    signal = all_of(ENABLED,above(read(other,MARK),0),below(TIME-read(other,MARK_TIME),.95),
                    call(144,call(112,UID,read(other,MARK))),below(dist,480))
    return dist*choose(signal,.47,1)


def credit(fn, keeper, score, pos, accepted):
    """One noisy policy-gradient update for the last command actually sent to Swim."""
    fn.assign(USED,APPLIED)
    fn.assign(APPLIED,ZERO)
    fn.assign(READY,ZERO)
    fn.assign(TRAIN,ZERO)
    fn.jump('motorDone',unless=all_of(ENABLED,above(USED,0),above(GROUP,0)))
    _,y,z = fn.components(pos)
    fn.assign(MOVED_Y,y-ORIGIN_Y)
    fn.assign(MOVED_Z,z-ORIGIN_Z)
    for field,src in [(OUTCOME_GROUP,GROUP),(OUTCOME_ROLE,ROLE),(OUTCOME_TARGET,OPPONENT),
                      (OUTCOME_PARTNER,PARTNER),(OUTCOME_TUTOR,TEACHER),(LAST_ACTION,ACTION),
                      (LAST_RETURN,score),*zip(PREVIOUS_WEIGHTS,APPLIED_WEIGHTS)]:
        fn.assign(field,src)
    fn.assign(MOTOR_N,MOTOR_N+1)
    fn.jump('single',unless=above(PARTNER,0))
    fn.assign(JOINT,JOINT+1)
    add_other(fn,keeper,PAIRS,1)
    fn.label('single')
    # Gate the actor and the Q critic with the same real transition budget.
    fn.jump('motorDone',unless=accepted)
    fn.assign(TRAIN,ONE)
    fn.assign(ACTOR_STEPS,ACTOR_STEPS+1)
    advantage = fn.cache(clamp(score-OLD_SCORE,-2,2))
    fn.assign(OLD_SCORE,OLD_SCORE+.09*advantage)
    lr = fn.cache((.105+.032*PLASTIC)/(1+ACTOR_STEPS*.005))
    for j,weights in enumerate(POLICY,1):
        label = 'creditedMotor'+str(j)
        fn.jump(label,unless=is_value(GROUP,j))
        for weight,perturbation in zip(weights,NOISE):
            fn.assign(weight,clamp(weight+lr*advantage*perturbation,-1,1))
        fn.label(label)
    add_other(fn,keeper,TACTICS,1)
    fn.jump('motorDone',unless=above(score,.28))
    fn.assign(DEMO_TIME,TIME)
    fn.assign(DEMO_GROUP,GROUP)
    fn.assign(DEMO_SCORE,score)
    fn.assign(DEMO_STEP,UID*10000000+MOTOR_N)
    for demo,value in zip(EXAMPLE,COMMAND):
        fn.assign(demo,value)
    fn.label('motorDone')


def forecast(fn, keeper, actor, point):
    """Online ridge regression of next displacement on previous displacement on repeated observations of the same opponent."""
    uid = fn.cache(read(actor,UID))
    _,y,z = fn.components(point)
    fn.assign(CUE_Y,ZERO)
    fn.assign(CUE_Z,ZERO)
    fn.jump('newTrack',unless=all_of(call(112,OPPONENT,uid),above(uid,0),above(SEEN,0)))
    dy = fn.cache(clamp(y-LAST_Y,-180,180))
    dz = fn.cache(clamp(z-LAST_Z,-160,160))
    fn.jump('predict',unless=above(SEEN,1))
    residual_y = fn.cache(y-PRED_Y)
    residual_z = fn.cache(z-PRED_Z)
    error = fn.cache(residual_y*residual_y+residual_z*residual_z)
    baseline = fn.cache((y-LAST_Y)*(y-LAST_Y)+(z-LAST_Z)*(z-LAST_Z))
    fn.assign(PRED_N,PRED_N+1)
    fn.assign(ERROR,ERROR+error)
    fn.assign(BASE_ERROR,BASE_ERROR+baseline)
    add_other(fn,keeper,MODEL_STEPS,1)
    add_other(fn,keeper,SCHOOL_ERROR,error)
    add_other(fn,keeper,STILL_ERROR,baseline)
    # The prediction just scored is frozen before this observation is used.
    # Ridge regularization shrinks noisy tracks towards the stationary baseline.
    fn.assign(COV,.94*COV+dy*VEL_Y+dz*VEL_Z)
    fn.assign(POWER,.94*POWER+VEL_Y*VEL_Y+VEL_Z*VEL_Z)
    fn.assign(GAIN,clamp(COV/(3600+POWER),-.8,.95))
    fn.label('predict')
    fn.assign(VEL_Y,dy)
    fn.assign(VEL_Z,dz)
    fn.assign(CUE_Y,dy*GAIN)
    fn.assign(CUE_Z,dz*GAIN)
    # Observed actor positions may pass the limits imposed on movement goals.
    fn.assign(PRED_Y,y+CUE_Y)
    fn.assign(PRED_Z,z+CUE_Z)
    fn.assign(SEEN,double(2))
    fn.jump('rememberTarget')
    fn.label('newTrack')
    fn.assign(SEEN,ONE)
    # Resume the learned coefficient with weak confidence on a fresh track.
    fn.assign(COV,GAIN*3600)
    fn.assign(POWER,ZERO)
    fn.label('rememberTarget')
    fn.assign(LAST_Y,y)
    fn.assign(LAST_Z,z)
    fn.assign(OPPONENT,uid)


def track(fn, keeper, links, victim, target, strike, threat, pursuing):
    _,partner,enemy,_,_ = links
    for prop in (ROLE,PARTNER,CUE_Y,CUE_Z):
        fn.assign(prop,ZERO)
    fn.jump('idleTrack',unless=ENABLED)
    fn.jump('preyTrack',unless=all_of(pursuing,call(187,victim)))
    actor = fn.local('ref')
    point = fn.local('vector')
    fn.emit(join(raw(b'\x5f'),actor,victim))
    fn.assign(point,target)
    fn.jump('trackChosen')
    fn.label('preyTrack')
    fn.jump('idleTrack',unless=all_of(below(threat,2900),call(187,enemy)))
    fn.emit(join(raw(b'\x5f'),actor,enemy))
    fn.assign(point,strike)
    fn.label('trackChosen')
    forecast(fn,keeper,actor,point)
    fn.jump('endTrack',unless=pursuing)
    set_other(fn,victim,MARK,UID)
    set_other(fn,victim,MARK_TIME,TIME)
    fn.jump('endTrack',unless=call(187,partner))
    fn.jump('endTrack',unless=call(112,OPPONENT,read(partner,OPPONENT)))
    fn.assign(PARTNER,read(partner,UID))
    # Both hunters resolve roles consistently even when actor iteration order changes.
    fn.assign(ROLE,choose(below(UID,PARTNER),1,2))
    fn.jump('endTrack')
    fn.label('idleTrack')
    fn.assign(SEEN,ZERO)
    fn.assign(OPPONENT,ZERO)
    fn.label('endTrack')


def compose(fn, keeper, links, pos):
    """Learn a continuous residual motor program over the species' base movement."""
    tutor = links[0]
    fn.jump('endCompose',unless=all_of(ENABLED,above(DANGER,0),below(BROOD,.5)))
    _,y,z = fn.components(pos)
    fn.assign(ORIGIN_Y,y)
    fn.assign(ORIGIN_Z,z)
    fn.assign(GROUP,group(PREVIOUS))
    fn.assign(TRIAL,TRIAL+1)
    fn.assign(READY,ONE)
    fn.assign(TEACHER,ZERO)
    fn.jump('noTutor',unless=all_of(call(187,tutor),either(above(GROUP,1),above(TRAIN,0))))
    fn.jump('noTutor',unless=call(112,GROUP,read(tutor,DEMO_GROUP)))
    fn.assign(TEACHER,read(tutor,UID))
    fn.assign(LAST_DEMO,read(tutor,DEMO_STEP))
    fn.assign(ADOPTIONS,ADOPTIONS+1)
    add_other(fn,keeper,COPIES,1)
    for dst,src in zip(COMMAND,EXAMPLE):
        fn.assign(dst,read(tutor,src))
    fn.label('noTutor')
    # Five independent continuous search directions: lateral, vertical, refuge,
    # persistence of turn and extrapolation. Successful perturbations are retained.
    fn.assign(ACTION_CLOCK,ACTION_CLOCK+1)
    scale = fn.cache(.095+double(.28)/(1+ACTOR_STEPS/23))
    imitation = fn.cache(choose(above(TEACHER,0),double(.18)/(1+ACTOR_STEPS/28),0))
    for i,noise in enumerate(NOISE):
        phase = ACTION_CLOCK*(77.53+i*19.41)+PERSONALITY*(281+i*50.73)
        fn.assign(noise,sin(38902*sin(phase+i*87)))
    for j,weights in enumerate(POLICY,1):
        label = 'composed'+str(j)
        fn.jump(label,unless=is_value(GROUP,j))
        for value,weight,noise,base in zip(COMMAND,weights,NOISE,APPLIED_WEIGHTS):
            fn.assign(weight,weight+imitation*(value-weight))
            fn.assign(base,weight)
            fn.assign(value,clamp(weight+scale*noise,-1,1))
        fn.label(label)
    lateral,vertical,cover,momentum,lookahead = COMMAND
    fn.assign(PREV_BIAS,BIAS_Y)
    fn.assign(BIAS_Y,clamp(95*lateral+.75*momentum*PREV_BIAS,-140,140))
    fn.assign(BIAS_Z,78*vertical)
    direction = fn.cache(choose(is_value(GROUP,3),-1,1))
    gain = fn.cache(direction*(.82+.68*lookahead))
    # A driver presses from one side. Its partner crosses the forecast escape line.
    side = fn.cache(choose(above(CUE_Y,0),1,-1))
    pincer = fn.cache(choose(is_value(ROLE,2),1,choose(is_value(ROLE,1),-.55,0)))
    fn.assign(OFFSET_Y,BIAS_Y+gain*CUE_Y+cover*clamp(REFUGE_Y-y,-100,100)+side*95*pincer-.58*CURRENT)
    fn.assign(OFFSET_Z,BIAS_Z+gain*CUE_Z+cover*clamp(126-z,-105,45)+pincer*52)
    fn.assign(AIM_Y,clamp(AIM_Y+OFFSET_Y,-384,384))
    fn.assign(AIM_Z,clamp(AIM_Z+OFFSET_Z,80,380))
    fn.label('endCompose')


def applied(fn):
    fn.jump('appliedDone',unless=all_of(ENABLED,above(READY,0),below(BROOD,.5),above(DANGER,0)))
    fn.assign(APPLIED,ONE)
    fn.assign(EXEC_Y,clamp(AIM_Y+CURRENT,-384,384))
    fn.assign(EXEC_Z,AIM_Z)
    fn.label('appliedDone')
