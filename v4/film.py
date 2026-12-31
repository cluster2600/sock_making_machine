"""Caption the workstation render and emit a synchronised loop-ownership trace."""
import math
from pathlib import Path
import sys
from PIL import Image, ImageDraw

import program
from movie import BG, WHITE, MINT, MUTED, LINE, GOLD, RED, BLUE, captures, encode, font

# Hold important handoffs long enough to read at 24 fps.
STEPS = {
    "comb": (7, "Ready to start", "Both yarns are threaded and clamped. The starter comb rises inside the cylinder to support the first loops."),
    "cast": (2, "Cast on", "The guide lays blue-grey yarn across alternating beds. Each catch is confirmed before the next position."),
    "draw": (5, "Draw down", "The comb pulls the first edge down while the next rounds trap the yarn tail."),
    "cuff": (2, "Knit the cuff", "42 vertical needles and 42 horizontal ribber needles share the stitches for ten rounds of ribbing."),
    "withdraw": (5, "Free the comb", "Take-down holds the cuff while the starter withdraws."),
    "widen": (1, "Widen the ribs", "The brass shuttle takes a loop from the horizontal ribber. The cylinder hook catches it before the shuttle lets go."),
    "leg": (1, "Knit the leg", "One ribber needle in each group of six keeps the wide ribs running down the leg."),
    "clear": (1, "Empty the ribber", "Move the last 14 ribber loops to the cylinder so the picker can reach the heel needles."),
    "park": (3, "Park the ribber", "Lift the empty dial and check that the picker has a clear path."),
    "red_heel": (45, "Select red", "Clamp the blue yarn and engage the red feed."),
    "heel": (1, "Turn the heel", "Keep the back 42 needles raised. Shorten the rows at alternate ends until 14 needles remain in work."),
    "join": (19, "Rejoin the heel", "Lower corners 1 and 42, then return the held back loops."),
    "index": (4, "Reset the cam", "Lift the feeder before repositioning the cam."),
    "restore": (3, "Bring back the dial", "The ribber returns to take seven instep loops."),
    "instep": (1, "Reverse the tool", "This time the vertical needle gives up its loop. The shuttle lifts it to the horizontal ribber hook."),
    "blue_foot": (43, "Back to blue", "Clamp red and restart the blue-grey feed."),
    "foot": (1, "Knit the foot", "Seven ribber needles shape the instep. The sole stays plain as the roller regulates yarn payout."),
    "plain": (1, "Finish the ribs", "Return the seven instep loops to the cylinder. Every slot now has a live loop for the toe."),
    "plain_round": (5, "One plain round", "Complete the foot on the cylinder."),
    "red_toe": (42, "Red toe", "Hold the back needles and select red."),
    "toe": (1, "Shape the toe", "Narrow to 16 working needles. Return 13 and 30 at one stop, then widen one needle at a time."),
    "exit": (32, "Restore all loops", "Lower corner 42 and the back half. Keep all 84 loops in order for pickup."),
    "pickup": (5, "Capture the toe", "An indexed ring lowers 84 hooks. The cylinder keeps the loops until every pickup is confirmed."),
    "lift": (5, "Lift the ring", "Secure the tail and cut the feed. The next view shows the ring at the linking station."),
    "dock": (82, "Match the halves", "The ring has two sets of 42 hooks. The first loop must meet the last, and the second must meet the next to last."),
    "fold": (4, "Fold 180 degrees", "The rear half swings over the front. Check the alignment of all 42 pairs before sewing."),
    "link": (3, "Link the toe", "The head stitches through both loops of each pair. A missing stitch confirmation stops the sequence."),
    "lock": (6, "Lock the seam", "Secure the last stitch and trim the tail. The ring holds the sock until the seam check passes."),
    "eject": (56, "Release", "All 42 pairs are joined. The carrier can let go."),
    "delivery": (3, "Discharge", "The finished shape is shown separately. A simulated bin sensor confirms the sock has cleared the machine."),
    "done": (118, "One sock", "One automatic cycle from pre-threaded yarn. The model assumes each loop is caught and each stitch holds."),
}


def duration(s):
    if s["shot"]=="transfer":
        return 9
    if s["shot"]=="pick" and s["chapter"]=="toe" and s["event"]==27:
        return 2
    return STEPS[s["chapter"]][0]


def caption(pic, frames, i):
    assert pic.size == (1120,900)
    img=Image.new("RGB",(1600,900),BG)
    img.paste(pic)
    d=ImageDraw.Draw(img)
    s=frames[i]
    ch=s["chapter"]
    owners=s["owners"]
    _, title, text=STEPS[ch]
    close=ch in ("dock","fold","link","lock","eject")
    if s["shot"]=="bed":
        text="The drive stays still during each transfer. Gold marks the ribber loops. Blue marks the cylinder loops."
    if ch=="heel" and s["event"]>=29:
        title,text="Widen the heel","Lower needle 29, knit across, then return 14. Leave both corners for the automatic join."
    if ch=="toe" and s["event"]>=27:
        title,text="Two at one stop","Return 13 and 30 before reversing. Widen to 41 working needles and leave 42 raised."

    def label(x,y,t,size,c=WHITE,face="mono",anchor="lt"):
        style=font(size,face)
        bounds=d.textbbox((1120+x,y),t,font=style,anchor=anchor)
        assert bounds[0]>=1120 and bounds[2]<1600,(t,bounds)
        d.text((1120+x,y),t,font=style,fill=c,anchor=anchor)

    def rule(y):
        d.line((1155,y,1565,y),LINE,2)

    label(35,36,"NISSEN   /   V4",20,GOLD)
    label(445,36,"ISAAC SIM",19,MUTED,anchor="rt")
    rule(78)
    tag="LINKER CUTAWAY" if close else "TRANSFER CUTAWAY" if s["shot"]=="transfer" else "AUTOMATIC CYCLE"
    label(35,107,tag,18,MINT)
    label(34,150,title,43 if len(title)<17 else 39,WHITE,"bold")
    y=217
    line=""
    for word in text.split()+[None]:
        if not word or font(24,"").getlength(line+" "+word)>408:
            label(35,y,line,24,MUTED,"")
            y+=31
            line=""
        if word:
            line=(line+" "+word).strip()
    assert y<=372, (i,text)
    if ch in ("done","delivery"):
        for k,(name,val) in enumerate([("Cast on","84 loops"),("Transfers","56 moves"),("Seam","42 pairs")]):
            y=412+88*k
            rule(y-23)
            label(35,y,name,25,MUTED,"")
            label(445,y,val,26,MINT,anchor="rt")
    elif close:
        n=s["linked"]
        label(35,402,"PAIRED LOOPS",17,MUTED)
        label(445,398,f"{n} / 42",22,MINT,anchor="rt")
        for k in range(42):
            x=1164+19.55*(k%21)
            y=465+80*(k//21)
            c=MINT if k<n else RED
            if k<n:
                d.line((x,y,x,y+31),MINT,5)
            for h in (y,y+31):
                d.ellipse((x-6,h-6,x+6,h+6),fill=c if k<n else BG,outline=c,width=2)
        label(35,630, f"Joined   {n} + {85-n}" if n else f"Fold     {180*s['fold']:.0f}°",22,GOLD)
    else:
        for n,owner in enumerate(owners,1):
            angle=math.pi+(n-.5)*math.tau/84
            x,y=1360+119*math.cos(angle),503-119*math.sin(angle)
            c={"C":BLUE,"D":GOLD,"T":MINT,"-":LINE,"P":RED}[owner]
            if n in s["held"]:
                c=LINE
            if n==(s["slot"] or s["pick"]):
                d.ellipse((x-8,y-8,x+8,y+8),WHITE)
            d.ellipse((x-3.5,y-3.5,x+3.5,y+3.5),c)
        if s["direction"]:
            number,unit=f"#{s['slot']:02}","TO DIAL" if s["direction"]=="C>D" else "TO CYLINDER"
        elif s["event"]:
            number,unit=f"#{s['pick']:02}", "PICKER"
        elif ch in ("pickup","lift"):
            number,unit=str(owners.count("P")),"CAPTURED"
        elif ch in ("comb","cast","draw"):
            number,unit=str(s["cast"]),"CAST ON"
        else:
            number,unit=str(s["rounds"]),"ROUNDS"
        label(240,462,number,42,WHITE,anchor="mt")
        label(240,521,unit,18,MUTED,anchor="mt")
        label(35,650,f"Cylinder {owners.count('C')}",19,BLUE)
        label(445,650,f"Ribber {owners.count('D')}",19,GOLD,anchor="rt")
    rule(696)
    for j,(name,value) in enumerate([("PICKS",s["picks"]),("MOVES",s["moved"]),("LINKS",s["linked"])]):
        label(35+146*j,723,name,18,MUTED)
        label(35+146*j,758,str(value),32)
    rule(813)
    label(35,844,"SIMULATED FEEDBACK",16,MUTED)
    label(445,844,"COMPLETE" if s["discharged"] else "RUNNING",16,MINT,anchor="rt")
    d.rectangle((1120,893,1120+479*(i+1)/len(frames),899),fill=GOLD)
    return img


def main(folder,out):
    frames=program.run()
    indices=captures(folder,frames)
    cuts,cues,elapsed=[],[],0
    fields="chapter,action,cast,direction,slot,stroke,moved,rounds,picks,passes,fold,linked,lock,owners,checks,discharged"
    for i,s in enumerate(frames):
        if i in indices:
            source=i
        if not i or s["chapter"]!=frames[i-1]["chapter"]:
            cuts.append((elapsed,STEPS[s["chapter"]][1]))
        cues.append((i,source,elapsed,*(s[k] for k in fields.split(","))))
        elapsed+=duration(s)
    poster=next(i for i,s in enumerate(frames) if s["linked"]==21)
    encode(folder,out,frames,cuts,cues,elapsed,"usd_frame,render_frame,film_frame,"+fields,caption,duration,poster,crf=22)


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
