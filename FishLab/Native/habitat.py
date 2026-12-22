"""Submerged and floating plant beds, physical cover and local water gradients."""
from build_school import TIME, above, below, choose, clamp, sin, vec
from fish_kismet import call, context, double, variable
from fish_state import (
    ALGAE, PLANTS, ENERGY, PICK, SHELTER, FALSE, TRUE, FACE_TANK,
    FOAM, AIM_X, AIM_Y, AIM_Z, DEPTH, MASS, is_value, read, set_other,
)
from genetics import ACTIVE
import adaptation as motor

# The camera looks along the aquarium depth. Larger Y projects left.
# Art, depth, horizontal position, maximum size, resource, surface anchored.
BEDS = (
    (9,-857,-318,.80,PLANTS,False),
    (10,-857,301,.57,ALGAE,False),
    (11,-857,119,.53,SHELTER,False),
    (15,-786,-384,.97,PLANTS,False),
    (16,-799,-218,.84,PLANTS,False),
    (17,-812,-144,.64,ALGAE,False),
    (18,-808,-55,.46,ALGAE,False),
    (16,-781,44,.62,PLANTS,False),
    (17,-798,195,.81,ALGAE,False),
    (15,-793,365,.98,PLANTS,False),
    (18,-956,255,.40,ALGAE,False),
    (18,-950,-272,.41,ALGAE,False),
    (19,-812,-295,.66,PLANTS,True),
    (19,-815,57,.46,PLANTS,True),
    (16,-810,324,.72,PLANTS,False),
    (17,-797,-359,.72,ALGAE,False),
)


def initialize(fn, serial):
    fn.assign(PICK,serial)
    for i,(_,depth,y,size,_,surface) in enumerate(BEDS,1):
        label = 'bed'+str(i)
        fn.jump(label,unless=is_value(PICK,i))
        for prop,value in [(AIM_X,depth),(AIM_Y,y),(MASS,size),(DEPTH,int(surface))]:
            fn.assign(prop,double(value))
        fn.label(label)
    fn.assign(ENERGY,double(52))


def refresh(fn, other, index):
    value = fn.cache(PLANTS)
    for i,(_,_,_,_,resource,_) in enumerate(BEDS,1):
        if resource!=PLANTS:
            fn.assign(value,choose(is_value(index,i),resource,value))
    set_other(fn,other,ENERGY,value)


def place(fn):
    scale = fn.cache(MASS*(.54+.006*ENERGY))
    sway = fn.cache(sin(48*TIME+PICK*53))
    y = fn.cache(AIM_Y+scale*6*sway)
    z = fn.cache(choose(above(DEPTH,.5),561-84*scale+4*sway,101*scale-6))
    fn.emit(call(70,vec(AIM_X,y,z),FALSE,variable(183,85,0,0),TRUE,member=True))
    fn.emit(call(72,FACE_TANK,TRUE,member=True))
    fn.emit(call(75,vec(scale,scale,scale*(1+.025*sway)),member=True))
    fn.emit(context(variable(679),call(211,FALSE,FALSE,member=True)))


def local(fn, keeper, pos, days, plants, temp, oxygen, mud, hiding):
    # Warm left shallows, cool planted bank, shaded roots and a tidal channel.
    _,y,z = fn.components(pos)
    fn.assign(motor.REFUGE_Y,choose(below(y,-92),-275,choose(above(y,218),310,118)))
    fn.jump('uniform',unless=ACTIVE)
    shallow = fn.cache(clamp((y+345)/690))
    season = fn.cache(sin(4*days-40))
    light = fn.cache(.5+.5*sin(360*days-65))
    low = fn.cache(clamp((245-z)/136))
    edge = fn.cache(clamp((y*y-6000)/78000))
    left = fn.cache(clamp(read(keeper,ALGAE)/80))
    right = fn.cache(clamp(plants/80))
    foliage = fn.cache(choose(above(y,0),left,right))
    root_y = fn.cache(choose(below(y,-120),-295,57))
    roots = fn.cache(clamp((z-325)/72)*clamp(1-(y-root_y)*(y-root_y)/13225))
    rocks = fn.cache(low*clamp(1-(y-118)*(y-118)/12321)*read(keeper,SHELTER)/100)
    cover = fn.cache(clamp(.09+low*(.23+.68*edge)*foliage+.58*roots*right+.6*rocks+.002*read(keeper,FOAM)))
    fn.assign(hiding,clamp(.24*hiding+.76*cover))
    fn.assign(temp,clamp(temp+season*1.38+1.9*(shallow-.5)+.8*(light-.5)-.8*cover,16,36))
    fn.assign(oxygen,clamp(oxygen+(.92*light-.36)*foliage-.011*mud*low+.44*(1-low),0,12))
    fn.assign(motor.CURRENT,32*sin(days*19+z*.54)*(1-.76*cover))
    fn.label('uniform')
    fn.assign(motor.LOCAL_COVER,hiding)
    fn.assign(motor.LOCAL_TEMP,temp)
    fn.assign(motor.LOCAL_O2,oxygen)
