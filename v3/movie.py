"""Caption the Isaac Sim captures on macOS and export a frame-accurate cue sheet."""
import csv
from functools import cache
import json
import math
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont
import cycle

FPS = 24
BG, WHITE, MUTED, LINE = "#0C202B", "#FFF9ED", "#ABC0C9", "#304956"
MINT, GOLD, RED, BLUE = "#77E0C2", "#FFCA72", "#FF7059", "#90B3E9"
COPY = {
    "cast": ("Cast on", "Thread the blue-grey yarn. Cast on by hand and set up the ribber and fabric weights."),
    "cuff": ("Knit the cuff", "The drive turns the cam ring. The ribber works with the cylinder to form a stretchy cuff."),
    "transfer": ("Set the ribs", "Pause the drive. Transfer loops by hand to change from cuff ribbing to wider leg ribs."),
    "leg": ("Build the leg", "Each turn adds a round. Watch the blue-grey tube grow below the cylinder."),
    "park": ("Prepare the heel", "Move the loops off the ribber. Park it above the cylinder and hold the back 42 needles."),
    "red_heel": ("Select red", "The feeder switches yarn. The back half of the sock will wait while the front forms the heel."),
    "join": ("Join the heel", "Return corner needles 1 and 42. Bring the back loops into work and reset the ribber for the instep."),
    "blue_foot": ("Back to blue", "The feeder selects blue-grey. The cam can now make full turns again."),
    "foot": ("Knit the foot", "Keep the ribs on the instep and knit the sole plain. The dancer roller helps regulate yarn feed."),
    "plain": ("Clear the ribber", "Transfer the remaining rib stitches by hand and lift the ribber clear of the picker."),
    "plain_round": ("One plain round", "Finish the foot in blue-grey."),
    "red_toe": ("Select red", "Switch to the toe yarn. Hold the back half again for the second pocket."),
    "exit": ("Secure the toe", "Return needle 42 and the back loops. Use waste yarn to keep the live stitches safe for removal."),
    "finish": ("Graft by hand", "Take the sock off the cylinder and sew the live loops together. The release view shows the intended shape."),
    "done": ("One sock", "The red heel and toe are shaped by short rows. The final seam still needs a person."),
}


def caption(s):
    ch, n = s["chapter"], s["event"]
    if ch == "foot" and s["foot"] > .33:
        if s["foot"] <= .59:
            return "Extra drag", "A simulated tug lifts the roller. The controller feeds more yarn to bring it back towards centre."
        return "Feed settles", "The extra drag ends. Watch the roller return to the dashed centre line as the foot grows."
    if ch not in ("heel", "toe"):
        return COPY[ch]
    if ch == "heel":
        if n == 1:
            return "Lift an edge", "The cam stops. The picker grips needle 42, lifts it out of work and retracts before the cam moves."
        if n <= 18:
            return "Turn the heel", "Knit across and reverse. At each stop, lift one needle at the opposite edge to shorten the next row."
        if n <= 28:
            return "Narrow the heel", "The held loops stay on their needles. Keep shortening the rows until only needles 15 to 28 work."
        if n <= 30:
            return "Return one", "Lower needle 29 and knit across. At the next stop, lower 14. Each new row reaches one stitch farther."
        return "Widen the heel", "Alternate left and right to deepen the pocket. Leave the two corner needles up for the operator."
    if n <= 12:
        return "Shape the toe", "Repeat the alternating lifts. The toe needs a slightly wider turning point than the heel."
    if n <= 26:
        return "Narrow the toe", "Stop with 16 working needles, from 14 to 29. The heel narrowed to 14 working needles."
    if n == 27:
        return "Two at one stop", "Lower 13, then 30. The cam stays still between these two picks. Only then does knitting resume."
    return "Widen the toe", "Return one needle per stop for the remaining rows. Leave needle 42 up for removal."


def repeats(s):
    if s["event"]:
        return 3 if s["shot"] == "pick" else 1
    if s["chapter"] == "plain_round":
        return 6
    return 2 if s["action"] == "round" else 3


@cache
def font(size, face):
    root = Path("/System/Library/Fonts")
    name = "Menlo.ttc" if face == "mono" else "Supplemental/Arial" + (" Bold" if face else "") + ".ttf"
    return ImageFont.truetype(str(root / name), size)


def compose(pic, frames, i):
    assert pic.size == (1120, 900)
    img = Image.new("RGB", (1600, 900), BG)
    img.paste(pic)
    d = ImageDraw.Draw(img)
    s = frames[i]
    ch, auto = s["chapter"], s["mode"] == "auto"

    def label(x, y, text, size, color=WHITE, face="", anchor="lt"):
        f = font(size, face)
        box = d.textbbox((1120+x, y), text, font=f, anchor=anchor)
        assert box[0] >= 1120 and box[2] < 1600, (i, text, box)
        d.text((1120+x, y), text, font=f, anchor=anchor, fill=color)

    def rule(y):
        d.line((1156,y,1564,y), LINE, 2)

    label(36, 35, "NISSEN   /   V3", 20, GOLD, "mono")
    label(444, 35, "ISAAC SIM", 19, MUTED, "mono", "rt")
    rule(77)
    color = MINT if auto else GOLD
    mode = "AUTOMATIC" if auto else "FINISHED VIEW" if ch == "done" else "OPERATOR"
    d.ellipse((1156,109,1168,121), fill=color)
    label(61, 106, mode, 19, color, "mono")
    title, desc = caption(s)
    label(35, 151, title, 47, WHITE, "bold")
    line, y = "", 222
    for word in desc.split() + [None]:
        if not word or font(24,"").getlength(line+" "+word) > 408:
            label(36, y, line, 24, MUTED)
            y += 32
            line = ""
        if word:
            line = (line+" "+word).strip()
    assert y <= 382, (i, desc)

    if ch == "foot":
        label(36, 403, "ROLLER POSITION   /   MODEL", 18, MINT, "mono")
        for x in range(1156,1560,16):
            d.line((x,530,x+8,530),MUTED,2)
        for j in range(max(1,i-80),i+1):
            x=1562-(i-j)*5
            if frames[j]["drag"]:
                d.rectangle((x-4,454,x,607), "#4E4032")
        pts=[(1562-(i-j)*5,530-550*(frames[j]["tension"]-.5)) for j in range(max(0,i-80),i+1)]
        d.line(pts,MINT,4)
        x,y=pts[-1]
        d.ellipse((x-6,y-6,x+6,y+6),fill=MINT)
        label(36,638, "Gold band = simulated drag", 21, GOLD)
    elif ch in ("finish", "done"):
        for j,(metric,value) in enumerate([("Cuff + leg", "10 + 22"), ("Foot + plain", "24 + 1"), ("Yarn changes", "3")]):
            y=410+j*88
            rule(y-24)
            label(36,y+5,metric,27,MUTED)
            label(444,y,value,35,MINT,"mono","rt")
    else:
        held = set(s["held"])
        active = [n for n in range(1,85) if n not in held]
        for n in range(1,85):
            phi = math.pi+(n-.5)*math.tau/84
            x, y = 1360+119*math.cos(phi), 503-119*math.sin(phi)
            c = MUTED if n in held else MINT
            if n == s["pick"]:
                d.ellipse((x-9,y-9,x+9,y+9),fill=GOLD)
            else:
                d.ellipse((x-3.1,y-3.1,x+3.1,y+3.1),fill=c if n not in held else BG,outline=c)
        if s["event"]:
            label(240,463, f'#{s["pick"]:02}',40,GOLD,"mono","mt")
            label(240,519, ("PASS "+s["side"] if s["side"] else s["action"]).upper(),19,WHITE,"mono","mt")
        else:
            label(240,463, str(len(active)),40,MINT,"mono","mt")
            label(240,519,"IN WORK",19,WHITE,"mono","mt")
        label(36,651,f"Work {active[0]}–{active[-1]}",20,MINT,"mono")
        label(444,651,f"Held {len(held)}",20,MUTED,"mono","rt")
    rule(696)
    for j, (key, name) in enumerate([("rounds","ROUNDS"),("picks","PICKS"),("passes","PASSES")]):
        x=36+146*j
        label(x,723,name,17,MUTED,"mono")
        label(x,757,str(s[key]),32,WHITE,"mono")
    rule(812)
    label(36,843,"KINEMATIC MODEL",17,MUTED,"mono")
    yarn = "HAND FINISH" if ch in ("finish","done","exit") else "BLUE-GREY" if s["yarn"]=="blue" else "RED YARN"
    label(444,843,yarn,17,GOLD if yarn=="HAND FINISH" else BLUE if yarn=="BLUE-GREY" else RED,"mono","rt")
    d.rectangle((1120,893,1120+479*(i+1)/len(frames),899),fill=GOLD)
    return img


def captures(folder, frames):
    info = json.loads((folder/"info.json").read_text())
    assert not info["preview"] and info["frames"] == len(frames)
    with (folder/"captures.csv").open() as f:
        rows = list(csv.DictReader(f))
    indices = [int(row["index"]) for row in rows]
    assert len(indices) == info["captures"] and indices == sorted(set(indices))
    assert indices[0] == 0 and indices[-1] == len(frames)-1
    for row, i in zip(rows, indices):
        assert abs(float(row["kit_timecode"])-i) < .01
        assert abs(float(row["cam_degrees"])-frames[i]["cam"]) < .001
        for key in ("chapter", "picks", "passes", "yarn"):
            assert row[key] == str(frames[i][key])
    assert all(i in indices for i in range(1,len(frames)) if frames[i]["picks"] != frames[i-1]["picks"])
    return set(indices)


def make_movie(folder, out):
    frames = cycle.run()
    indices = captures(folder, frames)
    cuts, cues, elapsed = [], [], 0
    for i, s in enumerate(frames):
        if i in indices:
            source = i
        if not i or s["chapter"] != frames[i-1]["chapter"]:
            chapter = {"heel":"Turn the heel","toe":"Shape the toe"}.get(s["chapter"],caption(s)[0])
            cuts.append((elapsed,chapter))
        elif s["event"] != frames[i-1]["event"] and (s["chapter"],s["event"]) in (("heel",29),("toe",27)):
            cuts.append((elapsed,caption(s)[0]))
        elif s["drag"] and not frames[i-1]["drag"]:
            cuts.append((elapsed,"Simulated yarn drag"))
        cues.append((i,source,elapsed,s["chapter"],s["mode"],s["yarn"],s["event"],s["action"],
                     s["pick"],s["rounds"],s["picks"],s["passes"],round(s["cam"],3),
                     round(s["tension"],5),s["drag"],round(s["feed"],5)))
        elapsed += repeats(s)
    header = "usd_frame,render_frame,film_frame,chapter,mode,yarn,stop,action,needle,rounds,picks,passes,cam_degrees,roller,drag,feed"
    encode(folder,out,frames,cuts,cues,elapsed,header,compose,repeats,567)


def encode(folder,out,frames,cuts,cues,elapsed,header,panel,duration,poster,crf=18):
    meta = folder/"chapters.txt"
    with meta.open("w") as f:
        print(";FFMETADATA1",file=f)
        for (start,title), (end,_) in zip(cuts, cuts[1:]+[(elapsed,"")]):
            print(f"[CHAPTER]\nTIMEBASE=1/{FPS}\nSTART={start}\nEND={end}\ntitle={title}",file=f)
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1600x900",
           "-r",str(FPS),"-i","pipe:0","-i",str(meta),"-map_chapters","1","-an","-c:v","libx264",
           "-preset","fast","-crf",str(crf),"-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for i, source, *_ in cues:
            if i == source:
                path = folder/f"f{i:04}.png"
                with Image.open(path if path.exists() else path.with_suffix(".jpg")) as pic:
                    view = panel(pic,frames,i)
                if i == poster:
                    view.save(out.with_name("preview.jpg"),quality=92)
                pixels = view.tobytes()
            for _ in range(duration(frames[i])):
                enc.stdin.write(pixels)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("FFmpeg failed")
    with out.with_suffix(".csv").open("w", newline="") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(header.split(","))
        writer.writerows(cues)
    print(sum(i==src for i,src,*_ in cues), "captures,", elapsed, "video frames,", elapsed/FPS, "seconds")


if __name__ == "__main__":
    make_movie(Path(sys.argv[1]),Path(sys.argv[2]))
