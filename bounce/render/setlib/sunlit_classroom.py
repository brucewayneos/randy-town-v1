"""Window-side classroom. Furniture positions and the open sill are shared with staging."""
import json
import math
from pathlib import Path

import sets as S
import sets_school as K

def build(rng, lk):
    layout = json.loads(Path(__file__).with_suffix(".json").read_text())
    wood = S._noise_mat("Classroom maple", "#ac754c", "#e5b881", scale=6, rough=.68, bump=.05)
    cork = S._noise_mat("Pinboard cork", "#ae794c", "#d7aa79", scale=35, bump=.12)
    floor = K.checker_mat("School linoleum", "#d4c9b9", "#ddd3c4", 2.4, rough=.55)
    cream = S._noise_mat("Warm plaster", "#d4be9f", "#e5d4b7", scale=18, rough=.84, bump=.025)
    teal = S.mat("Painted teal", "#437976")
    trim = S.mat("Window enamel", "#c9b797")
    iron = S.mat("Desk frame", "#405157")
    paper = S.mat("Notebook ivory", "#fff2cb")
    coral = S.mat("Coral book cloth", "#b45d50")
    blue = S.mat("Indigo book cloth", "#536b96")
    S.plane("Classroom floor", -55, -12, 55, 55, 0, floor)
    S.plane("School garden", -100, -90, 100, -12, -.025, S.mat("Garden lawn", "#89a665"))
    S.plane("Courtyard path", -5, -32, 5, -12, -.012, floor)
    for x,y in [(-11,-23),(12,-25),(-6,-31),(18,-34)]:
        tree = S.Batch("Courtyard tree")
        K._round_tree(tree, x,y,.85, S.mat("Leaf green", "#73955b"),wood,rng)
        tree.build()
    back = S.Batch("Teaching wall")
    for name, bounds in layout["solids"].items():
        if name.startswith("back_"):
            x0,y0,z0,x1,y1,z1 = bounds
            back.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),cream)
    for x in (-5,5):
        back.box((x,-11.78,5.5),(.18,.46,9.2),trim)
    back.box((0,-11.72,1),(10.3,.65,.18),wood)
    back.box((0,-11.72,10),(10.3,.50,.2),trim)
    back.box((-10,-11.6,5.2),(8.8,.36,5.8),wood)
    back.box((-10,-11.37,5.2),(8.45,.14,5.48),S.mat("Dry erase enamel", "#eeeede"))
    back.box((-10,-11.12,2.52),(8.7,.48,.17),iron)
    back.box((-8.8,-11.08,2.68),(.7,.13,.13),blue)
    back.box((10.5,-11.6,6),(8,.30,4.6),cork)
    for i in range(5):
        x=7.5+i*1.42
        back.box((x,-11.39,6.1+.18*math.sin(i)),(1.15,.09,2.05),paper)
        back.box((x,-11.32,6.52),(0.82,.05,.24),[teal,blue,coral][i%3])
        for j in range(3):
            back.box((x,-11.32,6.1-.18*j),(.70-.1*j,.04,.045),iron)
    lettering=K.text("3x + 4 = 12",(-10,-11.23,5.5),.75,"#274448",extrude=.008)
    S.cutaway(back.build()+[lettering],(0,-12,0),(0,1,0))
    for x in (-20,20):
        b=S.Batch("Side wall")
        b.box((x,4.5,6),(0.4,33,12),cream)
        b.box((x*.989,4.5,1.15),(.16,33,2.3),teal)
        inward = -1 if x > 0 else 1
        for j,y in enumerate((-6, 2, 10, 17)):
            b.box((x+inward*.29,y,6.3),(.18,3.55,3.9),wood)
            b.box((x+inward*.42,y,6.3),(.12,3.3,3.65),paper)
            b.box((x+inward*.51,y,7.4),(.05,2.7,.38),[coral,teal,blue,teal][j])
            for k in range(3):
                b.box((x+inward*.53,y-.72+k*.72,5.7+.17*k),(.06,.45,.65+.34*k),[blue,teal,coral][k])
        S.cutaway(b.build(),(x,0,0),(-1 if x>0 else 1,0,0))
    rear = S.Batch("Rear wall and acoustic panels")
    rear.box((0,21,6),(40,.4,12),cream)
    rear.box((0,20.76,1.2),(40,.12,2.4),teal)
    for x in (-13,-6,1,8,15):
        rear.box((x,20.73,6.2),(4.4,.2,3.8),wood)
        rear.box((x,20.55,6.2),(4.1,.14,3.55),cork)
        rear.box((x-.5,20.42,6.4),(1.45,.09,2.1),paper)
        rear.box((x+.95,20.42,6.0),(.78,.09,1.35),blue)
    S.cutaway(rear.build(),(0,21,0),(0,-1,0))
    ceiling = S.Batch("Acoustic ceiling")
    ceiling.box((0,4.5,12.22),(40,33,.4),S.mat("Ceiling tile","#ddd7ca"))
    for x in range(-18,20,4):
        ceiling.box((x,4.5,12.0),(.055,33,.045),iron)
    for y in range(-10,21,4):
        ceiling.box((0,y,12.0),(40,.055,.045),iron)
    for x in (-9,9):
        for y in (-3,10):
            ceiling.box((x,y,11.85),(4.8,1.35,.22),iron)
            ceiling.box((x,y,11.69),(4.55,1.12,.12),trim)
    S.cutaway(ceiling.build(),(0,0,12.2),(0,0,-1))
    for name,(x,y,yaw,h) in layout["seats"].items():
        b=S.Batch(name)
        b.box((x,y,h-.13),(2.5,1.85,.26),teal)
        b.box((x,y+.86,h+.95),(2.48,.2,1.9),teal)
        for dx in (-.96,.96):
            for dy in (-.62,.62):
                b.box((x+dx,y+dy,(h-.26)/2),(.15,.15,h-.26),iron)
        b.build()
        b=S.Batch("Maple desk")
        dy=y-3.3
        b.box((x,dy,2.96),(4.5,2.4,.28),wood)
        for xx in (-1.92,1.92):
            for yy in (-.92,.92):
                b.box((x+xx,dy+yy,1.42),(.18,.18,2.84),iron)
        b.box((x+.65,dy+.15,3.16),(1.15,.77,.09),coral if x<0 else blue,yaw=6)
        b.box((x-.5,dy+.25,3.17),(.75,.66,.035),paper,yaw=-9)
        b.build()
    K.area_light((0,-9,10),(9,6),490,"#ffe4c4",rot=(math.radians(-28),0,0))
    K.area_light((3,6,10),(8,8),320,"#dcecff",shadow=False)

    K.area_light((-6,14,10.7),(5,4),870,"#fff1da",rot=(math.radians(18),math.radians(-15),0))
    K.area_light((7,12,10.7),(5,4),650,"#e5eeff")
