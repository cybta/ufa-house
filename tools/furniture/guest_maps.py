"""Build original material maps for guest_bedroom.py with Python + Pillow."""
from PIL import Image, ImageDraw, ImageChops
from pathlib import Path
from math import sin, cos, pi
import random as r

r.seed(21)
out = Path(__file__).resolve().parents[2] / 'ref/Models/guest-bedroom'
out.mkdir(parents=True, exist_ok=True)


def grain(im, strength, size=None):
    noise = Image.effect_noise(size or im.size, strength).resize(im.size)
    return ImageChops.add(im, noise.convert('RGB'), offset=-128)


def branch(draw, start, end, bend, length, count, fade):
    x, y = start
    dx, dy = end[0]-x, end[1]-y
    def point(t):
        return x + dx*t + bend*sin(pi*t), y + dy*t
    stem = tuple(int(c*fade + (1-fade)*224) for c in (114, 100, 63))
    draw.line([point(i/60) for i in range(61)], stem, max(1, int(length*.013)))
    for j in range(count):
        t = (j+.35)/count
        side = (-1)**j
        a = side*r.uniform(.48, 1.21) + (dx+bend*pi*cos(t*pi))/abs(dy)*.7
        if j == count-1:
            a = dx/abs(dy)
        l = length*r.uniform(.69, 1.12)*(1-.24*t)
        px, py = point(t)
        curl = r.uniform(-.13, .13)
        width = r.uniform(.108, .185)
        def leaf(s, v):
            h = l*(curl*sin(pi*s)+width*v*sin(pi*s)**.94*(1+.06*sin(s*18)))
            return px+l*s*sin(a)+h*cos(a), py-l*s*cos(a)+h*sin(a)
        tone = r.choice([(66,82,49),(112,119,76),(140,140,96),(88,101,64),(159,151,108)])
        for half in (-1, 1):
            col = tuple(int((c+half*10)*fade+(1-fade)*226) for c in tone)
            draw.polygon([leaf(i/30, half) for i in range(31)]+[leaf(i/30,0) for i in reversed(range(31))], col)
            for i in range(2, 9):
                s = i*.09
                draw.line([leaf(s,0),leaf(s+.115,half*.89)], tuple(min(255,c+18) for c in col), 1)
        draw.line([leaf(i/25,0) for i in range(25)],stem,max(1,int(l*.009)))


wall = Image.new('RGB',(1536,2560),'#e8d7ba')
d = ImageDraw.Draw(wall)
for side in (0,1):
    def sprig(x,y,u,v,b,l,n,f):
        branch(d,(abs(1536*side-x),y),(abs(1536*side-u),v),(-1)**side*b,l,n,f)
    sprig(70,1740,510,660,90,185,17,.19)
    sprig(55,1570,640,1100,-40,170,11,.42)
    sprig(35,1720,230,610,15,262,12,.85)
    sprig(155,1320,480,905,-50,182,8,.78)
    sprig(-25,1260,140,90,-55,218,14,.86)
    if not side:
        sprig(10,660,608,312,-104,171,10,.79)
        sprig(61,520,345,17,70,202,9,.79)
    else:
        sprig(19,1005,367,590,0,165,9,.46)
        sprig(94,485,315,14,-20,214,9,.92)
cloth = Image.new('RGB',(1024,1024),'#f8ebd6')
d = ImageDraw.Draw(cloth)
for i in range(3):
    for j in range(3):
        x,y = i*341+168,j*341+320
        sign = (-1)**(i+j)
        branch(d,(x,y),(x+34*sign,y-239),-40*sign,104,8,.92)
        branch(d,(x,y-26),(x-93*sign,y-135),16*sign,69,6,.48)
        branch(d,(x,y-8),(x+100*sign,y-105),-18*sign,60,5,.82)
for im,name in [(wall,'Laurel'),(cloth,'Sprigs')]:
    for scale,level in [(56,4),(12,6),(4,6),(1,7)]:
        im = grain(im,level,(im.width//scale,im.height//scale))
    im.save(out/(name+'.jpg'), quality=93)
oak = Image.new('RGB',(512,1024),'#a46537')
for size in [(24,3),(130,9),(480,31),(512,1024)]:
    oak = grain(oak,9,size)
oak.save(out/'Oak.jpg',quality=92)
linen = Image.new('RGB',(512,512),'#dedad3')
d = ImageDraw.Draw(linen)
for i in range(0,512,4):
    for j in range(0,512,4):
        c = r.randint(155,212)
        d.rectangle((i,j,i+1,j+2),(c,c,c))
linen = grain(linen,16)
for color in ('d9bea1','fff3df','829065','e5c6a9'):
    ImageChops.multiply(linen, Image.new('RGB',linen.size,'#'+color)).save(
        out/('Weave'+color+'.jpg'),quality=94)
