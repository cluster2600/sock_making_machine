"""V5 instrumented design study. Lengths in mm here, metres on the USD stage."""
import csv
import math
import sys
import zipfile
from collections import Counter
from pathlib import Path

from pxr import Gf, Sdf, Usd, UsdGeom

HERE = Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / "v4"))
import program  # adds the V3 geometry helpers
import machine
import stage as cameras

ROOT = "/World/Equipment"
N = 1662
SHOTS = {
    0: ((.89,-2.13,1.07), (0,.11,0), 2.16),
    82: ((-.67,-.77,.23), (-.16,0,-.09), .77),
    113: ((.11,-.26,.36), (0,0,0), .28),
    177: ((-.33,-.60,.22), (-.56,.04,.05), .53),
    213: ((-.55,-.25,.10), (-.55,0,.018), .148),
    260: ((.53,-.53,.34), (.07,.0,.025), .64),
    428: ((.57,.04,.27), (0,.14,.052), .56),
    447: ((.54,-.53,.34), (.10,.0,.025), .59),
    565: ((.075,-.19,.24), (0,0,.001), .245),
    850: ((.6,-.90,.42), (.25,0,-.063), .56),
    888: ((-.15,-.43,.25), (-.54,.05,.06), .53),
    902: ((.62,-.95,.17), (.08,0,-.108), .70),
    1058: ((.8,-1.65,1.3), (0,0,0), 2.25),
    1070: ((.52,-.57,.29), (0,0,-.055), .73),
    1280: ((.075,-.19,.24), (0,0,.001), .238),
    1490: ((.55,-.84,.25), (.0,-.10,.04), .78),
    1509: ((1.15,-.64,.42), (.57,.02,-.03), .60),
    1524: ((.651,-.288,.208), (.55,0,.014), .236),
    1550: ((.565,-.247,.307), (.55,-.029,.009), .201),
    1620: ((.672,-.125,.22), (.604,-.03,0), .154),
    1637: ((.06,-.76,-.16), (0,-.04,-.184), .60),
    1661: ((.06,-.78,-.195), (0,-.09,-.245), .431),
}


def data(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def attribute(prim, name, value):
    kind = {str:"String", int:"Int", float:"Double", bool:"Bool"}[type(value)]
    prim.CreateAttribute("v5:"+name, getattr(Sdf.ValueTypeNames, kind)).Set(value)


def sequence(prim, name, values, kind="Double"):
    attr = prim.CreateAttribute("v5:"+name, getattr(Sdf.ValueTypeNames, kind))
    attr.Set(values[0])
    machine._keys(attr, values)


def motion(op, values):
    op.Set(values[0])
    machine._keys(op, values)


def point(x, y, z):
    return Gf.Vec3d(x/1000, y/1000, z/1000)


def compose(events):
    # C++ owns the discrete cycle. The existing presentation supplies intermediate poses.
    frames = program.run()
    assert len(frames) == N and len(events) == frames[-1]["checks"] == 1136
    assert [int(e["checks"]) for e in events] == list(range(1,len(events)+1))
    for f in frames:
        event = events[f["checks"]-1]
        for k in ("cast","moved","rounds","picks","passes","linked","owners","discharged"):
            x = event[k] if k=="owners" else int(event[k])
            assert f[k] == x, (f["checks"],k,f[k],x)
            f[k] = x
        f["pending"] = event["check"]
    return frames


class Cell:
    def __init__(self, usd, frames):
        self.stage, self.frames = usd, frames
        self.mats = machine._materials(usd)
        self.parts = {row["key"]:row for row in data(HERE/"catalog.csv")}
        self.used = Counter()
        self.drives = {}
        root = UsdGeom.Xform.Define(usd, ROOT).GetPrim()
        attribute(root, "scope", "Exploded installation study. No real measurements or hardware commands.")
        attribute(root, "calibrated", False)
        usd.GetDefaultPrim().SetCustomDataByKey("description", "Nissen V5 / 84+42 kinematic study / simulated feedback only")
        self.cycle = usd.GetPrimAtPath("/World/Cycle")
        sequence(self.cycle,"accepted", [f["pending"] for f in frames], "String")
        sequence(self.cycle,"eventId", [f["checks"] for f in frames], "Int")

    def part(self, name, key=None, pos=(0,0,0)):
        p = machine._Parts(self.stage, self.mats, ROOT+"/"+name)
        if any(pos):
            p.xf.AddTranslateOp().Set(point(*pos))
        if key:
            row = self.parts[key]
            prim = p.xf.GetPrim()
            for field in ("key","make","model","source","economy_rows","qualification"):
                attribute(prim,field,row[field])
            attribute(prim,"shape","schematic envelope")
            self.used[key] += 1
        return p

    def device(self, name, key, pos, size, mat="Iron"):
        p = self.part(name,key,pos)
        p.block(mat,(0,0,0),size,bevel=1.5)
        x,y,z = size
        p.block("Brass",(0,-y/2,z*.19),(x*.74,1,z*.12))
        p.block("Steel",(0,0,z/2),(x*.68,y*.64,1.5))
        p.flush()
        return p.xf.GetPrim()

    def drive(self, name, motor, index, target, values, unit, ratio=None):
        assert index not in self.drives and len(values)==N
        prim = motor.xf.GetPrim()
        self.drives[index] = prim
        attribute(prim,"axis",index)
        attribute(prim,"role",name)
        attribute(prim,"units",unit)
        attribute(prim,"interface","PUL15/DIR15 NPN" if index==15 else "differential pulse/direction")
        sequence(prim,"target",[float(x) for x in values])
        assert self.stage.GetPrimAtPath(target),target
        prim.CreateRelationship("v5:load").SetTargets([Sdf.Path(target)])
        if ratio is not None:
            # Ratio is motor revolutions per target unit. Angles are absolute, never accumulated.
            revs = [x*ratio for x in values]
            sequence(prim,"motorRevolutions",revs)
            if index in (12,13):
                sequence(prim,"absolutePulses",[round(x*1600) for x in revs],"Int")
        else:
            attribute(prim,"transmission","unsized")

    def motor(self, name, key, pos, direction=1):
        width, length = {"N23":(57.3,98),"Brake":(57,136.5),"N17":(42,60)}[key]
        p = self.part(name,key,pos)
        if direction==-1:
            p.xf.AddRotateYOp().Set(180.)
        for a,b,m in [(0,6,"Nickel"),(6,length-14,"Iron"),(length-14,length,"Black")]:
            p.block(m,(0,0,(a+b)/2),(width,width,b-a),bevel=2.5)
        for x in (-1,1):
            for y in (-1,1):
                d = 15.5 if key=="N17" else 23.57
                p.rod("Brass",(x*d,y*d,-1),(x*d,y*d,1.5),1.9,10)
        p.ring("Steel",0,2.5 if key=="N17" else 4,-24 if key=="N17" else -21,0)
        p.block("Enamel",(0,-width/2,length*.6),(width*.64,1.4,10))
        p.flush()
        attribute(p.xf.GetPrim(),"bodyLengthMm",float(length))
        return p

    def crank(self):
        # X is aligned to the existing drive hub at x=103, z=-57.
        a = self.part("Crank",pos=(103,0,-57))
        a.xf.AddRotateYOp().Set(90.)
        rot = [float(f["cam"]) for f in self.frames]
        clutch = self.part("Crank/Release","Limiter")
        for z in (0,14,28,42,56):
            clutch.ring("Brass" if z==28 else "Steel",0,20,z,z+12)
        clutch.block("Amber",(0,20,21),(5,1.5,36))
        clutch.flush()
        motion(clutch.xf.AddRotateZOp(),rot)
        reducer=self.part("Crank/Reducer","Gear",(0,0,68))
        reducer.block("Nickel",(0,0,5),(60,60,10))
        reducer.ring("Steel",0,29,10,65)
        reducer.block("Nickel",(0,0,69.25),(60,60,8.5))
        reducer.ring("Steel",0,7,-35,0)
        reducer.flush()
        motor=self.motor("Crank/Motor","N23",(0,0,141.5))
        self.drive("Crank",motor,0,"/World/Machine/Drive",rot,"deg",5/360)
        attribute(motor.xf.GetPrim(),"assumption","One input turn per cam turn until donor gear ratio is measured")
        self.device("Crank/CamEncoder","Angle",(0,52,4),(40,40,42),"Nickel")

    def lift(self, name, pos, index, target, values):
        p = self.part(name,"VXB",pos)
        p.block("Steel",(0,0,0),(80,20,220),bevel=2)
        for x in (-25,25):
            p.rod("Nickel",(x,-27,-95),(x,-27,95),5)
        p.rod("Brass",(0,-30,-104),(0,-30,104),6)
        for z in (-99,99):
            p.block("Iron",(0,-22,z),(80,57,22))
        p.flush()
        s = self.part(name+"/Table")
        s.block("Nickel",(0,-35,0),(80,24,50))
        for x in (-30,30):
            for z in (-15,15):
                s.rod("Black",(x,-46,z),(x,-48,z),2.5)
        s.flush()
        motion(s.xf.AddTranslateOp(),[point(0,0,x) for x in values])
        m=self.motor(name+"/Motor","Brake",(0,0,110))
        self.drive(name,m,index,target,values,"mm",.25)
        attribute(m.xf.GetPrim(),"travelMm",100.)
        for i in (-1,1):
            self.device(name+("/Min" if i<0 else "/Max"),"End",(46,-25,83*i),(14,16,25),"Black")

    def small(self, name, index, target, values, travel):
        length=travel+63
        base=self.part(name,"Small" if travel==50 else "Long")
        base.block("Steel",(0,0,0),(32,8,length))
        for x in (-11,11):
            base.rod("Nickel",(x,-6,-length/2),(x,-6,length/2),2.3)
        base.rod("Brass",(0,-9,-length/2),(0,-9,length/2),3)
        base.block("Black",(0,-2,length/2+22.5),(28,28,45))
        base.block("Nickel",(0,-2,length/2+4),(29,29,8))
        base.flush()
        self.drive(name,base,index,target,values,"mm",.5)
        attribute(base.xf.GetPrim(),"travelMm",float(travel))
        carriage=self.part(name+"/Slide")
        carriage.block("Enamel",(0,-13,0),(30,12,34))
        carriage.flush()
        motion(carriage.xf.AddTranslateOp(),[point(0,0,x) for x in values])
        self.device(name+"/Slide/Readhead","Scale",(23,-10,0),(12,10,26))
        self.device(name+"/Scale","Tape"+str(travel),(23,0,0),(10,1,travel+50),"Nickel")
        for i in (-1,1):
            self.device(name+("/Min" if i<0 else "/Max"),"End",(-25,0,i*(length/2-8)),(14,14,22))
        return base

    def tools(self):
        F = self.frames
        M = "/World/Machine/"
        pick = [math.degrees(machine._slot(f["pick"])) if f["pick"] else 357. for f in F]
        arm = self.part("Picker")
        motion(arm.xf.AddRotateZOp(),pick)
        tool = M+"Picker/Jaw"
        x = self.small("Picker/X",1,tool,[-13*f["reach"] for f in F],50)
        x.xf.AddTranslateOp().Set(point(198,0,71))
        x.xf.AddRotateYOp().Set(90.)
        z = self.small("Picker/X/Slide/Z",2,tool,[13*f["lift"] for f in F],50)
        z.xf.AddTranslateOp().Set(point(72,-38,0))
        z.xf.AddRotateYOp().Set(-90.)
        link = self.part("Picker/X/Slide/Z/Slide/Probe")
        link.rod("Nickel",(-12,-13,0),(-100,38,0),3)
        link.flush()
        self.device("Picker/X/Slide/Z/Slide/Force","Force",(-28,-4,0),(20,12,13))
        target = "/World/Transfer/Shuttle"
        src = self.stage.GetPrimAtPath(target).GetAttribute("xformOp:translate")
        poses = [src.Get(i)*1000 for i in range(N)]
        x = self.small("Transfer",3,target,[p[0]-12 for p in poses],100)
        x.xf.AddTranslateOp().Set(point(-538,120,25))
        x.xf.AddRotateYOp().Set(90.)
        z = self.small("Transfer/Slide/Z",4,target,[p[2]-25 for p in poses],100)
        z.xf.AddTranslateOp().Set(point(0,-45,0))
        z.xf.AddRotateYOp().Set(-90.)
        probe = self.part("Transfer/Slide/Z/Slide/Probe")
        probe.rod("Nickel",(0,-16,0),(0,-75,0),3)
        probe.flush()
        self.device("Transfer/Slide/Z/Slide/Force","Force",(0,-34,0),(18,14,14))
        park = [max(0,1-f["ribber"]/.6) for f in F]
        self.lift("Comb",(-192,12,-63),8,M+"Starter",[76*f["comb"]-38 for f in F])
        self.lift("Crown",(0,-200,52),9,M+"Crown",[42.5-85*f["crown"] for f in F])
        self.lift("Dial",(0,290,50),10,M+"Ribber",[41*min(1,u/.45)-20.5 for u in park])
        stations = [("PickerArc",5,(-125,-135,-110),M+"Picker",pick,"deg"),
                    ("TransferIndex",6,(-558,110,-137),target,
                     [(f["slot"]-1)*360/84 if f["direction"] else 0. for f in F],"deg"),
                    ("Park",7,(105,266,-95),M+"Ribber",[107*max(0,(u-.45)/.55) for u in park],"mm"),
                    ("Carrier",11,(325,234,-55),"/World/Linker",
                     [550. if f["chapter"] in ("dock","fold","link","lock","eject","delivery","done") else 0. for f in F],"mm"),
                    ("Stitch",14,(709,104,-57),"/World/Linker/LinkHead/Shuttle",
                     [f["linked"] for f in F],"stitches"),
                    ("TakeDown",15,(-95,54,-149),"/World/Fabric",
                     [f["rounds"]+f["passes"] for f in F],"courses")]
        for name,i,pos,target,values,unit in stations:
            self.drive(name,self.motor(name,"N23",pos,-1),i,target,values,unit)

    def belt(self,name,index,pos,target,angles):
        mount = self.part(name,pos=pos)
        if index==12:
            mount.xf.AddRotateYOp().Set(90.)
        d = 45.973
        motor = self.motor(name+"/Motor","N17",(d,0,17))
        self.drive(name,motor,index,"/World/Linker/"+target,angles,"deg",4/360)
        small,big = 20/math.pi,80/math.pi
        for key,x,r,ratio in [("Pinion",d,small,4),("Pulley",0,big,1)]:
            p=self.part(name+"/"+key,key,(x,0,0))
            p.ring("Nickel",0,r,-4,4)
            p.ring("Steel",0,r+1,-5,-4)
            p.block("Amber",(r/2,0,-5.5),(r,2,1))
            p.flush()
            motion(p.xf.AddRotateZOp(),[a*ratio for a in angles])
        belt=self.part(name+"/Loop","Belt")
        a=math.acos((big-small)/d)
        belt.ring("Black",big,big+1,-3,3,arc=(a,math.tau-a))
        belt.ring("Black",small,small+1,-3,3,(d,0,0),arc=(-a,a))
        for sign in (-1,1):
            mid=(d/2+(big+small+1)*math.cos(a)/2,sign*(big+small+1)*math.sin(a)/2,0)
            belt.block("Black",mid,(d*math.sin(a),1,6),angle=sign*(a-math.pi/2))
        belt.flush()
        self.device(name+"/Coupling","Coupling",(0,0,20),(16,16,29),"Steel")
        self.device(name+"/Encoder","Angle",(0,0,59),(40,40,44),"Nickel")

    def auxiliary(self):
        F=self.frames
        # Fractions describe intended linkage states. Servo horn sweeps are illustrative.
        jobs = [
            ("PickerJaw",(-145,-75,0),lambda f:f["reach"]),
            ("CombRelease",(-240,-60,-85),lambda f:1-f["comb"]),
            ("Latch",(-622,-26,14),lambda f:f["stroke"]),
            ("DialDetent",(-128,172,50),lambda f:f["ribber"]),
            ("Select",(122,111,66),lambda f:f["yarn"]=="red"),
            ("FeedLift",(151,111,66),lambda f:f["chapter"] in ("index","restore","pickup","lift")),
            ("BlueClamp",(202,135,38),lambda f:f["yarn"]!="blue"),
            ("RedClamp",(246,135,38),lambda f:f["yarn"]!="red" or f["chapter"]=="lift" or f["fold"]>0),
            ("DrawRelease",(57,62,-172),lambda f:f["release"]),
            ("Retain",(90,-174,19),lambda f:"P" in f["owners"]),
            ("Strip",(131,-174,19),lambda f:f["chapter"]=="lift"),
            ("Trim",(560,134,32),lambda f:f["lock"]),
            ("Push",(500,135,-110),lambda f:f["release"])]
        for i,(name,pos,fn) in enumerate(jobs,1):
            path="Tools/"+name
            p=self.device(path,"Servo",pos,(20,26,34),"Black")
            attribute(p,"ttlId",i)
            values=[float(fn(f)) for f in F]
            assert min(values)==0 and max(values)==1,name
            sequence(p,"fraction",values)
            arm=self.part(path+"/Horn",pos=(0,-14,7))
            arm.block("Brass",(0,0,7),(4,3,17))
            arm.flush()
            motion(arm.xf.AddRotateYOp(),[60*v-30 for v in values])
        for i,x in enumerate((202,246,560)):
            self.device(f"Yarn/Detector{i}","Yarn",(x,203,70),(30,42,28),"Blue")
            self.device(f"Yarn/Cutter{i}","Cut",(x,98,34),(26,40,24),"Nickel")
            if i<2:
                self.device(f"Yarn/Tension{i}","Tension",(x,290,99),(38,83,44),"Steel")
        for i,pos in enumerate(((-460,23,155),(-134,37,172),(146,43,173),(412,8,138))):
            eye=self.part(f"Inspection/Eye{i}","Camera",pos)
            eye.block("Enamel",(0,0,0),(38,38,8))
            eye.ring("Black",0,11,-21,-4)
            eye.ring("Blue",0,8,-22,-21)
            eye.flush()
        self.device("Inspection/Draw","Force",(0,66,-179),(20,16,18))
        self.device("Inspection/Bin","Bin",(656,0,-211),(16,28,32),"Blue")

    def rack(self):
        for i,sign in enumerate((-1,1)):
            self.device(f"Bench/Rail{i}","Frame",(0,sign*260,-281),(1680,40,40),"Nickel")
            self.device(f"Bench/Side{i}","Panel",(844*sign,0,-147),(6,560,222),"Steel")
            self.device(f"Bench/Stop{i}","Stop",(762*sign,-255,-223),(58,58,65),"Red")
            self.device(f"Bench/Guard{i}","Guard",(793*sign,182,-100),(36,40,86))
            self.device(f"Bench/Box{i}","Box",(427*sign,575,-14),(800,205,588),"Nickel")
            self.device(f"Bench/Key{i}","Key",(793*sign,182,-48),(13,24,28),"Steel")
        panel=self.part("Bench/Operator","PanelHMI",(492,-253,-195))
        panel.block("Iron",(0,0,0),(141,35,116))
        panel.block("Blue",(0,-18,7),(100,2,59))
        for x in (-45,-15,15,45):
            panel.block("Porcelain",(x,-19,-36),(17,3,9))
        panel.flush()
        for i in range(12):
            self.device(f"Datums/Home{i}","Prox",(-621+111*i,-255,-250),(10,24,10),"Nickel")
            self.device(f"Datums/Lead{i}","Lead",(-621+111*i,-230,-250),(13,25,13))
        # Inventory arranged for inspection. This is not a cabinet wiring/thermal layout.
        slots = []
        for side in (-427,427):
            for z in range(206,-260,-110):
                for x in range(-330,331,94):
                    slots.append((side+x,419,z))
        components = {}
        for key in ("PLC","ADC","Motion","Counters","IO","Switch","Jetson","Hub","Bus","Amp","DM","CL57",
                    "CL42","Ext","Relay","Safety","Contactor","Logic","Drive24","Drive36","ServoDC","SenseDC"):
            group=components[key]=[]
            for i in range(int(self.parts[key]["quantity"])):
                color = "Enamel" if key in ("PLC","ADC","Motion","Counters","IO","Jetson") else (
                    "Amber" if key in ("Safety","Relay") else "Steel" if "DC" in key or "Drive" in key else "Iron")
                group.append(self.device(f"Cabinet/{key}_{i}",key,slots.pop(0),(71,84,86),color))
        ssd=self.device("Cabinet/Storage","SSD",(-286,364,206),(80,6,22),"Enamel")
        ssd.CreateRelationship("v5:host").SetTargets([components["Jetson"][0].GetPath()])
        for index,motor in sorted(self.drives.items()):
            kind = "DM" if index in range(1,5) else "CL42" if index in (12,13) else "CL57"
            motor.CreateRelationship("v5:driver").SetTargets([components[kind].pop().GetPath()])
            motor.CreateRelationship("v5:controller").SetTargets([components["Motion"][0].GetPath()])
        for prim in self.stage.Traverse():
            if prim.GetAttribute("v5:key").Get()=="Servo":
                prim.CreateRelationship("v5:bus").SetTargets([components["Bus"][0].GetPath()])

    def assemble(self):
        self.crank()
        self.tools()
        self.belt("Fold",12,(648,0,0),"Back",[180*f["fold"] for f in self.frames])
        self.belt("Index",13,(521,-125,20),"LinkHead",
                  [max(0,f["linked"]-1)*360/84 for f in self.frames])
        self.auxiliary()
        self.rack()
        expected = Counter({k:int(v["quantity"]) for k,v in self.parts.items()})
        assert expected==self.used,(expected-self.used,self.used-expected)
        assert set(self.drives)==set(range(16))
        # Cut away the display rack during mechanism close-ups and isolate the sock at release.
        for group in ("Cabinet","Bench","Datums"):
            xform=UsdGeom.Xform.Define(self.stage,ROOT+"/"+group)
            visible=xform.CreateVisibilityAttr()
            for i,on in ((0,True),(82,False),(1058,True),(1070,False)):
                visible.Set("inherited" if on else "invisible",i)
        for path,frame in (("/Index",1524),("",1637)):
            visible=UsdGeom.Imageable(self.stage.GetPrimAtPath(ROOT+path)).CreateVisibilityAttr()
            visible.Set("inherited",0)
            visible.Set("invisible",frame)
        camera=self.stage.GetPrimAtPath("/World/Camera")
        pose,lens=[camera.GetAttribute(n) for n in ("xformOp:transform","focalLength")]
        pose.Clear()
        lens.Clear()
        for i in range(N):
            if i in SHOTS:
                eye,target,width = SHOTS[i]
            if i==0:
                pose.Set(cameras.look(eye,target))
                lens.Set(36*math.dist(eye,target)/width)
            pose.Set(cameras.look(eye,target),i)
            lens.Set(36*math.dist(eye,target)/width,i)
        print(len(self.used),"catalog lines,",sum(self.used.values()),"instances,",len(self.drives),"axes")


if __name__ == "__main__":
    out = HERE.parent/"build/v5"
    frames = compose(data(out/"events.csv"))
    path = out/"V5.usdc"
    with zipfile.ZipFile(HERE.parent/"v4/Nissen-V4-USD.zip") as archive:
        path.write_bytes(archive.read("V4.usdc"))
    stage = Usd.Stage.Open(str(path))
    Cell(stage,frames).assemble()
    stage.GetRootLayer().Save()
    with zipfile.ZipFile(HERE/"Nissen-V5-USD.zip","w",zipfile.ZIP_DEFLATED) as archive:
        archive.write(path,path.name)
