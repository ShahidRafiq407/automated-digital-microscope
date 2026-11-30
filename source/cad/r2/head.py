"""R2 physically bolted optical-head clamp and Z guide/drive mounting parts.

All custom shapes and fasteners are in MACHINE coordinates at the nominal
focus pose.  Identity assembly placements are deliberate.  No motion solver,
thread helix, clamp preload or optical performance is represented.
Tapped holes are actual tap-drill bores; mating nominal screw cylinders overlap
their threaded targets by design and must not be treated as interference.
"""
from pathlib import Path
from math import sin, cos, pi, sqrt
import json
import FreeCAD as App
import Part

V = App.Vector
PARTS = {}
JOINTS = []
SOURCES = {
    "socket_screws": "https://unbrako.com/images/downloads/engguide.pdf",
    "stock_screw_lengths": "https://www.unbrako.com/images/downloads/Unbrako_US_Product_Guide.pdf",
    "stop_M4x20": "https://accu-components.com/api/product-datasheet?id=2828",
    "stop_M4_nut": "https://www.accu.co.uk/hexagon-nuts/456433-HPN-M4-C8-Z",
    "guides": "https://hiwin.co.uk/wp-content/uploads/2017/05/CRD-Hiwin-Linear-guides-MG-series.pdf",
    "drive_support": "https://jp.misumi-ec.com/pdf/fa/2018/p1_815_202107.pdf",
    "nut": "https://jp.misumi-ec.com/vona2/detail/110300081570/?HissuCode=MTBLR12",
}
FOCUS_LIMITS = (-0.3, 5.0)
OPTICAL_DATUMS = {"glass_top":97.8,"coverslip_top_reference":97.97,
    "objective_front":99.3,"objective_RMS_flange":143.3,
    "tube_C_seat":275.8,"camera_body_top":317.2}


def box(size, origin):
    return Part.makeBox(*size, V(*origin))


def cyl(d, length, origin, axis=(0,0,1)):
    return Part.makeCylinder(d/2, length, V(*origin), V(*axis))


def fuse(parts):
    shape=parts[0]
    for p in parts[1:]:
        shape=shape.fuse(p)
    return shape.removeSplitter()


def fillet_parallel_edges(shape, points, axis, radius):
    """Select coordinate-defined prismatic concave edges, never edge indices."""
    selected=[]
    for e in shape.Edges:
        if len(e.Vertexes)!=2: continue
        p,q=[v.Point for v in e.Vertexes]
        c=[p.x,p.y,p.z]; d=[q.x,q.y,q.z]
        if abs(c[axis]-d[axis])<1: continue
        other=[i for i in range(3) if i!=axis]
        if any(abs(c[i]-d[i])>1e-6 for i in other): continue
        if any(all(abs(c[i]-pt[i])<1e-6 for i in other) for pt in points):
            selected.append(e)
    if len(selected)!=len(points):
        raise ValueError("Expected %d coordinate fillet edges, found%d"%(len(points),len(selected)))
    return shape.makeFillet(radius,selected).removeSplitter()


def hole(shape, holes, center, axis, diameter, depth, callout,
         cb=None, cb_depth=None):
    shape=shape.cut(cyl(diameter,depth,center,axis))
    if cb is not None:
        shape=shape.cut(cyl(cb,cb_depth,center,axis))
    holes.append(dict(center=list(center),axis=list(axis),diameter=diameter,
        depth=depth,callout=callout,counterbore=cb,counterbore_depth=cb_depth))
    return shape


def slot(shape, holes, x,z,y=57.9):
    # Width6.6, total end-to-end length16.6, along global Z.
    cutter=fuse([box((6.6,12.2,10),(x-3.3,y,z-5)),
                 cyl(6.6,12.2,(x,y,z-5),(0,1,0)),
                 cyl(6.6,12.2,(x,y,z+5),(0,1,0))])
    holes.append(dict(center=[x,58,z],axis=[0,1,0],diameter=6.6,
        depth=12,slot_length=16.6,slot_direction=[0,0,1],
        callout="6.6 W x16.6 total-length slot THRU, R3.3 ends"))
    return shape.cut(cutter)


def add(pn,name,shape,holes=None,notes=None,material="Aluminium 6061-T6",
        process="CNC mill / drill / tap",motion="HeadZ",purchased=False,
        purchase_pn=None):
    shape=shape.removeSplitter()
    if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1:
        raise ValueError("Invalid or disconnected finished head part: "+pn)
    PARTS[pn]=dict(name=name,shape=shape,holes=holes or [],notes=notes or [],
        material=material,process=process,qty=1,motion_group=motion,
        coordinate_system="machine_global_neutral_focus",
        assembly_placements=[App.Placement()],purchased=purchased,
        purchase_pn=purchase_pn)
    return PARTS[pn]


def _hex(af,height):
    r=af/sqrt(3)
    p=[V(r*cos(i*pi/3),r*sin(i*pi/3),0) for i in range(6)]
    return Part.Face(Part.makePolygon(p+[p[0]])).extrude(V(0,0,height))


def _orient(shape,seat,axis):
    shape=shape.copy()
    shape.Placement=App.Placement(V(*seat),App.Rotation(V(0,0,1),V(*axis)))
    return shape


def screw(pn,d,length,seat,axis,source,target,engagement,motion="HeadZ",
          note="",kind="ISO4762"):
    dims={3:(5.5,3,2.5),4:(7,4,3),5:(8.5,5,4),6:(10,6,5)}
    dk,k,key=dims[d]
    head=cyl(dk,k,(0,0,-k))
    # A real hex-key opening, not an uncut cylindrical dummy head.
    recess=_hex(key,k/2+0.1)
    recess.translate(V(0,0,-k-0.05))
    head=head.cut(recess)
    shp=_orient(head.fuse(cyl(d,length,(0,0,0))),seat,axis)
    purchase="%s-M%dx%d"%(kind,d,length)
    add(pn,purchase,shp,notes=["Nominal thread-major envelope; helical threads omitted.",note],
        material="Steel fastener, specified finish and grade on purchase order",
        process="Purchase standard fastener",motion=motion,purchased=True,purchase_pn=purchase)
    JOINTS.append(dict(id=pn,bolt=purchase,seat=list(seat),axis=list(axis),
        source=source,target=target,engagement_mm=engagement,
        intentional_contact="thread major cylinder inside tapped minor bore",
        threaded_parts=[source] if "STOP-SCREW" in pn else [target],
        notes=note))


def washer(pn,d,od,t,origin,axis=(0,0,1),motion="Fixed"):
    shape=cyl(od,t,(0,0,0)).cut(cyl(d+0.4,t+0.2,(0,0,-0.1)))
    add(pn,"M%d plain washer"%d,_orient(shape,origin,axis),
        notes=["Plain washer nominal OD%.1f, ID%.1f, thickness%.1f mm."%(od,d+0.4,t)],
        material="Steel",process="Purchase",motion=motion,purchased=True,
        purchase_pn="DIN125A-M%d"%d)


def nut(pn,d,af,h,origin,axis=(0,0,1),motion="Fixed"):
    shape=_hex(af,h).cut(cyl(d,h+0.2,(0,0,-0.1)))
    add(pn,"M%d DIN934 hexagon nut"%d,_orient(shape,origin,axis),
        notes=["Nominal thread envelope; AF%.1f, height%.1f mm."%(af,h)],
        material="Steel",process="Purchase",motion=motion,purchased=True,
        purchase_pn="DIN934-M%d"%d)


def build_parts(include_hardware=True):
    PARTS.clear(); JOINTS.clear()
    # Two-piece clamp: a genuine front-removable jaw, 1mm split, and a rigid
    # rear strap to the moving plate. Bore is finish-machined as a matched pair.
    annulus=cyl(50,20,(0,0,230)).cut(cyl(30.1,20.2,(0,0,229.9)))
    rear=annulus.common(box((70,24.5,20),(-35,0.5,230)))
    rear=fuse([rear,box((68,20,20),(-34,17,230)),
        box((16,10,20),(-50,27,230)),box((16,10,20),(34,27,230)),
        box((14,19.5,20),(-27,0.5,230)),box((14,19.5,20),(13,0.5,230))])
    rear=fillet_parallel_edges(rear,[(-34,27,0),(34,27,0)],2,3)
    rear=rear.cut(cyl(30.1,20.2,(0,0,229.9)))
    holes=[]
    for x in (-42,42):
        rear=hole(rear,holes,(x,26.9,240),(0,1,0),5.5,10.2,"M5 clearance THRU")
    for x in (-20,20):
        rear=hole(rear,holes,(x,0.4,240),(0,1,0),3.3,14.1,
            "M4x0.7 depth12 from split face; drill depth14")
    add("H201","Tube clamp rear jaw and bolted arm",rear,holes,
        ["Matched-pair nominal bore30.10; verify actual tube OD before finish bore.",
         "Tube nominal OD30.00. Bore clearance is not a qualified grip force.",
         "Rear flat Y37; two accessible M5x20 bolts at X+/-42,Z240.",
         "Rear strap X+/-34,Y17..37 connects both lateral ears to the semiring.",
         "Machine with front jaw using1.00mm split shim; deburr all tube contact edges.",
         "Coarse axial tube setup allowed; add witness mark after focus calibration."])
    front=annulus.common(box((70,24.5,20),(-35,-25,230)))
    front=fuse([front,box((14,19.5,20),(-27,-20,230)),
                       box((14,19.5,20),(13,-20,230))])
    front=front.cut(cyl(30.1,20.2,(0,0,229.9)))
    holes=[]
    for x in (-20,20):
        front=hole(front,holes,(x,-20.1,240),(0,1,0),4.5,19.7,
            "M4 clearance THRU; front CB7.5x4, underside seatY-16",7.5,4.1)
    add("H202","Tube clamp removable front jaw",front,holes,
        ["20mm axial clamp length; front jaw is fully removable for tube installation.",
         "Two M4x25 bolts:4mm flush heads,16.5mm grip to rear face,8.5mm engagement.",
         "Front screw access is from negativeY. Tighten alternately; torque/grip needs qualification.",
         "Do not close split to zero or crush optical tube; no clamping load is calculated."])

    moving=box((120,8,110),(-60,37,210)); holes=[]
    for railx in (-25,25):
        for x in (railx-10,railx+10):
            for z in (255,275):
                moving=hole(moving,holes,(x,36.9,z),(0,1,0),3.4,8.2,
                    "M3 clearance THRU; front CB6.2x3, seatY40",6.2,3.1)
    for x in (-42,42):
        moving=hole(moving,holes,(x,36.9,240),(0,1,0),4.2,8.2,"M5x0.8 THRU")
    for z in (290,302):
        moving=hole(moving,holes,(55,45.1,z),(0,-1,0),3.3,8.2,"M4x0.7 THRU")
    add("H203","Z moving optical-head plate",moving,holes,
        ["Block-contact datum Y45; front Y37; size120x110x8.",
         "M3x8 block bolts seatY40 and engage3mm into blocks atY45.",
         "Clamp M5x20 screws protrude2mm behind plate; keep their X+/-42 zones clear.",
         "Fine initial focus window is -0.3..+5mm, adjusted stops not a metrology datum."])

    back=box((250,12,260),(-80,58,190)); holes=[]
    for x in (-48,48):
        back=hole(back,holes,(x,57.9,417.5),(0,1,0),6.6,12.2,"M6 clearance THRU")
    for x in (-25,25):
        for n in range(6):
            back=hole(back,holes,(x,57.9,210+25*n),(0,1,0),2.5,8.1,
                "M3x0.5 depth6; drill depth8 from datumY58")
    for x in (71,109):
        for z in (245.25,334.75):
            back=slot(back,holes,x,z)
    for x in (-60,-50):
        for z in (207,329):
            back=hole(back,holes,(x,57.9,z),(0,1,0),3.3,10.1,
                "M4x0.7 depth8; drill depth10, adjustable-stop bracket")
    service=fuse([box((10,12.2,17.3),(50,57.9,289.7)),
        cyl(10,12.2,(55,57.9,289.7),(0,1,0)),
        cyl(10,12.2,(55,57.9,307),(0,1,0))])
    back=back.cut(service)
    holes.append(dict(center=[55,58,298.35],axis=[0,1,0],diameter=10,
        depth=12,slot_length=27.3,slot_direction=[0,0,1],
        callout="10W x27.3 total capsule rear Allen-key service window; end centresZ289.7/307"))
    add("H204","Z fixed datum backplate",back,holes,
        ["Front rail datumY58; beam-contact rearY70;250x260x12.",
         "MGN12R145 ordered E10mm each end: holesZ210..335 at25 pitch; confirm ordered drawing.",
         "Six rail holes per rail, not an arbitrary pre-cut clone pattern.",
         "Four support foot slots give+/-5mm axial setup; align real bearing housings before tightening.",
         "Backplate-to-beam two M6x25 bolts give13mm nominal beam engagement.",
         "Actual10x27.3 rear tool-access capsuleX55 covers adapter bolts over initial focus window.",
         "Deburr0.3mm; establish common rail datum by machining and inspection, not print compensation."],motion="Fixed")

    # Flange is at270..275; the adapter must sit ABOVE it. Main nut extends
    # upward through this22.5 bore; it cannot be supported on the free end.
    horizontal=box((73,57,8),(45,0,275))
    horizontal=horizontal.cut(box((16,45,8.2),(45,0,274.9)))
    rearleg=box((15,8,35),(45,45,275))
    bracket=fuse([horizontal,rearleg]); holes=[]
    # A real6mm corner relief removes material instead of adding an internal
    # fillet into the adjacent moving plate's volume.
    bracket=bracket.cut(cyl(6,8.2,(61,45,274.9))).removeSplitter()
    bracket=hole(bracket,holes,(90,28,274.9),(0,0,1),22.5,8.2,
        "Nut main body clearance22.5 THRU; no contact with secondary nut")
    for x,y in ((105.5,28),(90,43.5),(74.5,28),(90,12.5)):
        bracket=hole(bracket,holes,(x,y,274.9),(0,0,1),4.2,8.2,
            "M5x0.8 THRU on PCD31; nut flange below at270..275")
    for z in (290,302):
        bracket=hole(bracket,holes,(55,53.1,z),(0,-1,0),4.5,8.2,
            "M4 clearance THRU; rear CB7.5x4, underside seatY49",7.5,4.1)
    add("H205","Z nut main-flange L adapter",bracket,holes,
        ["Flange mounting faceZ275; main-body clearance bore22.5 centered90,28.",
         "Changed rear extent58 to57 for1mm clearance to fixed backplateY58.",
         "Changed vertical leg top305 to310: Z302 CB7.5 otherwise breaks out.",
         "Rear leg onlyX45..60,Y45..53. Notched lower-left avoids moving plate.",
         "2xM4x12 after CB seatY49 end flush atY37,8mm plate engagement.",
         "4xM5x16 from flange faceZ270:8mm plate engagement,3mm tip protrusion above283.",
         "Secondary nut/spring and factory set screws remain free; never clamp spring stack.",
         "Actual6mm through corner relief at61,45 avoids an unmachinable sharp notch without encroaching on moving plate.",
         "External edge deburr0.3; vertical-leg thickness8mm is milled in a second setup."])

    # Outboard fixed stop brackets; their rear legs clear the guide blocks and
    # plate by5mm inY. Screws contact the moving plate's horizontal edges.
    for label,basez,top,fixz in (("LOW",190,False,207),("UP",317,True,329)):
        hz=337 if top else 190
        stop=fuse([box((20,27,8),(-65,31,hz)),
                   box((20,8,28),(-65,50,basez))]); holes=[]
        stop=fillet_parallel_edges(stop,[(0,50,337 if top else 198)],0,3)
        stop=hole(stop,holes,(-55,41,hz-.1),(0,0,1),3.3,8.2,"M4x0.7 THRU stop adjustment")
        for x in (-60,-50):
            stop=hole(stop,holes,(x,49.9,fixz),(0,1,0),4.5,8.2,"M4 clearance THRU")
        add("H206"+label,"Z "+label.lower()+" adjustable-stop L bracket",stop,holes,
            ["M4x20 full-thread stop screw plus DIN934 M4 locknut; actual end geometry inspected before use.",
             "Contact atX-55,Y41, outboard of guides and tube.",
             "Bench-adjust lower tipZ209.7 and upper tipZ325 AFTER actual optics setup.",
             "These are adjustable safety stops, not positioning/accuracy references.",
             "Initial permitted head motion-0.3..+5mm; ensure objective, glass, clip and condenser clearance.",
             "Rear leg fixed by2xM4x16 into8mm blind tapped backplate engagement.",
             "Inside L corner has actual R3 fillet; verify tool access on first article."],motion="Fixed")

    if include_hardware:
        for side,x in (("L",-42),("R",42)):
            screw("HF-CLAMP-M5-"+side,5,20,(x,27,240),(0,1,0),"H201","H203",8,
                note="2mm tip protrudes behindY45. Head and key accessed fromfrontY27.")
        for side,x in (("L",-20),("R",20)):
            screw("HF-JAW-M4-"+side,4,25,(x,-16,240),(0,1,0),"H202","H201",8.5)
        for i,railx in enumerate((-25,25)):
            for j,x in enumerate((railx-10,railx+10)):
                for k,z in enumerate((255,275)):
                    screw("HF-BLOCK-%d%d%d"%(i,j,k),3,8,(x,40,z),(0,1,0),"H203","MGN12H-Z%d"%i,3)
            for n in range(6):
                screw("HF-RAIL-%d%d"%(i,n),3,8,(railx,54.5,210+25*n),(0,1,0),
                    "MGN12R145-Z%d"%i,"H204",4.5,motion="Fixed",
                    note="Confirm rail counterbore residual web3.5mm on ordered drawing.")
        for label,x in (("L",-48),("R",48)):
            screw("HF-BEAM-"+label,6,25,(x,58,417.5),(0,1,0),"H204","M203",13,motion="Fixed")
        for label,z in (("LOW",245.25),("UP",334.75)):
            for side,x in (("L",71),("R",109)):
                s=label+"-"+side
                screw("HF-SUPPORT-"+s,6,60,(x,21.4,z),(0,1,0),"MTWZ8/MTUZ8-Z","H204 + nut",5,
                    motion="Fixed",note="35mm foot+12mm plate+two1.6mm washers+5mm nut; tipY81.4.")
                washer("HF-SUPPORT-WF-"+s,6,12,1.6,(x,21.4,z),(0,1,0))
                washer("HF-SUPPORT-WR-"+s,6,12,1.6,(x,70,z),(0,1,0))
                nut("HF-SUPPORT-N-"+s,6,10,5,(x,71.6,z),(0,1,0))
        for z in (290,302):
            screw("HF-NUT-PLATE-%d"%z,4,12,(55,49,z),(0,-1,0),"H205","H203",8)
        for i,(x,y) in enumerate(((105.5,28),(90,43.5),(74.5,28),(90,12.5))):
            screw("HF-NUT-FLANGE-%d"%i,5,16,(x,y,270),(0,0,1),"MTBLR12-Z","H205",8,
                note="3mm tip protrusion aboveZ283; flange5+adapter8mm.")
        for label,fixz,seat,axis,nutbase in (("LOW",207,(-55,41,189.7),(0,0,1),(-55,41,198)),
                ("UP",329,(-55,41,345),(0,0,-1),(-55,41,333.8))):
            for i,x in enumerate((-60,-50)):
                screw("HF-STOP-MOUNT-"+label+str(i),4,16,(x,50,fixz),(0,1,0),
                    "H206"+label,"H204",8,motion="Fixed")
            screw("HF-STOP-SCREW-"+label,4,20,seat,axis,"H206"+label,"stop locknut",11.2,
                motion="Fixed",note="Accu SSC-M4-20-A2 full-thread; hand adjust and lock after physical clearance calibration.")
            nut("HF-STOP-NUT-"+label,4,7,3.2,nutbase,motion="Fixed")
    return PARTS


def _serializable_entry(entry):
    return {k:v for k,v in entry.items() if k not in ("shape","assembly_placements")}


def validate_and_export(output_dir):
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    parts=build_parts()
    report=dict(revision="R2-head",units="mm",status="PASS",facts=[],assumptions=[],
        not_tested=["Clamp grip/slip/optical tube distortion and tightening torque",
            "Fastener strength, fatigue, vibration, Z gravity/braking and backlash",
            "Real machining, fits, thread depth, supplied component tolerances and optics",
            "Whole machine collisions and wiring; integration validation is separate",
            "Static stop shapes are nominal setup positions, not calibrated safety certification"],
        focus_limits=list(FOCUS_LIMITS),optical_datums=OPTICAL_DATUMS,
        sources=SOURCES,parts={},joints=JOINTS,checks=[])
    for pn,p in parts.items():
        shp=p["shape"]
        info=_serializable_entry(p)
        info.update(valid=shp.isValid(),closed=shp.isClosed(),solids=len(shp.Solids),
            volume=shp.Volume,bounds=[shp.BoundBox.XMin,shp.BoundBox.XMax,
                shp.BoundBox.YMin,shp.BoundBox.YMax,shp.BoundBox.ZMin,shp.BoundBox.ZMax])
        if not p["purchased"]:
            target=out/(pn+".step"); shp.exportStep(str(target))
            rt=Part.Shape(); rt.read(str(target))
            info["roundtrip"]={"valid":rt.isValid(),"closed":rt.isClosed(),
                "solids":len(rt.Solids),"volume_error":abs(rt.Volume-shp.Volume)}
            info["roundtrip_pass"]=rt.isValid() and rt.isClosed() and len(rt.Solids)==1 and abs(rt.Volume-shp.Volume)<0.001
        else:
            info["roundtrip_pass"]=None
        if not (info["valid"] and info["closed"] and info["solids"]==1):
            report["status"]="FAIL"
        if info["roundtrip_pass"] is False:
            report["status"]="FAIL"
        report["parts"][pn]=info
    custom=[pn for pn,p in parts.items() if not p["purchased"]]
    for i,a in enumerate(custom):
        for b in custom[i+1:]:
            volume=parts[a]["shape"].common(parts[b]["shape"]).Volume
            if volume>1e-5:
                report["checks"].append(dict(test="custom_part_intersection",a=a,b=b,volume=volume,pass_check=False))
                report["status"]="FAIL"
    # Actual nominal hardware against every custom solid. Only the explicitly
    # called-out threaded target/source is omitted from the interference test.
    hardware_hits=[]
    for joint in JOINTS:
        pn=joint["id"]
        for c in custom:
            if c in joint["threaded_parts"]: continue
            volume=parts[pn]["shape"].common(parts[c]["shape"]).Volume
            if volume>1e-5:
                hardware_hits.append(dict(fastener=pn,part=c,volume=volume))
    report["checks"].append(dict(test="fasteners_vs_nonthreaded_custom_parts",
        positive_intersections=hardware_hits,pass_check=not hardware_hits))
    if hardware_hits: report["status"]="FAIL"
    # Straight Allen-key approach envelopes: only the shaft needs to enter a
    # recess. The exterior head itself was checked above. Existing target part
    # threads are never skipped from these approach-volume checks.
    access_failures=[]
    for joint in JOINTS:
        if "HF-RAIL" in joint["id"] or "HF-BLOCK" in joint["id"]:
            # Rail/block screw access is verified at assembly sequence step,
            # before mounting headplate/clamp; final optical head covers some.
            continue
        screw_part=parts[joint["id"]]
        d=int(joint["bolt"].split("-M")[1].split("x")[0])
        k=d; key={3:2.5,4:3,5:4,6:5}[d]
        axis=V(*joint["axis"]); seat=V(*joint["seat"])
        start=seat-axis*(k+0.1)
        access=Part.makeCylinder(key/2+0.25,30,start,-axis)
        for c in custom:
            volume=access.common(parts[c]["shape"]).Volume
            if volume>1e-5:
                access_failures.append(dict(fastener=joint["id"],blocked_by=c,volume=volume))
    report["checks"].append(dict(test="straight_30mm_key_approach_except_sequence_installed_guides",
        blocked=access_failures,pass_check=not access_failures))
    if access_failures: report["status"]="FAIL"
    # Positive-clearance reference tube does not represent elastic clamp closure.
    tube=cyl(30,111.5,(0,0,143.3))
    for pn in ("H201","H202"):
        clearance=parts[pn]["shape"].distToShape(tube)[0]
        report["checks"].append(dict(test="tube_nominal_bore_clearance",part=pn,
            minimum_clearance=clearance,pass_check=abs(clearance-.05)<1e-4))
        if abs(clearance-.05)>=1e-4: report["status"]="FAIL"
    for q in FOCUS_LIMITS:
        objective_gap=99.3+q-97.97
        moving=parts["H203"]["shape"].copy(); moving.translate(V(0,0,q))
        for pn in ("H204","H206LOW","H206UP"):
            volume=moving.common(parts[pn]["shape"]).Volume
            report["checks"].append(dict(test="moving_plate_static_limit",q=q,
                fixed=pn,intersection_volume=volume,pass_check=volume<1e-5))
            if volume>=1e-5: report["status"]="FAIL"
        report["facts"].append("Nominal objective-front to0.17mm coverslip top gap at q=%g is%.3fmm."%(q,objective_gap))
    report["facts"].append("All7 custom aluminium parts valid, closed, single solid and STEP round-tripped." if report["status"]=="PASS" else "Check failed entries before release.")
    report["assumptions"]=["Actual tube30.00OD; paired clamp bore nominal30.10.",
        "Slide1.0mm and coverslip0.17mm nominal at tray92; actual stock measured before focus setup.",
        "HIWIN145mm rail is ordered with10mm end distances and six25mm pitch holes.",
        "Nominal screw lengths, washer/nut envelopes and straight tool axes; threads represented by minor-bores and major cylinders.",
        "No purchased COTS support/rail/optics meshes duplicated here; final integration must check those separately."]
    (out/"head-r2-validation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report


if __name__=="__main__":
    p=build_parts()
    print("Head R2: %d static parts, %d defined fastener joints"%(len(p),len(JOINTS)))
