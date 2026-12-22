"""Compile memory checkpoints and maternal transfer into BP_Fish."""
from build_school import above, below, choose, either
from fish_kismet import ARRAY_LIBRARY, call, context, double, integer
from fish_state import (
    ACCLIMATE, AGE, ALGAE, BORN, CHASE_STEPS, COINS, ENERGY, ESCAPES, FEAR,
    FEMALE, FINDS, FLEE_STEPS, FOAM, FOOD_MEMORY, FOOD_STEPS, FOOD_Y, FOOD_Z,
    GENERATION, HEALTH, HUNTED, INCUBATE, INFO, KIND, LEARNED_MOVES, LIFESPAN,
    LOST, MASS, MULM, NAME, NUTRIENT, ONE, OPTIMUM, OXYGEN, PERSONALITY,
    PLANKTON, PLANTS, PUMP, PURCHASES, RATE, REST, RISK_Y, RISK_Z,
    SHELTER, SILT, TEMP, TOTAL, UPDATES, ZERO, add_other, all_of, is_value,
    read, set_other,
)
from hunt import BITE, FED, HUNTER_REWARD
from learning import LEARN, ROWS
import genetics as genes
from genetics import ACTIVE, UID
import adaptation as motor
from adaptation import STATE_COUNT
from balance import assign_sex
from zen import concat, digits, member, show_tag, state, string, row, save

Q = [v for row in ROWS for v in row]
(DESCENT, RECEIVED, TRANSFERS, MAX_GENERATION, MAX_DESCENT, RESTORED,
 RESUME_Q, SAVES, PANEL, RESUME, SLOT, READY, END_STATE) = [
    state(STATE_COUNT+i) for i in range(13)]
PROPERTY_COUNT = STATE_COUNT + 13


# Both files and BP_Fish use this order. Time-dependent pursuit targets and
# animation poses are local to the current world and are never deserialized.
WORLD = [AGE,TOTAL,BORN,LOST,PURCHASES,TRANSFERS,MAX_GENERATION,MAX_DESCENT,
         UPDATES,FOOD_STEPS,CHASE_STEPS,FLEE_STEPS,LEARNED_MOVES,FINDS,HUNTED,
         ESCAPES,COINS,PUMP,TEMP,OXYGEN,PLANTS,ALGAE,PLANKTON,MULM,SILT,
         SHELTER,NUTRIENT,FOAM,*motor.WORLD,*genes.SETTINGS,SAVES]
MEMORY = [FOOD_Y,FOOD_Z,FOOD_MEMORY,RISK_Y,RISK_Z,FEAR]
FISH = [KIND,GENERATION,DESCENT,RECEIVED,UPDATES,AGE,MASS,ENERGY,HEALTH,
        ACCLIMATE,FEMALE,REST,INCUBATE,OPTIMUM,LIFESPAN,PERSONALITY,FED,
        HUNTER_REWARD,*MEMORY,*genes.RECORD,*motor.MEMORY,*Q]
WIDTH = 24


def display(fn):
    fn.jump('normalPanel',unless=above(PANEL,0))
    mode = call(158,string('Learning'),string('Fixed'),LEARN)
    top = fn.cache(concat(mode,'   Day ',digits(AGE+1),'   ',digits(RATE),'x   ',digits(TOTAL),' fish'),'str')
    family = fn.cache(concat('F',digits(MAX_GENERATION),'  Depth ',digits(genes.DEPTH),'  Born ',digits(BORN),'  Lost ',digits(LOST),
                             '  Transfer ',digits(TRANSFERS)),'str')
    status = call(158,concat('Loaded Q ',digits(RESUME_Q)),string('New'),above(RESTORED,0))
    status = call(158,string('Load error'),status,all_of(above(RESUME,0),below(RESTORED,.5)))
    status = call(158,string('Save error'),status,all_of(above(SAVES,0),below(END_STATE,.5),above(AGE,0)))
    last = fn.cache(concat(status,'  Q ',digits(UPDATES),'   Mutations ',digits(genes.TOTAL_MUTATIONS),'   F2'),'str')
    show_tag(fn,concat(top,'\n',family,'\n',last),39)
    fn.jump('end')
    fn.label('normalPanel')


def restore(fn):
    fn.jump('restoreDone',unless=ACTIVE)
    fn.assign(PANEL,ONE)
    fn.jump('restoreDone',unless=above(RESUME,0))
    payload = fn.local('str')
    fn.jump('restoreDone',unless=call(262,concat(call(186),'Memory/',NAME,'.txt'),payload))
    for key,fields,condition in [('keeper',WORLD,is_value(KIND,0)),('fish',FISH,above(KIND,0))]:
        fn.jump(key+'Restored',unless=condition)
        for index,value in enumerate(fields):
            fn.assign(value,call(255,call(259,payload,integer(index*WIDTH),integer(WIDTH))))
        # Write back the values actually loaded by Unreal for round-trip checks.
        evidence = row(fn,NAME,fields)
        fn.emit(save(concat('Loaded/',NAME,'.txt'),evidence))
        fn.label(key+'Restored')
    for offset, value in [(motor.START_FOOD,FOOD_STEPS),(motor.START_HUNT,CHASE_STEPS),
                          (motor.START_ESCAPE,FLEE_STEPS),(motor.START_RAW,motor.RAW_EAT)]:
        fn.assign(offset,value)
    fn.assign(RESUME_Q,UPDATES)
    fn.assign(RESTORED,ONE)
    fn.assign(END_STATE,ONE)
    fn.label('restoreDone')


def actor_name(fn, actor):
    # StructMemberContext evaluates its base on self. Fetch the remote struct first.
    return member(368,fn.cache(read(actor,INFO),'info'))


def append_fish(fn, roster, other, trace):
    fn.jump('skipArchive',unless=ACTIVE)
    # A bite is resolved on the next decision after the pose. Save the last
    # complete pre-bite world until both participants are available again.
    fn.assign(READY,choose(above(read(other,BITE),0),0,READY))
    item = row(fn,actor_name(fn,other),[read(other,v) for v in FISH])
    fn.assign(roster,concat(roster,item,'\n'))
    fn.assign(MAX_GENERATION,call(120,MAX_GENERATION,read(other,GENERATION)))
    fn.assign(MAX_DESCENT,call(120,MAX_DESCENT,read(other,DESCENT)))
    fn.jump('skipArchive',unless=above(motor.TRACE,0))
    sample = row(fn,digits(read(other,UID)),[read(other,v) for v in motor.TRACE_FIELDS])
    fn.assign(trace,concat(trace,sample,'\n'))
    fn.label('skipArchive')


def checkpoint(fn, roster, trace):
    fn.jump('saved',unless=all_of(ACTIVE,above(READY,0),above(AGE,0),
        call(112,TOTAL,42+BORN+PURCHASES-LOST),either(below(RESUME,.5),above(RESTORED,0))))
    fn.assign(SAVES,SAVES+1)
    head = row(fn,string('DQ5'),WORLD)
    path = call(158,string('Reef-B.txt'),string('Reef-A.txt'),above(SLOT,0))
    fn.assign(END_STATE,choose(save(path,concat(head,'\n',roster,'END')),1,0))
    fn.assign(SLOT,1-SLOT)
    fn.jump('saved',unless=all_of(above(motor.TRACE,0),above(END_STATE,0)))
    fn.emit(save(concat('Trace/',digits(SAVES),'.txt'),concat(head,'\n',roster,'MOTION\n',trace,'END')))

    fn.label('saved')


def register(fn, actors, count, keeper, code, generation):
    # Resolve by the unique fish ID. Enumeration order may change on a death.
    fn.jump('familyDone',unless=all_of(ACTIVE,above(generation,0)))
    index = fn.cache(integer(0),'int')
    child = fn.local('ref')
    fn.label('findChild')
    fn.jump('familyDone',unless=call(130,index,count))
    fn.emit(context(ARRAY_LIBRARY,call(90,actors,index,child,member=True)))
    fn.assign(index,call(96,index,integer(1)))
    fn.jump('findChild',unless=call(187,child))
    fn.jump('findChild',unless=call(264,actor_name(fn,child),code))
    set_other(fn,child,GENERATION,generation)
    set_other(fn,child,DESCENT,DESCENT+1)
    set_other(fn,child,MASS,double(.22))
    set_other(fn,child,AGE,ZERO)
    assign_sex(fn,child)
    genes.inherit(fn,child,keeper,code)
    fn.jump('recordChild',unless=all_of(LEARN,below(genes.COLD,.5),above(UPDATES,0)))
    for value in Q:
        set_other(fn,child,value,value*.4)
    for value in [FOOD_Y,FOOD_Z,RISK_Y,RISK_Z]:
        set_other(fn,child,value,value)
    for value in [FOOD_MEMORY,FEAR]:
        set_other(fn,child,value,value*.35)
    set_other(fn,child,RECEIVED,ONE)
    add_other(fn,keeper,TRANSFERS,1)
    fn.label('recordChild')
    # Parent and newborn on the same game-thread tick, before any child update.
    parent = row(fn,NAME,[read(keeper,AGE),GENERATION,DESCENT,UPDATES,*MEMORY,*Q])
    newborn = row(fn,code,[read(child,v) for v in [GENERATION,DESCENT,UPDATES,RECEIVED,*MEMORY,*Q]])
    fn.emit(save(concat('Births/',digits(read(keeper,BORN)+1),'.txt'),concat(parent,'\n',newborn)))
    # Both original chromosomes and the child's measured result are retained.
    fields = [read(keeper,AGE),genes.CONCEIVED,KIND,UID,genes.MATE_ID,
              genes.DEPTH,genes.MATE_DEPTH,*genes.DNA,*genes.PATERNAL]
    parents = row(fn,NAME,fields)
    observed = row(fn,code,[read(child,v) for v in [UID,genes.DAM,genes.SIRE,
                   genes.DEPTH,genes.MUTATIONS,*genes.DNA]])
    fn.emit(save(concat('Pedigree/',digits(read(keeper,BORN)+1),'.txt'),concat(parents,'\n',observed)))
    fn.label('familyDone')


def log_entry(fn):
    fn.jump('entryDone',unless=all_of(ACTIVE,above(KIND,0),above(UID,0)))
    entry = row(fn,NAME,[UID,KIND,FEMALE,GENERATION,genes.DEPTH,AGE,*genes.DNA])
    fn.emit(save(concat('Entries/',digits(UID),'.txt'),entry))
    fn.label('entryDone')


def log_death(fn, days, dying):
    fn.jump('deathDone',unless=all_of(ACTIVE,either(dying,above(BITE,0))))
    reason = choose(above(BITE,0),1,choose(above(AGE,LIFESPAN),2,3))
    event = row(fn,NAME,[UID,days,AGE,reason,HEALTH,ENERGY,UPDATES,*genes.DNA])
    fn.emit(save(concat('Deaths/',digits(UID),'.txt'),event))
    fn.label('deathDone')
