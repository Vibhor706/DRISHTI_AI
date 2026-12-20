"""Compose only the synthetic browser captures from qa/capture.cjs."""
from pathlib import Path
import av
from PIL import Image, ImageDraw, ImageFont
from matplotlib.font_manager import findfont, FontProperties

root = Path("out/tour")
dest = Path("out/Drishti-Demo.mp4")
fps = 20
cyan = "#61def9"
white = "#f0f7ff"
muted = "#afc6da"


def font(size, bold=False):
    return ImageFont.truetype(findfont(FontProperties(family="DejaVu Sans",weight="bold" if bold else "normal")),size)


def series(letter, start, stop, step=1):
    return [letter + str(i) for i in range(start, stop, step)]


scenes = [
 ("THE PROBLEM","Behind\nthe bus","A rider and a student\ncan both be looking\nand still miss each\nother.",["home"]),
 ("REVIEW","One camera,\ntwo paths","The rider approaches.\nThe pedestrian starts\nto cross. The bus sits\nbetween them.",series("r",0,16)),
 ("WARN","Why warn\nnow?","The bus blocks the\nview. The rider could\narrive while the walker\nis still in the lane.",["why"]),
 ("REVIEW","The view\nopens","Watch the sign switch\noff. No alert makes\nno claim about road\nconditions.",series("r",14,45)),
 ("WHAT-IF","Move only\nthe bus","Keep both paths fixed.\nChange the distance\nfrom the crossing to\nthe bus stop.",series("s",2,13)),
 ("WHAT-IF","Compare\nthe views","The line models the\nrider’s view.\nWith the stop farther\nback, the view opens\nearlier here.",series("t",0,41,2)),
 ("TRADE-OFF","A longer\nwalk","More visibility may\nmean a longer walk.\nAn engineer must\ncheck access and\nactual behaviour.",["trade"]),
 ("EVIDENCE","Count the\nmisses","In these synthetic\ncases, fewer false\nalerts came with more\nmissed hidden\nconflicts.",["proof"]),
 ("NEXT STEP","Test near\nKIET","Seek permission.\nMeasure the crossing.\nCollect independent\nlabels. Study results\nwithout a public sign.",["end"])
]

def compose(index, name):
    tag,title,body,_=scenes[index]
    im=Image.new("RGB",(1920,1080),"#07111e")
    d=ImageDraw.Draw(im)
    d.text((68,59),"Drishti",font=font(47,True),fill=white)
    d.text((269,80),"KIET   /   GHAZIABAD     •     PROPOSED PILOT",font=font(21,True),fill=muted)
    d.rounded_rectangle((1450,63,1854,125),radius=30,fill="#103645")
    d.text((1652,94),"SYNTHETIC   /   LOGIC DEMO",font=font(22,True),fill=cyan,anchor="mm")
    d.line((67,162,1853,162),fill="#2b465d",width=2)
    d.text((68,272),tag,font=font(26,True),fill=cyan)
    d.multiline_text((65,333),title,font=font(56,True),fill=white,spacing=7)
    d.multiline_text((68,523),body,font=font(31),fill=muted,spacing=14)
    for line in body.splitlines():
        assert d.textlength(line,font=font(31)) < 385,line
    snap=Image.open(root/(name+".png")).convert("RGB")
    assert snap.size==(1366,780)
    d.rounded_rectangle((476,186,1865,989),radius=18,fill="#102338",outline="#31506b",width=2)
    im.paste(snap,(488,198))
    for j in range(len(scenes)):
        x=68+j*42
        d.rounded_rectangle((x,929,x+32,936),radius=3,fill=cyan if j<=index else "#30465b")
    d.text((68,972),"Edited replay • slowed down",font=font(24),fill=muted)
    return av.VideoFrame.from_image(im)


with av.open(str(dest),"w",options={"movflags":"+faststart"}) as out:
    stream=out.add_stream("libx264",rate=fps)
    ctx=stream.cctx
    ctx.width,ctx.height,ctx.pix_fmt=1920,1080,"yuv420p"
    ctx.options={"preset":"veryfast","crf":"17","threads":"3"}
    for i,(*_,names) in enumerate(scenes):
        for j,name in enumerate(names):
            frame=compose(i,name)
            count=10*fps
            for k in range(count*j//len(names),count*(j+1)//len(names)):
                frame.pts=i*count+k
                for packet in stream.encode(frame):out.mux(packet)
    for packet in stream.encode():out.mux(packet)
print(dest)
