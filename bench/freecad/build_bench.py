#!/usr/bin/env python3
"""Gustav Nissen three-needle test bench -- parametric FreeCAD model.

Run:  freecadcmd bench/freecad/build_bench.py
Outputs (bench/out/): bench.FCStd, STEP assembly + 3 twin poses, print STLs.

All machine dimensions are ASSUMED placeholders (the Nissen has not been
measured; see Nissen.pdf section 04). Edit PARAMS below after measuring a
spare needle: pitch P, shank width/thickness, work/hold stroke.
Axes: X tangential (needle pitch), Y radial (front/gripper = -Y), Z up.
Units: mm.
"""
import json, math, os, sys

import FreeCAD
import Part

HERE = os.path.dirname(os.path.abspath(globals().get("__file__", "bench/freecad/build_bench.py")))
OUT = os.path.join(HERE, "..", "out")
STL = os.path.join(OUT, "stl")
STEP = os.path.join(OUT, "step")
for d in (OUT, STL, STEP):
    os.makedirs(d, exist_ok=True)

# ---------------------------------------------------------------- parameters
# ASSUMED defaults -- replace with caliper measurements of a spare needle.
P = {
    "pitch": 4.5,          # slot pitch at rim; 2*R*sin(pi/84), R unknown (~60 -> 4.49)
    "needle_w": 2.2,       # shank tangential width
    "needle_t": 1.1,       # shank radial thickness
    "stroke": 8.0,         # work -> hold vertical travel (assumed)
    "finger_t": 1.6,       # gripper finger thickness (tangential) -- key variable
    "pad_t": 0.4,          # silicone pad thickness per jaw
    "slot_clr_x": 0.35,    # slot clearance per side (tangential)
    "slot_clr_y": 0.5,     # slot clearance (radial, behind needle)
}
# derived
NW, NT = P["needle_w"], P["needle_t"]
SLOT_W = NW + 2 * P["slot_clr_x"]
CAV_D = NT + P["slot_clr_y"] + 0.8      # front-open cavity depth (Y)
NEEDLE_Y = NT / 2 + 0.15                # needle centre Y (block front face y=0)
GRIP_Z = 30.0                           # grip centre height (assembly coords)

# ---------------------------------------------------------------- helpers
def box(dx, dy, dz, x=0.0, y=0.0, z=0.0):
    return Part.makeBox(dx, dy, dz, FreeCAD.Vector(x, y, z))

def cyl(r, h, x=0.0, y=0.0, z=0.0, dx=0.0, dy=0.0, dz=1.0):
    return Part.makeCylinder(r, h, FreeCAD.Vector(x, y, z), FreeCAD.Vector(dx, dy, dz))

def hole(shape, r, x, y, z, h, dx=0.0, dy=0.0, dz=1.0):
    return shape.cut(cyl(r, h, x, y, z, dx, dy, dz))

def translate(shape, x=0.0, y=0.0, z=0.0):
    s = shape.copy()
    s.translate(FreeCAD.Vector(x, y, z))
    return s

def rot_x(shape, deg):
    s = shape.copy()
    s.rotate(FreeCAD.Vector(0, 0, 0), FreeCAD.Vector(1, 0, 0), deg)
    return s

def rot_y(shape, deg):
    s = shape.copy()
    s.rotate(FreeCAD.Vector(0, 0, 0), FreeCAD.Vector(0, 1, 0), deg)
    return s

def finish(shape):
    shape = shape.removeSplitter()
    assert shape.isValid(), "invalid solid"
    assert shape.Volume > 1.0, "degenerate solid"
    return shape

def clearance_report():
    """Brief section 04 note: pitch must exceed half the sum of tool and
    neighbour widths plus positioning error and a margin."""
    rows = []
    for pitch in (4.0, 4.5, 5.0, 5.5):
        for ft in (1.2, 1.6, 2.0):
            # from needle centre: shank half + pad (inner side only) + finger
            closed_outer = NW / 2 + P["pad_t"] + ft
            approach_outer = closed_outer + 0.2     # approach clearance per side
            gap_closed = pitch - closed_outer - NW / 2
            gap_approach = pitch - approach_outer - NW / 2
            rows.append((pitch, ft, round(gap_closed, 2), round(gap_approach, 2)))
    return rows

# ---------------------------------------------------------------- parts
def base_plate():
    """190 x 125 x 8, module bolt holes, pin slots, counterbores for feet."""
    s = box(190, 125, 8, -95, -80, 0)          # x -95..95, y -80..45 (block back at y=34)
    # feet counterbores (printed underside pockets, bought rubber feet)
    for sx in (-82, 82):
        for sy in (-66, 32):
            s = hole(s, 5.5, sx, sy, -1, 10)
    # needle-block foot bolts (back rails)
    for sx in (-24, 24):
        for sy in (22, 30):
            s = hole(s, 2.75, sx, sy, -1, 10)  # clearance for M5
    # vertical-slide rod blocks (bolt pattern matches rod_block holes)
    for sx in (-26, -18, 18, 26):
        for sy in (-38, -30):
            s = hole(s, 2.75, sx, sy, -1, 10)
    # radial slide guide screws
    for sx in (-30, 30):
        s = hole(s, 2.75, sx, -52, -1, 10)
    # camera / yarn posts
    s = hole(s, 2.75, -34, 28, -1, 10); s = hole(s, 2.75, -34, 36, -1, 10)
    s = hole(s, 2.75, 30, 28, -1, 10);  s = hole(s, 2.75, 30, 36, -1, 10)
    # needle stop-pin holes: slots x +-P (adjustable pitch) - long in X
    for sx in (-P["pitch"], P["pitch"]):
        s = s.cut(box(6, NT + 3.4, 10, sx - 3, NEEDLE_Y - (NT + 3.4) / 2, -1))
        s = s.cut(cyl((NT + 3.4) / 2, 10, sx - 3, NEEDLE_Y, -1))
        s = s.cut(cyl((NT + 3.4) / 2, 10, sx + 3, NEEDLE_Y, -1))
    # centre pin hole (removable setup pin)
    s = hole(s, 3.3, 0, NEEDLE_Y, -1, 10)
    return finish(s)

def needle_block(pitch):
    """Rim surrogate: front-open slots full height, open bottom front pocket,
    back foot rails bolt to base. z 8..52, front face y=0, back y=34."""
    s = box(56, 34, 44, -28, 0, 8)
    for sx in (-pitch, 0.0, pitch):
        # front-open slot cavity (open at y<0 face, through full height)
        s = s.cut(box(SLOT_W, CAV_D + 2, 46, sx - SLOT_W / 2, -2, 7))
    # grip window: fingers enter the front here (z 22..38, x +-6); centre
    # needle stays guided by top comb, spring bar and bottom comb.
    s = s.cut(box(12, CAV_D + 3, 16, -6, -2, 22))
    # lightening pockets in the back (print time / stiffness trade)
    for sx in (-18, 18):
        s = s.cut(box(16, 10, 26, sx - 8, 22, 16))
    # foot bolt holes through back rails into base
    for sx in (-24, 24):
        for sy in (22, 30):
            s = hole(s, 2.75, sx, sy, 7, 46)
    # comb-plate locating dowel holes on top
    for sx, sy in ((-24, 6), (24, 6), (-24, 28), (24, 28)):
        s = hole(s, 1.6, sx, sy, 50, 4)
    return finish(s)

def comb_top(pitch):
    """Top comb plate (pitch kit): 3 closed slots guide shanks below hooks."""
    s = box(56, 34, 4, -28, 0, 52)
    for sx in (-pitch, 0.0, pitch):
        s = s.cut(box(NW + 0.5, NT + 0.8, 6, sx - (NW + 0.5) / 2, NEEDLE_Y - (NT + 0.8) / 2, 51))
    for sx, sy in ((-24, 6), (24, 6), (-24, 28), (24, 28)):
        s = hole(s, 1.6, sx, sy, 51, 6)
    return finish(s)

def comb_bottom(pitch):
    """Bottom comb bar clipped to block front low: guides butts, pitch kit."""
    s = box(56, 7, 6, -28, -5, 9)              # y -5..2, wraps needle fronts
    for sx in (-pitch, 0.0, pitch):
        s = s.cut(box(NW + 0.5, NT + 0.8, 8, sx - (NW + 0.5) / 2, NEEDLE_Y - (NT + 0.8) / 2, 8))
    for sx in (-24, 24):
        s = hole(s, 2.25, sx, -4, 8, 8, dz=0, dy=1)  # M4 clearance along Y
    return finish(s)

def spring_bar():
    """Holder bar pressing the bought steel retaining strip (strip not printed).
    Sits above grip zone across the three shanks at the block front."""
    s = box(48, 4, 8, -24, -3.4, 40)
    for sx in (-21, 21):
        s = hole(s, 2.25, sx, -3, 39, 9, dy=1, dz=0)
    return finish(s)

def finger(side, closed=False):
    """Slim jaw finger: plate in Y-Z plane, tapered tip reaching past needle
    centre. side=-1 left / +1 right. Built in OPEN position for the assembly;
    print orientation = lying flat (exported separately)."""
    ft = P["finger_t"]
    # inner metal face: closed = pad thickness from shank face; open adds
    # 0.2 approach clearance per side (fingers reach in near-closed).
    x_inner = NW / 2 + P["pad_t"] + (0.0 if closed else 0.2)
    xo = x_inner + ft
    if side < 0:
        x0 = -xo
    else:
        x0 = x_inner
    # blade y=-4..2.4 (height 10) + slider tail y=-16..-4 (height 6, fits jaw grooves)
    s = box(ft, 6.4, 10, x0, -4, GRIP_Z - 5)
    s = s.fuse(box(ft, 12, 6, x0, -16, GRIP_Z - 3))
    # tapered tip (45 deg chamfer by wedge cut)
    tip = box(ft, 6, 10, x0, 0.4, GRIP_Z - 5)
    wedge = box(ft + 2, 8, 12, x0 - 1, -1.5, GRIP_Z - 6)
    # rotate wedge 35 deg about X to slice the tip corner
    w = wedge.copy()
    w.rotate(FreeCAD.Vector(x0 + ft / 2, 0.4, GRIP_Z), FreeCAD.Vector(1, 0, 0), 35)
    s = s.cut(w)
    # pad pocket on inner face
    px = x0 + ft - P["pad_t"] if side > 0 else x0 - 0.05
    # (pad is bought; shallow pocket only on the gripping half)
    s = s.cut(box(P["pad_t"] + 0.1, 7, 7,
                  (x0 - 0.05) if side < 0 else (x0 + ft - P["pad_t"]),
                  -5.5, GRIP_Z - 3.5))
    # slider bolt hole (along Z for jaw screw from body)
    s = hole(s, 1.7, x0 + ft / 2, -13, GRIP_Z - 6, 12)
    # thumb-screw hole through tail (along X, matches jaw_body screw)
    s = hole(s, 1.7, x0 - 1, -10.5, GRIP_Z, ft + 2, dx=1, dy=0, dz=0)
    return finish(s)

def jaw_body():
    """Parallel-gripper body: stays at y<=-4, outside the needle line.
    Two slider grooves, central thumb-screw boss, compliance spring pocket."""
    s = box(20, 13, 12, -10, -17, GRIP_Z - 6)
    # finger slider grooves from front face (y=-4) back to y=-16, centred on
    # closed finger positions x=+-2.3, width finger_t+0.6, height 6.4
    gw = P["finger_t"] + 0.6
    for cx in (-2.3, 2.3):
        s = s.cut(box(gw, 13, 6.4, cx - gw / 2, -17, GRIP_Z - 3.2))
    # centre thumb screw hole along X
    s = hole(s, 2.25, -11, -10.5, GRIP_Z, 22, dx=1, dy=0, dz=0)
    # axial-compliance spring pocket on top (bought spring + pin)
    s = s.cut(box(10, 6, 3, -5, -13, GRIP_Z + 5.2))
    # mount to vertical carriage: 4 holes along Y into back plate
    for sx in (-7, 7):
        for sz in (GRIP_Z - 3, GRIP_Z + 3):
            s = hole(s, 2.25, sx, -18, sz, 4, dy=1, dz=0)
    return finish(s)

def carriage():
    """Vertical slide carriage plate (rides 2x D8 rods at x=+-22, y=-34)."""
    s = box(52, 6, 26, -26, -37, GRIP_Z - 13)
    for sx in (-22, 22):                      # bearing bores (LM8UU pockets)
        s = hole(s, 8.2, sx, -34, GRIP_Z - 14, 28)
    for sx in (-7, 7):                        # jaw body bolts
        for sz in (GRIP_Z - 3, GRIP_Z + 3):
            s = hole(s, 2.25, sx, -36.5, sz, 3, dy=1, dz=0)
    # T8 nut block on top (bought nut; printed pocket)
    s = s.cut(box(14, 8, 6, -7, -38, GRIP_Z + 12.5))
    # force-gauge adapter holes on right edge
    for sz in (GRIP_Z - 6, GRIP_Z + 6):
        s = hole(s, 2.25, 24, -36.5, sz, 3, dy=1, dz=0)
    return finish(s)

def jaw_arm():
    """Spacer arm connecting carriage plate (front face y=-31) to jaw body
    (back face y=-17) at grip height. Bolts: jaw body back holes + carriage
    front holes. Moves with carriage in Z (twin poses translate it with jaw)."""
    s = box(16, 14, 10, -8, -31, GRIP_Z - 5)
    for sx in (-7, 7):
        for sz in (GRIP_Z - 3, GRIP_Z + 3):
            s = hole(s, 2.25, sx, -32, sz, 4, dy=1, dz=0)
            s = hole(s, 2.25, sx, -18, sz, 4, dy=-1, dz=0)
    return finish(s)

def radial_plate():
    """Reach (Y) slide plate under the rod blocks; hand knob moves it."""
    s = box(64, 20, 6, -32, -46, 8)
    for sx in (-26, -18, 18, 26):
        for sy in (-38, -30):
            s = hole(s, 2.75, sx, sy, 7, 8)
    # dovetail-ish guide groove along Y centre
    s = s.cut(box(10, 20, 2, -5, -46, 12))
    return finish(s)

def rod_block():
    """End block holding one D8 rod vertical, centred on x=0 (assembly
    translates it to x=-22 / +22). Print x2."""
    s = box(14, 12, 10, -7, -40, 8)
    s = hole(s, 4.1, 0, -34, 7, 12)           # rod bore D8
    for sx in (-4, 4):
        for sy in (-38, -30):
            s = hole(s, 2.75, sx, sy, 7, 12)  # M5 to radial plate / base
    s = hole(s, 2.25, 0, -46, 12, 4, dy=1, dz=0)  # top cap screw
    return finish(s)

def lift_knob():
    """Hand knob for T8 lift screw (bought screw passes through centre)."""
    s = cyl(13, 14, 0, -34, 58)
    s = hole(s, 4.2, 0, -34, 57, 16)
    for i in range(6):                        # finger scallops
        a = math.radians(i * 60)
        s = hole(s, 3.2, 12 * math.cos(a), -34 + 12 * math.sin(a), 57, 16)
    return finish(s)

def yarn_arm():
    """Pivot arm over centre hook: post bolts at base back-right, arm rocks
    in X-Z plane, eyelet (bought ring) above hook, counterweight behind."""
    post = box(10, 10, 34, 25, 24, 8)
    post = hole(post, 2.75, 30, 28, 7, 12); post = hole(post, 2.75, 30, 32, 7, 12)
    post = hole(post, 3.3, 30, 29, 38, 8, dx=1, dy=0, dz=0)   # pivot pin along X
    arm = box(4, 46, 5, -2, -18, 40)          # reaches forward over needles
    arm = arm.fuse(box(4, 14, 5, -2, 24, 40)) # counterweight tail
    arm = hole(arm, 2.4, 0, 29, 41.5, 5, dz=1)
    arm = hole(arm, 2.4, 0, -12, 41.5, 5, dz=1)  # eyelet screw near hook end
    return finish(post), finish(arm)

def camera_arm():
    """Post + forward arm + clamp for phone/camera looking down at grip zone."""
    post = box(10, 10, 62, -39, 24, 8)
    post = hole(post, 2.75, -34, 28, 7, 12); post = hole(post, 2.75, -34, 32, 7, 12)
    arm = box(6, 52, 5, -3, -14, 67)
    clamp = box(26, 5, 16, -13, -16, 58)      # phone clamp back plate
    clamp = clamp.cut(box(18, 3, 10, -9, -14.5, 61))  # jaw slot (spring jaw bought)
    return finish(post), finish(arm), finish(clamp)

def indicator_bracket():
    """Dial-indicator arm from block back: plunger reads lateral movement of
    centre needle back face (neighbour-disturbance acceptance metric)."""
    s = box(6, 26, 5, -3, 34, 44)
    s = s.fuse(box(6, 5, 16, -3, 55, 36))
    s = hole(s, 3.3, 0, 57.5, 44, 4, dy=1, dz=0)   # indicator stem clamp
    for sx in (-2, 2):
        s = hole(s, 2.25, sx, 38, 43, 6, dz=1)
    return finish(s)

def gauge_adapter():
    """Adapter plate: digital force gauge (bought) clamped between lift nut
    and jaw body so Fz reads gripper lift force axially. Print x2 (ends)."""
    s = box(24, 5, 18, -12, -2.5, -9)
    s = hole(s, 3.3, 0, 0, -1, 4, dy=1, dz=0)      # gauge eye pin
    for sx in (-9, 9):
        for sz in (-6, 6):
            s = hole(s, 2.25, sx, 0, sz, 6, dy=1, dz=0)
    return finish(s)

def stop_pin():
    """Needle height stop: M6 shoulder screw sets butt height (bought screw;
    printed lock collar). Top face contacts needle butt from below."""
    s = cyl(6, 6, 0, 0, 0)
    s = hole(s, 3.3, 0, 0, -1, 8)
    return finish(s)

def needle_surrogate(z_off=0.0):
    """TWIN ONLY (do not print): shank 2.2x1.1, butt below, hook above
    curving forward. Length/curvature ASSUMED from typical latch needles."""
    shank = box(NW, NT, 44, -NW / 2, NEEDLE_Y - NT / 2, 18 + z_off)
    butt = box(NW * 0.9, NT * 0.9, 6, -NW * 0.45, NEEDLE_Y - NT * 0.45, 12 + z_off)
    hook1 = box(NW, NT, 7, -NW / 2, NEEDLE_Y - NT / 2 - 1.5, 62 + z_off)
    hook2 = box(NW, NT, 4, -NW / 2, NEEDLE_Y - NT / 2 - 4.0, 66 + z_off)
    latch = box(NW * 0.7, 0.5, 6, -NW * 0.35, NEEDLE_Y + 0.4, 61 + z_off)
    s = shank.fuse(butt).fuse(hook1).fuse(hook2).fuse(latch)
    return finish(s)

def assembly_parts(centre_z=0.0, neigh_z=0.0, jaw_closed=True):
    """Named solids for STEP assembly at a given twin pose."""
    parts = {}
    parts["base_plate"] = base_plate()
    parts["needle_block"] = needle_block(P["pitch"])
    parts["comb_top"] = comb_top(P["pitch"])
    parts["comb_bottom"] = comb_bottom(P["pitch"])
    parts["spring_bar"] = spring_bar()
    parts["jaw_body"] = translate(jaw_body(), 0, 0, centre_z)
    parts["finger_L"] = translate(finger(-1, closed=False), 0, 0, centre_z)
    parts["finger_R"] = translate(finger(+1, closed=False), 0, 0, centre_z)
    if jaw_closed:
        dx = 0.2   # open fingers are built 0.2/side proud of closed-on-pad
        parts["finger_L"] = translate(parts["finger_L"], dx, 0, 0)
        parts["finger_R"] = translate(parts["finger_R"], -dx, 0, 0)
    parts["carriage"] = translate(carriage(), 0, 0, centre_z)
    parts["jaw_arm"] = translate(jaw_arm(), 0, 0, centre_z)
    parts["radial_plate"] = radial_plate()
    parts["rod_block_L"] = translate(rod_block(), -22, 0, 0)
    parts["rod_block_R"] = translate(rod_block(), 22, 0, 0)
    # bought guide rods (twin only, not printed)
    parts["rod_L"] = cyl(4, 50, -22, -34, 14)
    parts["rod_R"] = cyl(4, 50, 22, -34, 14)
    parts["lift_knob"] = lift_knob()
    ya_post, ya_arm = yarn_arm()
    parts["yarn_arm_post"] = ya_post; parts["yarn_arm"] = ya_arm
    ca_post, ca_arm, ca_clamp = camera_arm()
    parts["camera_post"] = ca_post; parts["camera_arm"] = ca_arm; parts["phone_clamp"] = ca_clamp
    parts["indicator_bracket"] = indicator_bracket()
    parts["gauge_adapter_top"] = translate(gauge_adapter(), 0, -34, GRIP_Z + 20)
    parts["centre_pin"] = translate(stop_pin(), 0, NEEDLE_Y, 12)
    parts["neighbour_pin_L"] = translate(stop_pin(), -P["pitch"], NEEDLE_Y, 12 + neigh_z)
    parts["neighbour_pin_R"] = translate(stop_pin(), P["pitch"], NEEDLE_Y, 12 + neigh_z)
    parts["needle_L"] = translate(needle_surrogate(), -P["pitch"], 0, neigh_z)
    parts["needle_C"] = needle_surrogate(centre_z)
    parts["needle_R"] = translate(needle_surrogate(), P["pitch"], 0, neigh_z)
    return parts

# ---------------------------------------------------------------- build docs
def add_to_doc(doc, name, shape):
    o = doc.addObject("Part::Feature", name.replace("-", "_"))
    o.Shape = shape
    return o

def main():
    doc = FreeCAD.newDocument("NissenBench")
    default_parts = assembly_parts()
    objs = []
    for name, shape in default_parts.items():
        objs.append(add_to_doc(doc, name, shape))
    doc.recompute()
    fcstd = os.path.join(OUT, "nissen-bench.FCStd")
    doc.saveAs(fcstd)

    # STEP: full assembly (default worn pose: centre down, neighbours down, jaws closed)
    step_main = os.path.join(STEP, "nissen-bench_assembly.step")
    import Import
    Import.export(objs, step_main)

    # STEP poses for the digital twin (gemateg/Isaac-ready)
    poses = {
        "twin_01_work_neighbours_down": assembly_parts(centre_z=0.0, neigh_z=0.0, jaw_closed=False),
        "twin_02_neighbours_up": assembly_parts(centre_z=0.0, neigh_z=P["stroke"], jaw_closed=False),
        "twin_03_gripped_lifted": assembly_parts(centre_z=P["stroke"], neigh_z=0.0, jaw_closed=True),
    }
    for label, parts in poses.items():
        pdoc = FreeCAD.newDocument(label)
        pobjs = [add_to_doc(pdoc, n, s) for n, s in parts.items()]
        pdoc.recompute()
        Import.export(pobjs, os.path.join(STEP, label + ".step"))
        FreeCAD.closeDocument(pdoc.Name)

    # print STLs: assembly coords unless a print transform is noted
    def export_stl(shape, filename, transform=None):
        s = shape.copy()
        if transform:
            s = transform(s)
        path = os.path.join(STL, filename)
        s.exportStl(path, 0.08)
        bb = s.BoundBox
        print("STL %-28s %7.1f x %6.1f x %5.1f mm  vol %8.0f mm3" %
              (filename, bb.XLength, bb.YLength, bb.ZLength, s.Volume))
        return path

    b = base_plate()
    export_stl(b, "01_base_plate.stl")
    export_stl(needle_block(P["pitch"]), "02_needle_block.stl")
    # pitch kits: top + bottom comb for 4 candidate pitches
    for p in (4.0, 4.5, 5.0, 5.5):
        tag = ("%.1f" % p).replace(".", "p")
        export_stl(translate(comb_top(p), 0, 0, -52), "03_comb_top_P%s.stl" % tag)
        export_stl(translate(comb_bottom(p), 0, 5, -9), "04_comb_bottom_P%s.stl" % tag)
    export_stl(spring_bar(), "05_spring_bar.stl", lambda s: rot_y(translate(s, 24, 3.4, -40), 90))
    # fingers: print lying flat (thickness vertical is the weak axis; PETG-CF ok)
    export_stl(finger(-1), "06_finger_L.stl", lambda s: rot_y(translate(s, 4, 16, -GRIP_Z + 5), 90))
    export_stl(finger(+1), "07_finger_R.stl", lambda s: rot_y(translate(s, -4, 16, -GRIP_Z + 5), 90))
    export_stl(translate(jaw_body(), 10, 17, -GRIP_Z + 6), "08_jaw_body.stl")
    export_stl(translate(carriage(), 26, 37, -GRIP_Z + 13), "09_carriage.stl")
    export_stl(radial_plate(), "10_radial_plate.stl", lambda s: translate(s, 32, 46, -8))
    export_stl(translate(rod_block(), 7, 40, -8), "11_rod_block.stl")
    export_stl(translate(rod_block(), 7, 40, -8), "11_rod_block_x2.stl")
    export_stl(translate(jaw_arm(), 8, 31, -GRIP_Z + 5), "21_jaw_arm.stl")
    export_stl(lift_knob(), "12_lift_knob.stl", lambda s: rot_x(translate(s, 0, 34, -58), -90))
    yp, ya = yarn_arm()
    export_stl(translate(yp, -25, -24, -8), "13_yarn_arm_post.stl")
    export_stl(translate(ya, 2, 18, -40), "14_yarn_arm.stl")
    cp, ca, cc = camera_arm()
    export_stl(translate(cp, 39, -24, -8), "15_camera_post.stl")
    export_stl(translate(ca, 3, 14, -67), "16_camera_arm.stl")
    export_stl(translate(cc, 13, 16, -58), "17_phone_clamp.stl")
    export_stl(translate(indicator_bracket(), 3, -34, -36), "18_indicator_bracket.stl")
    export_stl(translate(gauge_adapter(), 12, 2.5, 9), "19_gauge_adapter.stl")
    export_stl(translate(gauge_adapter(), 12, 2.5, 9), "19_gauge_adapter_x2.stl")
    export_stl(stop_pin(), "20_stop_collar.stl")   # printed lock collar x3 (pins are bought)

    # twin pose table (sequence from Nissen.pdf section 05)
    twin = [
        {"step": 1, "name": "retracted", "centre_z": 0, "neigh_z": 0, "jaw_open": True,
         "jaw_y": -14, "note": "carriage withdrawn, fingers clear of front face"},
        {"step": 2, "name": "reach_in", "centre_z": 0, "neigh_z": 0, "jaw_open": True,
         "jaw_y": 0, "note": "radial slide in; finger tips past needle centre plane"},
        {"step": 3, "name": "grip", "centre_z": 0, "neigh_z": 0, "jaw_open": False,
         "jaw_y": 0, "note": "pads close on straight shank; record normal force N"},
        {"step": 4, "name": "lift_to_hold", "centre_z": P["stroke"], "neigh_z": 0, "jaw_open": False,
         "jaw_y": 0, "note": "vertical slide up; Fz must stay < 2*mu*N with margin"},
        {"step": 5, "name": "lower_to_work", "centre_z": 0, "neigh_z": 0, "jaw_open": False,
         "jaw_y": 0, "note": "return; check loop and neighbours did not move"},
        {"step": 6, "name": "release_retract", "centre_z": 0, "neigh_z": 0, "jaw_open": True,
         "jaw_y": -14, "note": "open jaws, retract; repeat steps 1-6 with neigh_z=stroke"},
    ]
    with open(os.path.join(OUT, "twin_poses.json"), "w") as f:
        json.dump({"params_mm": P, "poses": twin,
                   "clearance_pitch_x_finger_gap_mm": clearance_report()}, f, indent=1)

    rows = clearance_report()
    print("\nFinger-to-neighbour clearance (mm), pads fitted:")
    print(" pitch  finger_t  gap_closed  gap_approach")
    for pitch, ft, gc, ga in rows:
        ok = "OK" if ga > 0.15 else "MARGINAL/FAIL"
        print("  %.1f     %.1f     %+.2f        %+.2f  %s" % (pitch, ft, gc, ga, ok))
    print("\nWrote:", fcstd, step_main, "STLs in", STL)

if not getattr(FreeCAD, "_nissen_bench_ran", False):
    FreeCAD._nissen_bench_ran = True
    print("build_bench: running main()")
    main()
