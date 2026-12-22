"""Compile the shop, resource cycles and individual decisions into BP_Fish."""
from build_school import (above, below, clamp, choose, either, vec,
                          TIME, SEED, POSITION, GOAL, GROUPED, SPEED, LAST_UPDATE, movement, movement_goal)
from fish_kismet import (ARRAY_LIBRARY, SELF, raw, join, call, context, double, integer, obj, variable)
from zen import (patch_fish, string, concat, digits, key, virtual, show_tag, native_fish, write_member)
from species import FISH, prefix, AMBUSH, DASH, SUCTION
from fish_state import (
    KIND, INIT, LAST, AGE, MASS, ENERGY, HEALTH, ACCLIMATE, FEMALE, REST, INCUBATE,
    GENERATION, RATE, OXYGEN, TEMP, PLANTS, ALGAE, PLANKTON, MULM, SILT, SHELTER,
    COINS, PICK, PAGE, PUMP, LABELS, TOTAL, BORN, LOST, NESTS, BIOMASS, HUNTED,
    OPTIMUM, TOLERANCE, NEED_O2, MATURITY, GROWTH, PERIOD, HATCH, LIFESPAN,
    ADULT, DEPTH, DANGER, LIVE, BROOD, CONTROLS, PRICE, SEL_COUNT, NUTRIENT, LAST_BUY,
    PLANT_EATERS, CLEANERS, GRAZERS, FILTERS, BUILDERS, DIGGERS, FOAM, ADJUST, STRESS,
    AIM_X, AIM_Y, AIM_Z, PURCHASES, MANAGER, INFO, NAME, IN_TANK, TRUE, FALSE,
    ZERO, ONE, MAX_FISH, DAY_SECONDS, FACE_TANK, HABITAT, is_hunter, is_value, all_of,
    has, read, set_other, add_other, steer, PRACTICE, SAFE_UNTIL, SHOW_AI,
    UPDATES, LEARNERS, LEARNED_MOVES, ESCAPES, FINDS, FOOD_STEPS, FLEE_STEPS,
    CHASE_STEPS, TRIAL_HITS, ACTION, PREVIOUS, CAPTURED,
)
from hunt import BITE, FED, animate, hunt, retire, eligible, flee_radius
import balance
import adaptation as motor
import habitat as beds
import learning
import lineage
import genetics as genes


def switch(fn, value, limit):
    fn.assign(value, choose(above(value,limit - .5),ZERO,value+1))


def selected(fn, index, attr):
    result = fn.cache(ZERO)
    for i, d in enumerate(FISH,1):
        fn.assign(result,choose(is_value(index,i),getattr(d,attr),result))
    return result


def label_for(fn, index, detail=False):
    text = fn.cache(string('Snail'),'str')
    for i, d in enumerate(FISH,1):
        caption = d.name + (' / ' + d.food if detail else '')
        fn.assign(text,call(158,string(caption),text,is_value(index,i)))
    return text


def init(fn, now):
    fn.jump('initialized', unless=below(INIT,.5))
    fn.assign(INIT,ONE)
    fn.assign(LAST,now)
    fn.assign(LIVE,ONE)
    fn.assign(KIND,ZERO)
    for index in range(1,len(FISH)+1):
        fn.assign(KIND,choose(has(prefix(index)+'-'),index,KIND))
    fn.assign(KIND,choose(has('NGO9-'),HABITAT,KIND))
    fn.jump('living',unless=is_value(KIND,HABITAT))
    fn.assign(LIVE,ZERO)
    beds.initialize(fn,call(255,call(259,NAME,integer(5),integer(5))))
    fn.emit(call(253,FALSE,member=True))
    fn.jump('initialized')
    fn.label('living')
    learning.initialize(fn)
    genes.configure(fn)
    fn.assign(lineage.RESUME,choose(call(175,call(260),string('-DQResume'),TRUE,FALSE),1,0))
    fn.jump('animal',unless=is_value(KIND,0))
    for prop,value in [(RATE,1), (OXYGEN,7.6), (TEMP,25), (PLANTS,64), (ALGAE,52),
                       (PLANKTON,55), (MULM,36), (SILT,10), (SHELTER,20), (COINS,150),
                       (PICK,1), (PUMP,1), (NUTRIENT,40), (PRICE,FISH[0].price)]:
        fn.assign(prop,double(value))
    fn.assign(TOTAL,choose(learning.EXPERIMENT,MAX_FISH,2*len(FISH)))
    fn.jump('loadMemory')
    fn.label('animal')
    for index, d in enumerate(FISH,1):
        fn.jump('next'+str(index),unless=is_value(KIND,index))
        for prop, value in [(ADULT,d.scale),(DEPTH,d.height),(OPTIMUM,d.optimum),
                            (TOLERANCE,d.tolerance),(NEED_O2,d.oxygen),(MATURITY,d.mature),
                            (GROWTH,d.growth),(PERIOD,d.interval),(HATCH,d.incubation),(LIFESPAN,d.life)]:
            fn.assign(prop,double(value))
        fn.label('next'+str(index))
    fn.assign(OPTIMUM,OPTIMUM + (SEED - .5)*1.4)
    fn.assign(LIFESPAN,LIFESPAN * (.91 + .18 * SEED))
    fn.assign(ENERGY,double(85))
    fn.assign(ADJUST,double(-1))
    fn.assign(HEALTH,double(100))
    fn.assign(FEMALE,choose(has('-00001'),1,0))
    fn.assign(AGE,MATURITY + 3 + 6*SEED)
    fn.assign(MASS,double(.94))
    fn.assign(REST,choose(FEMALE_AS_BOOL,1 + (.26 * KIND) + SEED * 1.4,0))
    fn.jump('numbered',unless=has('-g'))
    # NGOn-g100-... = a purchased fish. Births use generation 101 onwards.
    number = fn.cache(call(259,NAME,integer(6),integer(3)),'str')
    fn.assign(GENERATION,clamp(call(255,number)-100,0,899))
    fn.jump('juvenile')
    fn.label('numbered')
    serial = call(255,call(259,NAME,integer(5),integer(5)))
    fn.jump('loadMemory',unless=all_of(lineage.ACTIVE,above(serial,9999)))
    fn.label('juvenile')
    random_sex = choose(above(SEED,.5),1,0)
    fn.assign(FEMALE,choose(above(balance.SEX_AT_HATCH,0),balance.SEX_AT_HATCH-1,random_sex))
    fn.assign(AGE,choose(above(GENERATION,0),0,MATURITY*.6))
    fn.assign(MASS,choose(above(GENERATION,0),choose(above(PRACTICE,0),.39,.22),.66))
    fn.assign(REST,ZERO)
    fn.label('loadMemory')
    lineage.restore(fn)
    genes.founder(fn)
    lineage.log_entry(fn)
    fn.assign(RATE,choose(above(genes.FAST,0),8,RATE))
    fn.label('initialized')


FEMALE_AS_BOOL = above(FEMALE,.5)


def fish_count(fn, actors):
    count = fn.local('int')
    fn.emit(call(80,SELF,obj(1),actors))
    fn.assign(count,context(ARRAY_LIBRARY,call(92,actors,member=True),count))
    return count


def spawn(fn, actors, kind, generation, keeper=None):
    # The engine supplies its normal material, motion component, registration and
    # birth animation. Skip Save keeps the founding population usable as a repeatable trial.
    info = fn.cache(INFO,'info')
    tag = fn.cache(string(prefix(1)),'str')
    for index in range(2,len(FISH)+1):
        fn.assign(tag,call(158,string(prefix(index)),tag,is_value(kind,index)))
    path = fn.cache(concat('/fishtextures/',tag,'-young.png'),'str')
    legacy = concat(tag,'-g',digits(generation+100),'-',digits(TIME*1000),'-',digits(100000*SEED))
    serial = BORN+PURCHASES if keeper is None else read(keeper,BORN)+read(keeper,PURCHASES)
    code = fn.cache(call(158,concat(tag,'-',digits(10000+serial)),legacy,lineage.ACTIVE),'str')
    name = label_for(fn,kind)
    write_member(fn,info,680,path)
    write_member(fn,info,368,code)
    write_member(fn,info,366,call(177,name))
    write_member(fn,info,41,call(167))
    write_member(fn,info,490,call(167))
    write_member(fn,info,495,integer(0))
    # Spawn Fish registers synchronously on this build. Only book a purchase
    # or a birth after a BP_Fish actually enters the world.
    before = fish_count(fn,actors)
    fn.emit(context(MANAGER,virtual(820,info,TRUE)))
    after = fish_count(fn,actors)
    if keeper is not None:
        fn.jump('spawnDone',unless=call(130,before,after))
        lineage.register(fn,actors,after,keeper,code,generation)
        fn.label('spawnDone')
    return call(130,before,after)


def keys(fn, now, actors):
    # Use real PlayerController input in the active aquarium only.
    fn.jump('memoryPanel',unless=all_of(lineage.ACTIVE,key('F2')))
    switch(fn,lineage.PANEL,1)
    fn.label('memoryPanel')
    fn.jump('aiPanel',unless=all_of(learning.EXPERIMENT,key('F3')))
    fn.assign(lineage.PANEL,ZERO)
    switch(fn,SHOW_AI,2)
    fn.label('aiPanel')
    for name, prop, limit in [('F4',LABELS,1),('F6',PAGE,2),('F10',PUMP,1)]:
        fn.jump(name,unless=key(name))
        switch(fn,prop,limit)
        fn.label(name)
    fn.jump('speed',unless=key('F5'))
    fn.assign(RATE,choose(above(RATE,1),1,8))
    fn.label('speed')
    fn.jump('climate',unless=key('F9'))
    fn.assign(TEMP,choose(is_value(TEMP,25),32,choose(is_value(TEMP,32),20,25)))
    fn.label('climate')
    fn.jump('cycle',unless=key('F7'))
    fn.assign(PICK,choose(above(PICK,len(FISH)-1),1,PICK+1))
    fn.assign(PRICE,selected(fn,PICK,'price'))
    fn.assign(PAGE,ONE)
    fn.label('cycle')
    fn.jump('bought',unless=all_of(key('F8'),is_value(PAGE,1)))
    fn.jump('bought',unless=either(call(144,lineage.ACTIVE),below(BORN+PURCHASES,90000)))
    fn.assign(LAST_BUY,now)
    capacity = choose(lineage.ACTIVE,balance.CAPACITY,MAX_FISH)
    fn.assign(CONTROLS,choose(below(COINS,PRICE),2,choose(above(TOTAL+NESTS,capacity-1),3,1)))
    fn.jump('bought',unless=is_value(CONTROLS,1))
    fn.assign(CONTROLS,choose(spawn(fn,actors,PICK,ZERO),1,4))
    fn.jump('bought',unless=is_value(CONTROLS,1))
    fn.assign(COINS,COINS-PRICE)
    fn.assign(TOTAL,TOTAL+1)
    fn.assign(PURCHASES,PURCHASES+1)
    fn.label('bought')


def scan(fn, position, actors):
    other = fn.local('fish')
    keeper = fn.local('ref')
    victim = fn.local('ref')
    father = fn.local('ref')
    links = motor.neighbors(fn)
    priority = fn.cache(double(3000))
    trace = fn.local('str')
    count = fish_count(fn,actors)
    i = fn.cache(integer(0),'int')
    pair = fn.cache(double(3000))
    best_score = fn.cache(double(3000))
    threat = fn.cache(double(3000))
    prey = fn.cache(double(3000))
    target = fn.cache(position,'vector')
    companion = fn.cache(position,'vector')
    strike = fn.cache(position,'vector')
    location = fn.local('vector')
    roster = fn.local('str')
    balance.start_census(fn)
    fn.jump('scan',unless=is_value(KIND,0))
    fn.assign(lineage.READY,ONE)
    for prop in [TOTAL,NESTS,SEL_COUNT,BIOMASS,PLANT_EATERS,CLEANERS,GRAZERS,FILTERS,BUILDERS,DIGGERS,LEARNERS]:
        fn.assign(prop,ZERO)
    fn.label('scan')
    fn.jump('complete',unless=call(130,i,count))
    fn.emit(context(ARRAY_LIBRARY,call(90,actors,i,other,member=True)))
    fn.assign(i,call(96,i,integer(1)))
    fn.jump('scan',unless=call(187,other))
    fn.jump('scan',unless=call(144,call(115,other,SELF)))
    species = fn.cache(read(other,KIND))
    fn.jump('countFish',unless=all_of(is_value(KIND,0),is_value(species,HABITAT)))
    bed = fn.cache(read(other,PICK))
    beds.refresh(fn,other,bed)
    fn.jump('scan')
    fn.label('countFish')
    fn.jump('scan',unless=above(read(other,LIVE),.5))
    fn.jump('notShop',unless=is_value(species,0))
    fn.emit(join(raw(b'\x5f'),keeper,other))
    fn.jump('scan')
    fn.label('notShop')
    fn.jump('nearby',unless=is_value(KIND,0))
    fn.assign(TOTAL,TOTAL+1)
    lineage.append_fish(fn,roster,other,trace)
    fn.assign(LEARNERS,LEARNERS+choose(above(read(other,UPDATES),0),1,0))
    fn.assign(NESTS,NESTS+choose(above(read(other,INCUBATE),0),1,0))
    fn.assign(SEL_COUNT,SEL_COUNT+choose(call(112,species,PICK),1,0))
    size = fn.cache(read(other,MASS))
    fn.assign(BIOMASS,BIOMASS + (.1 + .9*size*size) * read(other,ADULT)/.245)
    fn.jump('adult',unless=below(size,choose(is_hunter(species),.75,.4)))
    fn.assign(FILTERS,FILTERS+size)
    fn.jump('scan')
    fn.label('adult')
    # Charge scavengers' fallback diet to the food pools in the next water step.
    hunting = is_hunter(species)
    scavenging = fn.cache(choose(all_of(lineage.ACTIVE,hunting),
                                size*clamp((96-read(other,ENERGY))/19,.28,1),0))
    fn.assign(FILTERS,FILTERS+choose(hunting,.06*size+.30*scavenging,0))
    fn.assign(CLEANERS,CLEANERS+.21*scavenging)
    fn.assign(GRAZERS,GRAZERS+.20*scavenging)
    for prop, kinds in [(GRAZERS,[1]),(FILTERS,[2,3,6]),(DIGGERS,[4]),(PLANT_EATERS,[5]),
                        (CLEANERS,[4,7]),(BUILDERS,[7])]:
        for kind in kinds:
            fn.assign(prop,prop+choose(is_value(species,kind),size,0))
    fn.jump('scan')
    fn.label('nearby')
    fn.jump('scan',unless=below(read(other,BITE),.001))
    balance.count_neighbor(fn,other,species)
    fn.assign(location,context(other,POSITION,location))
    dist = fn.cache(call(169,position,location))
    motor.consider(fn,links,other,dist,species)
    fn.jump('hunter',unless=all_of(call(112,species,KIND),FEMALE_AS_BOOL,
       below(read(other,FEMALE),.5),above(read(other,MASS),.73),
       above(read(other,ENERGY),42),above(read(other,AGE),read(other,MATURITY)-.01)))
    score = balance.mate_score(fn,other,dist)
    fn.jump('hunter',unless=below(score,best_score))
    fn.assign(best_score,score)
    fn.emit(join(raw(b'\x5f'),father,other))
    fn.assign(pair,dist)
    fn.assign(companion,location)
    fn.label('hunter')
    fn.jump('victim',unless=all_of(is_hunter(species),below(KIND,8),below(MASS,.56),
                                    above(read(other,MASS),.75),below(read(other,ENERGY),80),
                                    above(TIME,SAFE_UNTIL),
                                    below(dist,flee_radius(species)*(1+.32*genes.ALERT)),below(dist,threat)))
    fn.emit(join(raw(b'\x5f'),links[2],other))
    fn.assign(threat,dist)
    fn.assign(strike,location)
    fn.label('victim')
    fn.jump('scan',unless=all_of(is_hunter(KIND),below(species,8),below(read(other,MASS),.56),
                                 above(TIME,read(other,SAFE_UNTIL))))
    cost = fn.cache(motor.priority(other,dist))
    fn.jump('scan',unless=below(cost,priority))
    fn.assign(priority,cost)
    fn.emit(join(raw(b'\x5f'),victim,other))
    fn.assign(prey,dist)
    fn.assign(target,location)
    fn.jump('scan')
    fn.label('complete')
    fn.jump('doneKeeper',unless=is_value(KIND,0))
    lineage.checkpoint(fn,roster,trace)
    fn.label('doneKeeper')
    return keeper,pair,companion,victim,threat,strike,prey,target,father,links


def water(fn, delta):
    # Concentrations other than simulated dissolved oxygen are relative indices.
    # Respiration and decay consume oxygen even in the dark.
    fn.assign(AGE, AGE + delta)
    fn.assign(COINS, clamp(COINS+delta*2,0,999))
    sunlight = fn.cache(.5 + .5*call(107,AGE*360-65))
    light = fn.cache(sunlight * (1 - .006*SILT - .003*ALGAE))
    organic = fn.cache(.057*MULM*clamp(OXYGEN/4))
    fertility = fn.cache(NUTRIENT/(NUTRIENT+14))
    growth = fn.cache(.29*PLANTS*(1-PLANTS/102)*light*fertility)
    bloom = fn.cache(.34*ALGAE*(1-ALGAE/102)*sunlight*fertility)
    grazing = fn.cache(.038*PLANKTON*ALGAE/(ALGAE+10))
    supply = fn.cache((.28+1.15*PUMP)*(8.25-.16*(TEMP-25)-OXYGEN))
    demand = fn.cache((.038*BIOMASS+.004*(PLANTS+ALGAE)+.2*organic)*(1+.06*(TEMP-25)))
    fn.assign(OXYGEN,clamp(OXYGEN + delta*(supply+.029*light*PLANTS+.012*sunlight*ALGAE-demand),0,12))
    # Nutrient-limited recolonization from refuges when grazing depletes a
    # resource. The same response applies to every live 42-fish treatment.
    refill = fn.cache(choose(lineage.ACTIVE,.48*fertility,0))
    for prop,change in [
        (SILT,1.7*DIGGERS-.19*SILT),
        (SHELTER,.32*BUILDERS+.25*DIGGERS-.024*SHELTER),
        (FOAM,-.17*FOAM),
        (NUTRIENT,.6*organic-.012*NUTRIENT-.13*(growth+bloom)+.1*DIGGERS),
        # Small inaccessible reservoirs on rock and in the substrate can
        # repopulate the water column when grazing pressure subsides.
        (ALGAE,.75*fertility+bloom-grazing-.016*ALGAE-.41*GRAZERS*clamp(ALGAE/17)),
        (PLANTS,.45*fertility+growth-.016*PLANTS-.48*PLANT_EATERS*clamp(PLANTS/17)),
        (PLANKTON,.48*fertility+5.1*grazing*(1-PLANKTON/100)-.023*PLANKTON-.35*FILTERS*clamp(PLANKTON/17)),
        (MULM,.06*BIOMASS+.018*ALGAE+.016*PLANTS-organic-.45*CLEANERS*clamp(MULM/17))]:
        if prop in (ALGAE,PLANTS,PLANKTON,MULM):
            reserve = 34 if prop == PLANKTON else 26
            change = change + refill*clamp(reserve-prop,0,reserve)
        fn.assign(prop,clamp(prop+change*delta,0,100))


def display(fn, now):
    # Keep the game's existing TextRender component and hand-drawn font.
    fn.jump('shop',unless=is_value(PAGE,0))
    lineage.display(fn)
    fn.jump('summary',unless=above(SHOW_AI,0))
    fn.jump('showTraining',unless=is_value(SHOW_AI,2))
    raw = fn.cache(concat('Seen  Feed ',digits(motor.RAW_EAT),'  Hunt ',digits(motor.RAW_HUNT),
                          '  Flee ',digits(motor.RAW_ESCAPE)),'str')
    replay = fn.cache(concat('Replay hunt ',digits(motor.RE_HUNT),'  Flee ',digits(motor.RE_ESCAPE),
                             '  Predictions ',digits(motor.MODEL_STEPS)),'str')
    social = fn.cache(concat('Copies ',digits(motor.COPIES),'  Pairs ',digits(motor.PAIRS),
                             '  Catches ',digits(motor.TEAM_KILLS),'  F3'),'str')
    show_tag(fn,concat(raw,'\n',replay,'\n',social),39)
    fn.jump('end')
    fn.label('showTraining')
    mode = fn.cache(call(158,string('Learning'),string('Fixed'),learning.LEARN),'str')
    trial = fn.cache(call(158,string('Practice'),string('Tank'),above(PRACTICE,0)),'str')
    line1 = fn.cache(concat(trial,'  ',mode,'   ',digits(TOTAL),' fish    Trained ',digits(LEARNERS),
                            '   Q ',digits(UPDATES),'   Choices ',digits(LEARNED_MOVES)),'str')
    line2 = fn.cache(concat('Feed ',digits(FINDS),'    Hunt ',digits(HUNTED+TRIAL_HITS),
                            '    Escapes ',digits(ESCAPES),'    Day ',digits(AGE+1),'   ',digits(RATE),'x'),'str')
    line3 = fn.cache(concat('Q feed ',digits(FOOD_STEPS),'    Q hunt ',digits(CHASE_STEPS),
                            '    Q flee ',digits(FLEE_STEPS),'    F3'),'str')
    show_tag(fn,concat(line1,'\n',line2,'\n',line3),39)
    fn.jump('end')
    fn.label('summary')
    top = fn.cache(concat('Day ',digits(AGE+1),'   ',digits(TOTAL),' fish   ',digits(NESTS),
                          ' nests   +',digits(BORN),'   -',digits(LOST),'   Buy ',digits(PURCHASES)),'str')
    bottom = fn.cache(concat('F5 ',digits(RATE),'x   F6 Shop   F9 ',digits(TEMP),
                             'C   O2 ',digits(OXYGEN),'   F10 ',
                             call(158,string('On'),string('Off'),above(PUMP,0))),'str')
    show_tag(fn,concat(top,'\n',bottom),43)
    fn.jump('end')
    fn.label('shop')
    fn.jump('report',unless=is_value(PAGE,1))
    title = label_for(fn,PICK,True)
    status = fn.cache(concat('F7 ',title,'   F8 Buy ',digits(PRICE),' coins   Balance ',digits(COINS)),'str')
    msg = fn.cache(concat('In tank ',digits(SEL_COUNT),'   F6 Tank'),'str')
    fn.jump('showShop',unless=all_of(above(LAST_BUY,0),below(now-LAST_BUY,3)))
    failure = fn.cache(call(158,string('Tank full'),string('Spawn failed'),is_value(CONTROLS,3)),'str')
    fn.assign(msg,call(158,string('Fish added'),call(158,string('Low balance'),failure,
                        is_value(CONTROLS,2)),is_value(CONTROLS,1)))
    fn.label('showShop')
    show_tag(fn,concat(status,'\n',msg),47)
    fn.jump('end')
    fn.label('report')
    report = fn.cache(concat('Algae ',digits(ALGAE),'  Plants ',digits(PLANTS),'  Plankton ',digits(PLANKTON),
                              '  Detritus ',digits(MULM),'  Silt ',digits(SILT)),'str')
    report2 = fn.cache(concat('Cover ',digits(SHELTER),'   Hunt ',digits(HUNTED),
                               '   F4 Age   F6 Tank'),'str')
    show_tag(fn,concat(report,'\n',report2),43)
    fn.jump('end')


def life(fn, data, pos, actors):
    keeper,pair,companion,victim,threat,strike,prey,target,father,links = data
    fn.jump('end',unless=call(187,keeper))
    def shared(prop):
        return fn.cache(read(keeper,prop))
    days = shared(AGE)
    dt = fn.cache(choose(below(ADJUST,0),0,clamp(days-ADJUST,0,.85)))
    fn.assign(ADJUST,days)
    fn.jump('end',unless=either(above(dt,0),above(CAPTURED,0)))
    temp, oxygen, plants, mud = [shared(v) for v in (TEMP,OXYGEN,PLANTS,SILT)]
    hiding = fn.cache(clamp((.67*plants+.8*shared(SHELTER)+.33*shared(FOAM))/100))
    beds.local(fn,keeper,pos,days,plants,temp,oxygen,mud,hiding)
    fn.assign(AGE,AGE+dt)
    fn.assign(REST,clamp(REST-dt,0,100))
    optimum = fn.cache(OPTIMUM+2.2*genes.WARM)
    fn.assign(ACCLIMATE,ACCLIMATE+dt*.24*(clamp(.46*(temp-optimum),-1.8,1.8)-ACCLIMATE))
    relative = fn.cache((temp-optimum-ACCLIMATE)/TOLERANCE)
    heat = fn.cache(choose(below(relative,0),0-relative,relative))
    low = fn.cache(clamp(1-oxygen/(NEED_O2*(1-.22*genes.EFFICIENT))))
    fn.assign(STRESS,clamp(.62*(heat-.55),0,1)+1.6*low+.002*mud)
    algae, plankton, litter = [shared(v) for v in (ALGAE,PLANKTON,MULM)]
    # Fry eat plankton before switching to the species' adult guild.
    food = fn.cache(plankton)
    for index, resource in [(1,algae),(4,litter),(5,plants),(7,litter)]:
        fn.assign(food,choose(all_of(is_value(KIND,index),above(MASS,.4)),resource,food))
    fn.assign(food,choose(all_of(is_hunter(KIND),above(MASS,.75)),plankton*.06,food))
    fn.assign(food,balance.food_source(fn,food,algae,plankton,litter))
    ration = fn.cache(clamp(food/17))
    patch = learning.patch_distance(fn,pos,days)
    learning.intake(fn,keeper,patch,ration)
    # Digesting a fry sustains a hunter for several days between attempts.
    # Faster growth and more powerful swimming cost energy. Greater vigilance
    # reduces foraging time and oxygen economy trades off against growth.
    fn.assign(ration,ration*(1-.07*genes.ALERT))
    cost = fn.cache(1+.09*genes.GROW+.12*genes.THRUST)
    drain = fn.cache(choose(above(FED,days),2.6,5.6)*cost)
    fn.assign(ENERGY,clamp(ENERGY + dt*(ration*10 - drain - 3*STRESS - .27*(temp-25)),0,100))
    fn.assign(HEALTH,clamp(HEALTH + dt*(2.3 - 8*STRESS - 20*low - choose(below(ENERGY,8),19,0)),0,100))
    fn.jump('fixedSize',unless=below(PRACTICE,.5))
    growth = fn.cache(GROWTH*(1+.30*genes.GROW-.12*genes.EFFICIENT))
    fn.assign(MASS,clamp(MASS + dt*growth*(1-MASS)*ration*clamp(1-STRESS),.18,1))
    fn.label('fixedSize')
    fn.assign(LABELS,read(keeper,LABELS))
    fn.assign(DANGER,ZERO)
    dying = all_of(below(PRACTICE,.5),either(above(AGE,LIFESPAN),below(HEALTH,.01)))
    pursuing = all_of(eligible(days),below(prey,530),call(187,victim))
    learning.decide(fn,keeper,pos,patch,threat,strike,prey,pursuing,either(dying,above(BITE,0)))
    lineage.log_death(fn,days,dying)
    retire(fn,keeper)
    fn.jump('survived',unless=dying)
    fn.assign(LIVE,ZERO)
    add_other(fn,keeper,LOST,1)
    set_other(fn,keeper,MULM,clamp(read(keeper,MULM)+4*MASS,0,100))
    fn.emit(context(MANAGER,virtual(821,NAME,TRUE)))
    fn.jump('end')
    fn.label('survived')
    motor.track(fn,keeper,links,victim,target,strike,threat,pursuing)
    fn.jump('noChase',unless=eligible(days))
    hunt(fn,days,dt,hiding,pos,prey,target,victim,keeper)
    fn.label('noChase')
    motor.compose(fn,keeper,links,pos)
    fn.jump('end',unless=below(PRACTICE,.5))
    fn.jump('noEggs',unless=above(INCUBATE,0))
    fn.assign(INCUBATE,clamp(INCUBATE-dt,0,20))
    fn.jump('end',unless=below(INCUBATE,.001))
    capacity = choose(lineage.ACTIVE,balance.CAPACITY,MAX_FISH)
    fn.jump('end',unless=all_of(below(read(keeper,TOTAL),capacity),above(oxygen,3.2),
                                below(call(149),clamp(.72+.29*hiding-.24*STRESS))))
    fn.jump('end',unless=either(call(144,lineage.ACTIVE),below(read(keeper,BORN)+read(keeper,PURCHASES),90000)))
    fn.jump('end',unless=spawn(fn,actors,KIND,GENERATION+1,keeper))
    add_other(fn,keeper,BORN,1)
    add_other(fn,keeper,TOTAL,1)
    fn.jump('end')
    fn.label('noEggs')
    free = below(read(keeper,TOTAL)+read(keeper,NESTS),MAX_FISH)
    nursery = either(all_of(lineage.ACTIVE,balance.space(fn,keeper)),
                     all_of(call(144,lineage.ACTIVE),free))
    ready = all_of(FEMALE_AS_BOOL,below(REST,.001),above(AGE,MATURITY),
                   above(MASS,.73),above(ENERGY,choose(lineage.ACTIVE,58,66)),above(HEALTH,70),below(STRESS,.34),
                   below(AGE,LIFESPAN*.88),nursery)
    can_nest = either(below(DANGER,.5),all_of(lineage.ACTIVE,is_hunter(KIND)))
    fn.jump('end',unless=all_of(ready,can_nest))
    fn.jump('end',unless=below(pair,2000))
    fn.assign(BROOD,ONE)
    fn.assign(motor.READY,ZERO)
    steer(fn,companion)
    fn.jump('end',unless=below(pair,choose(lineage.ACTIVE,balance.MATING_RANGE,180)))
    fn.jump('end',unless=either(call(144,is_value(KIND,5)),above(plants,12)))
    fn.jump('end',unless=call(187,father))
    genes.conceive(fn,father,days)
    fn.assign(INCUBATE,HATCH*clamp(1+(optimum-temp)*.045,.65,1.45))
    total = shared(TOTAL)
    classic_rest = PERIOD*(1+.8*clamp((total-22)/18))
    fn.assign(REST,choose(lineage.ACTIVE,balance.recovery(fn,total),classic_rest))
    fn.assign(ENERGY,ENERGY-choose(lineage.ACTIVE,17,24))
    fn.assign(BROOD,ZERO)
    add_other(fn,keeper,NESTS,1)
    fn.jump('end',unless=is_value(KIND,6))
    set_other(fn,keeper,FOAM,clamp(read(keeper,FOAM)+28,0,100))


def tick(fn):
    fn.jump('end',unless=native_fish())
    fn.jump('end',unless=call(187,MANAGER))
    now = fn.cache(TIME)
    init(fn,now)
    fn.jump('active',unless=is_value(KIND,HABITAT))
    beds.place(fn)
    fn.jump('end')
    fn.label('active')
    fn.jump('end',unless=above(LIVE,.5))
    fn.jump('aquarium',unless=call(144,IN_TANK))
    fn.assign(LAST,now)
    fn.jump('end')
    fn.label('aquarium')
    actors = fn.local('array')
    fn.jump('regular',unless=is_value(KIND,0))
    keeper_pos = vec(-900,choose(learning.EXPERIMENT,296,0),choose(learning.EXPERIMENT,494,527))
    fn.emit(call(70,keeper_pos,FALSE,variable(183,85,0,0),TRUE,member=True))
    fn.emit(call(72,FACE_TANK,TRUE,member=True))
    fn.emit(call(75,vec(.19,.19,.19),member=True))
    keys(fn,now,actors)
    fn.jump('update')
    fn.label('regular')
    animate(fn,now)
    fn.emit(call(75,call(104,ADULT*MASS),member=True))
    fn.jump('update',unless=either(above(LABELS,.5),above(INCUBATE,0)))
    symbol = fn.cache(call(158,string('*'),call(158,string('!'),string(''),above(STRESS,.5)),above(INCUBATE,0)),'str')
    caption = fn.cache(concat(label_for(fn,KIND),' F',digits(GENERATION),' / ',digits(AGE),'d ',symbol),'str')
    fn.jump('plainLabel',unless=learning.EXPERIMENT)
    job = fn.cache(call(158,string('Flee'),call(158,string('Hunt'),string('Feed'),above(PREVIOUS,2)),
                           above(PREVIOUS,4)),'str')
    inherited = call(158,string(' +Mom'),string(''),above(lineage.RECEIVED,0))
    team = call(158,string(' Press'),call(158,string(' Block'),string(''),above(motor.ROLE,1)),is_value(motor.ROLE,1))
    tutor = call(158,concat(' Tutor ',digits(motor.TEACHER)),string(''),above(motor.TEACHER,0))
    fn.assign(caption,concat(caption,' ',job,digits(ACTION),' Q',digits(UPDATES),inherited,team,tutor))
    fn.label('plainLabel')
    show_tag(fn,caption,37)
    fn.label('update')
    elapsed = fn.cache(now-LAST)
    fn.jump('render',unless=above(elapsed,.39+.1*SEED))
    fn.assign(LAST,now)
    pos = fn.cache(POSITION,'vector')
    data = scan(fn,pos,actors)
    fn.jump('resident',unless=is_value(KIND,0))
    delta = fn.cache(clamp(elapsed*RATE/DAY_SECONDS,0,.75))
    water(fn,delta)
    fn.jump('render')
    fn.label('resident')
    fn.assign(BROOD,ZERO)
    life(fn,data,pos,actors)
    fn.label('render')
    fn.jump('end',unless=is_value(KIND,0))
    panel = vec(-900,choose(learning.EXPERIMENT,296,0),562)
    fn.emit(context(variable(679),call(208,panel,FALSE,variable(183,85,0,0),TRUE,member=True)))
    display(fn,now)
    fn.label('end')


def swim(fn):
    fn.jump('stock',unless=all_of(native_fish(),above(KIND,0),below(BITE,.001),IN_TANK))
    movement(fn,KIND)
    # Scale the fresh command only once per school decision, never per frame.
    fn.jump('stock',unless=all_of(above(GROUPED,.5),call(112,LAST_UPDATE,TIME)))
    fn.assign(SPEED,clamp(SPEED*(1-.32*clamp(STRESS)+.32*DANGER),.78,3.6))
    fn.jump('freeSwim',unless=above(DANGER,1.5))
    fn.assign(SPEED,choose(is_value(KIND,AMBUSH),.65,choose(is_value(KIND,SUCTION),1.1,
                    choose(is_value(KIND,DASH),2.4,3.5))))
    fn.label('freeSwim')
    fn.assign(SPEED,SPEED*(1+.24*genes.THRUST))
    x,y,z = fn.components(GOAL)
    fn.assign(GOAL,vec(x,y,clamp(z*.32+DEPTH*.68,84,374)))
    fn.jump('stock',unless=above(DANGER+BROOD,0))
    fn.assign(GOAL,vec(clamp(AIM_X,-1030,-755),clamp(AIM_Y+motor.CURRENT,-384,384),clamp(AIM_Z,80,380)))
    motor.applied(fn)
    fn.label('stock')


def feed(fn):
    fn.jump('end',unless=all_of(native_fish(),above(KIND,0),below(BITE,.001)))
    fn.assign(ENERGY,double(100))
    fn.assign(HEALTH,clamp(HEALTH+8,0,100))
    fn.label('end')


def patch(package):
    return patch_fish(package,[(84,177,tick),(114,8226,swim),(63,990,movement_goal),
                               (49,26,feed)],lineage.PROPERTY_COUNT,True,textures=4)
