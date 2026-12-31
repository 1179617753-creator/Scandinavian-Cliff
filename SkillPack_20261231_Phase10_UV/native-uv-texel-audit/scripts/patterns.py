"""Draw original calibration data at native resolution. Pillow only; no external art."""
from PIL import Image, ImageDraw
from pathlib import Path


def make(out):
    out=Path(out)
    for channel,colors in [
        ('arc', ('#B4E0DE','#79BCC0','#427787','#FCF5D8','#ED7851')),
        ('screen', ('#CCDBEC','#93ADCA','#38536E','#F1F3EA','#DA714D')),
        ('trim', ('#E9AE63','#CE874C','#88542F','#FFF1CB','#476681'))]:
        im=Image.new('RGB',(2048,2048),colors[0])
        d=ImageDraw.Draw(im)
        # 64 px = 125 mm at 512 px/m. The glyph points to +U, its spur to +V.
        for y in range(0,2048,64):
            for x in range(0,2048,64):
                if (x//64+y//64)%2:
                    d.rectangle((x,y,x+63,y+63),fill=colors[1])
                if (y//64)%4==0 and (x//64)%4==0:
                    d.line((x+12,y+12,x+12,y+32,x+48,y+32),fill=colors[2],width=3)
                    d.polygon([(x+50,y+32),(x+40,y+26),(x+40,y+38)],fill=colors[2])
                else:
                    d.line((x+30,y+32,x+34,y+32),fill=colors[3])
                    d.line((x+32,y+30,x+32,y+34),fill=colors[3])
        for i in range(0,2048,256):
            d.line((i,0,i,2047),fill=colors[2],width=2)
            d.line((0,i,2047,i),fill=colors[2],width=2)
            d.line((i+2,0,i+2,2047),fill=colors[3])
        if channel=='trim':
            # Long horizontal trims occupy the same V rows for all four blades.
            # V=0 is the bottom row in Blender.
            for k,(v,h) in enumerate(((80,41),(190,143),(400,41),(510,143),(720,41))):
                y=2048-v-h
                d.rectangle((0,y-24,2047,y+h+23),fill=('#DA8B45','#E1A759','#845031','#A16747','#614140')[k])
                for offset in (4,10,h-6):
                    d.line((0,y+offset,2047,y+offset),fill=colors[3] if offset==4 else colors[2],width=3)
                for x in range(0,2048,64):
                    d.line((x,y+16,x,y+h-12),fill=colors[2],width=1)
                    if k in (0,1):
                        d.polygon([(x+22,y+16),(x+34,y+21),(x+22,y+26)],fill=colors[3])
            d.rectangle((0,0,2047,2048-900),fill='#436F81')
            for x in range(0,2048,8):
                d.line((x,0,x,2048-900),fill='#497488')
            for x in range(0,2048,64):
                d.line((x,0,x,2048-900),fill='#6F9AAA',width=2)
            for y in range(0,1100,64):
                d.line((0,y,2047,y),fill='#335669',width=2)
        im.save(out/(channel+'_2k.png'))
