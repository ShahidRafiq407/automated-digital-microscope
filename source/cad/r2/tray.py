"""Five-seat R2 tray, lift-and-swivel clamps and first-article coupons.

Coordinates are tray-local: the original 178 x 111 mm rectangle starts at 0,0.
The machine assembly places it at (-89, -55.5, Ztray). `shape` is the actual
manufacturing/free shape. `assembly_shape`, where present, is a stated static
loaded reference shape, not a solved elastic response or a force qualification.
"""
from math import cos, sin, pi, sqrt
from pathlib import Path
import json

import FreeCAD as App
import Part

SEATS = [(47.5,22.5),(130.5,22.5),(47.5,55.5),(130.5,55.5),(89.0,88.5)]
CLIP_ANCHORS = [(-6.0,22.5,0.0),(184.0,22.5,180.0),
                (-6.0,55.5,0.0),(184.0,55.5,180.0),(40.0,88.5,0.0)]
MOUNT_CENTERS = [(-8.0,12.5),(186.0,12.5),(-8.0,98.5),(186.0,98.5)]
TRAY_SIZE = (178.0,111.0,6.0)
POCKET_SIZE = (77.6,27.6,1.2)
NOMINAL_GLASS = (76.0,26.0,1.0)
GLASS_TOP = 5.8
PIVOT_FLOOR = 5.0
NUT_TRAP_AF = 5.8
NUT_TRAP_Z = 1.2
NUT_TRAP_HEIGHT = 2.6
NOMINAL_DEFLECTION = 0.20
OPEN_LIFT = 0.75


def _box(l,w,h,x=0,y=0,z=0):
    return Part.makeBox(l,w,h,App.Vector(x,y,z))


def _cyl(r,h,x=0,y=0,z=0):
    return Part.makeCylinder(r,h,App.Vector(x,y,z))


def _fuse(shapes):
    result = shapes[0]
    for item in shapes[1:]:
        result = result.fuse(item)
    return result.removeSplitter()


def _hex(af,h,x=0,y=0,z=0):
    # Opposing horizontal flats at y=+/-af/2 permit side insertion along X.
    r=af/sqrt(3.0)
    vertices=[App.Vector(x+r*cos(i*pi/3),y+r*sin(i*pi/3),z) for i in range(6)]
    return Part.Face(Part.makePolygon(vertices+[vertices[0]])).extrude(App.Vector(0,0,h))


def _nut_trap(shape,x,y,af=5.8,entry="left",edge=None):
    tools=[_hex(af,NUT_TRAP_HEIGHT,x,y,NUT_TRAP_Z),
           _cyl(1.7,6.2,x,y,-0.1),
           _cyl(5.3,1.1,x,y,5.0)]
    if entry=="left":
        start = -16.1 if edge is None else edge
        tools.append(_box(x-start,af,NUT_TRAP_HEIGHT,start,y-af/2,NUT_TRAP_Z))
    elif entry=="right":
        stop=194.1 if edge is None else edge
        tools.append(_box(stop-x,af,NUT_TRAP_HEIGHT,x,y-af/2,NUT_TRAP_Z))
    else:
        # Fifth internal anchor: drop a nut into the access well, then slide it
        # 11 mm horizontally under the intact pivot-seat roof.
        tools.append(_cyl(4.1,4.9,x-11,y,1.2))
        tools.append(_box(11,af,NUT_TRAP_HEIGHT,x-11,y-af/2,NUT_TRAP_Z))
    return shape.cut(_fuse(tools)).removeSplitter()


def _seats(shape,seats):
    for x,y in seats:
        for tool in [_box(77.6,27.6,1.3,x-38.8,y-13.8,4.8),
                     _box(60,25,6.2,x-30,y-12.5,-0.1),
                     _box(64,26.5,3.1,x-32,y-13.25,-0.1)]:
            shape=shape.cut(tool)
    return shape.removeSplitter()


def tray_shape():
    pieces=[_box(*TRAY_SIZE)]
    for x,y in MOUNT_CENTERS:
        pieces.append(_cyl(8,6,x,y))
        # A circle tangent to the base is insufficient: each ear has a wide
        # rectangular bridge with a positive-area connection to the rectangle.
        pieces.append(_box(11,16,6,-8 if x<0 else 175,y-8))
    for x,y,_ in CLIP_ANCHORS[:4]:
        pieces.append(_cyl(8,6,x,y))
        pieces.append(_box(10,16,6,-6 if x<0 else 174,y-8))
    result=_seats(_fuse(pieces),SEATS)
    for x,y in MOUNT_CENTERS:
        result=result.cut(_cyl(2.25,6.2,x,y,-0.1))
    for i,(x,y,_) in enumerate(CLIP_ANCHORS):
        result=_nut_trap(result,x,y,entry="well" if i==4 else "left" if x<0 else "right")
    return result.removeSplitter()


def _leaf_section(x,deflection):
    lower=1.8+deflection
    pts=[App.Vector(x,-4,lower),App.Vector(x,4,lower),
         App.Vector(x,4,lower+1.2),App.Vector(x,-4,lower+1.2)]
    return Part.makePolygon(pts+[pts[0]])


def clamp_shape(loaded=False):
    pivot=_cyl(5,3)
    if loaded:
        sections=[]
        for x in (3.0,5.0,8.0,11.0,14.0,18.0,22.0):
            xi=max(0.0,min(1.0,(x-5.0)/17.0))
            d=NOMINAL_DEFLECTION*(3*xi*xi-xi*xi*xi)/2.0
            sections.append(_leaf_section(x,d))
        leaf=Part.makeLoft(sections,True,False)
        toe=_box(4,8,1.2,18,-4,0.8)
    else:
        leaf=_box(19,8,1.2,3,-4,1.8)
        toe=_box(4,8,1.2,18,-4,0.6)
    shape=_fuse([pivot,leaf,toe]).cut(_cyl(1.7,3.2,0,0,-0.1)).removeSplitter()
    return shape


def _washer(outer,inner,height):
    return _cyl(outer/2,height).cut(_cyl(inner/2,height+.2,0,0,-.1)).removeSplitter()


def _button_screw(d,length,head_d,head_h):
    # Purchased hardware envelope. No helical thread or exact dome is claimed.
    return _fuse([_cyl(d/2,length,0,0,-length),_cyl(head_d/2,head_h)])


def _placement(x,y,z,angle=0):
    return App.Placement(App.Vector(x,y,z),App.Rotation(App.Vector(0,0,1),angle))


def _entry(shape,name,material,process,qty,placements=None,notes=None,**extra):
    if shape.isNull() or not shape.isValid() or not shape.isClosed() or len(shape.Solids)!=1:
        raise RuntimeError("Invalid or disconnected part: "+name)
    return dict(shape=shape,name=name,material=material,process=process,qty=qty,
                notes=notes or [],assembly_placements=placements or [],**extra)


def build_coupon_parts():
    coupon=_box(94,45,6)
    coupon=_fuse([coupon,_cyl(8,6,-6,22.5),_box(10,16,6,-6,14.5)])
    coupon=_seats(coupon,[(47.5,22.5)])
    coupon=_nut_trap(coupon,-6,22.5,entry="left",edge=-14.1)
    result={"C-R2-SEAT":_entry(coupon,"One-seat and actual clamp fit coupon","ABS",
              "FDM trial coupon",1,notes=["Same seat, windows, support lip and nut trap as tray.",
              "Test using an actual prepared slide and one C-R2-CLAMP."])}
    for af in (5.6,5.8,6.0):
        block=_box(24,22,6)
        block=_nut_trap(block,12,11,af=af,entry="left",edge=-.1)
        key="C-R2-NUT-AF"+str(af).replace(".","p")
        result[key]=_entry(block,"M3 captive nut AF{} trial".format(af),"ABS",
              "FDM dimensional coupon",1,notes=["Measure real nut before selecting fit.",
              "A 5.8 mm AF pocket is the current nominal candidate, not a guaranteed fit."])
    hole_block=_box(36,16,6)
    for x,d in zip((5,13,21,29),(3.0,3.2,3.4,3.6)):
        hole_block=hole_block.cut(_cyl(d/2,6.2,x,8,-.1))
    result["C-R2-HOLES"]=_entry(hole_block.removeSplitter(),"M3 pilot/clearance trial",
           "ABS","FDM dimensional coupon",1,notes=["Hole diameters 3.0,3.2,3.4,3.6 mm in X order.",
           "Start with 3.0 mm printed pilot and finish drill to 3.4 mm where accessible; qualify first."])
    for item in result.values():
        item["include_in_assembly"]=False
    return result


def build_parts(include_coupons=True):
    closed=[_placement(x,y,PIVOT_FLOOR,a) for x,y,a in CLIP_ANCHORS]
    loaded=clamp_shape(True)
    parts={
      "T-R2-01":_entry(tray_shape(),"Five-seat carrier with mounting ears and captive nuts",
        "ABS prototype; final material requires receiving/fit qualification","FDM",1,
        [_placement(0,0,0)],notes=["Nominal overall 210 x111 x6 mm; original rectangle178 x111.",
        "Four M4 clearance holes Ø4.5 at(-8/186,12.5/98.5).",
        "Five captive M3 nut slots Z1.2..3.8, side/well loading; roof and floor1.2 minimum.",
        "Right-column slides must be oriented with their labels at the right end.",
        "Print tray flat, underside on bed; qualify short horizontal slot bridges."]),
      "C-R2-CLAMP":_entry(clamp_shape(False),"Lift-and-swivel compliant label clamp",
        "ABS, unfilled, same qualified batch as coupon","FDM, flat top on bed (inverted)",5,closed,
        notes=["Leaf19 x8 x1.2 mm; effective flexible length approximately17 mm.",
        "Free tip is0.20 mm below nominal glass top in closed pose; loaded reference lifts toe0.20 mm.",
        "Loosen M3 screw1.5 turns, manually lift0.75 mm, swivel toward+Y, load, close and gently seat.",
        "Pivot floor is a geometric stop; contact force and creep are NOT qualified.",
        "Toe contacts label only; no specimen/coverslip contact intended."],
        assembly_shape=loaded,free_shape=clamp_shape(False),
        print_transform=_placement(0,0,3),
        open_placements=[_placement(x,y,PIVOT_FLOOR+OPEN_LIFT,90) for x,y,a in CLIP_ANCHORS]),
      "H-M3X8-BH":_entry(_button_screw(3,8,5.7,1.65),"M3 x8 button-head screw, ISO7380-1",
        "Purchased steel/stainless","Purchased",5,
        [_placement(x,y,8.5) for x,y,_ in CLIP_ANCHORS],
        notes=["Use2 mm hex key; max head envelopeØ5.7 x1.65 mm.",
        "Nominal screw tip is0.5 mm ABOVE tray underside closed;1.25 mm above when lifted0.75 mm.",
        "Measure real length/washer stack. No thread or dome detail in envelope."]),
      "H-M3-WASHER":_entry(_washer(7,3.2,.5),"M3 flat washer,7OD x3.2ID x0.5",
        "Purchased steel/stainless","Purchased",5,
        [_placement(x,y,8.0) for x,y,_ in CLIP_ANCHORS]),
      "H-M3-NUT":_entry(_hex(5.5,2.4).cut(_cyl(1.55,2.6,0,0,-.1)).removeSplitter(),
        "M3 hex nut,5.5AF x2.4 high","Purchased steel/stainless","Purchased",5,
        [_placement(x,y,1.4) for x,y,_ in CLIP_ANCHORS],
        notes=["Loaded nut top atZ3.8; M3 thread is schematic, not modeled."]),
      "H-M4X12-BH":_entry(_button_screw(4,12,7.6,2.2),"M4 x12 button-head tray screw",
        "Purchased steel/stainless","Purchased",4,
        [_placement(x,y,6.8) for x,y in MOUNT_CENTERS],
        notes=["Nominal penetration5.2 mm into tapped aluminium frame below tray.",
        "Root frame must supply M4 threads and access at these same coordinates."]),
      "H-M4-WASHER":_entry(_washer(9,4.3,.8),"M4 tray washer,9OD x4.3ID x0.8",
        "Purchased steel/stainless","Purchased",4,
        [_placement(x,y,6.0) for x,y in MOUNT_CENTERS]),
    }
    if include_coupons:
        parts.update(build_coupon_parts())
    # The clamp's common upper face is placed on the print bed; this makes its
    # thin leaf and downward contact toe build without a free-standing start.
    parts["C-R2-CLAMP"]["print_transform"] = App.Placement(
        App.Vector(0,0,3),App.Rotation(App.Vector(1,0,0),180))
    return parts


def validate_and_export(output_dir):
    output=Path(output_dir)
    output.mkdir(parents=True,exist_ok=True)
    parts=build_parts()
    report={"status":"pass","scope":"R2 tray and nominal retention geometry only",
      "not_tested":["actual printed fit","clamp force, fatigue and creep","actual prepared-slide envelope"],
      "parts":{},"nominal_closed_clamp_height_above_tray_bottom_mm":10.15,
      "nominal_M3_screw_tip_above_tray_bottom_mm":.5,
      "nominal_M4_thread_penetration_below_tray_bottom_mm":5.2}
    for number,item in parts.items():
        shape=item["shape"]
        path=output/(number+".step")
        shape.exportStep(str(path))
        reopened=Part.read(str(path))
        ok=reopened.isValid() and len(reopened.Solids)==1 and abs(reopened.Volume-shape.Volume)<.01
        report["parts"][number]={"valid":shape.isValid(),"solids":len(shape.Solids),
          "bounds_mm":[shape.BoundBox.XLength,shape.BoundBox.YLength,shape.BoundBox.ZLength],
          "volume_mm3":shape.Volume,"step_roundtrip":"pass" if ok else "fail"}
        if not ok: report["status"]="fail"
        if item["process"].startswith("FDM"):
            import MeshPart
            printable=shape.copy()
            transform=item.get("print_transform")
            if transform is not None:
                printable.Placement=transform.multiply(printable.Placement)
            bb=printable.BoundBox
            printable.translate(App.Vector(-bb.XMin,-bb.YMin,-bb.ZMin))
            mesh=MeshPart.meshFromShape(Shape=printable,LinearDeflection=.05,
                                      AngularDeflection=.15,Relative=False)
            mesh.write(str(output/(number+".stl")))
            mesh_solid=bool(mesh.isSolid())
            report["parts"][number]["stl_closed_mesh"]=mesh_solid
            if not mesh_solid: report["status"]="fail"
    # Validate closed loaded clamps with nominal slides and tray: geometry only.
    tray=parts["T-R2-01"]["shape"]
    loaded=parts["C-R2-CLAMP"]["assembly_shape"]
    fit=[]
    for i,((sx,sy),place) in enumerate(zip(SEATS,parts["C-R2-CLAMP"]["assembly_placements"]),1):
        glass=_box(76,26,1,sx-38,sy-13,4.8)
        clamp=loaded.copy();clamp.Placement=place
        fit.append({"slide":i,"clamp_glass_intersection_mm3":clamp.common(glass).Volume,
                    "clamp_tray_intersection_mm3":clamp.common(tray).Volume,
                    "minimum_glass_distance_mm":clamp.distToShape(glass)[0]})
    report["closed_fit"]=fit
    if any(r["clamp_glass_intersection_mm3"]>1e-6 or r["clamp_tray_intersection_mm3"]>1e-6 for r in fit):
        report["status"]="fail"
    obstacles=[("tray",tray)]
    for i,(sx,sy) in enumerate(SEATS,1):
        obstacles.append(("slide"+str(i),_box(76,26,1,sx-38,sy-13,4.8)))
        obstacles.append(("coverslip"+str(i),_box(20,20,.17,sx-10,sy-10,5.8)))
    for part_number in ("H-M4X12-BH","H-M4-WASHER"):
        item=parts[part_number]
        for i,placement in enumerate(item["assembly_placements"],1):
            obstacle=item["shape"].copy();obstacle.Placement=placement
            obstacles.append((part_number+str(i),obstacle))
    open_failures=[]
    sample_count=0
    free=parts["C-R2-CLAMP"]["shape"]
    for i,(x,y,start_angle) in enumerate(CLIP_ANCHORS,1):
        for n in range(19):
            angle=start_angle+(90-start_angle)*n/18
            moving=free.copy()
            moving.Placement=_placement(x,y,PIVOT_FLOOR+OPEN_LIFT,angle)
            sample_count+=1
            for obstacle_name,obstacle in obstacles:
                if not moving.BoundBox.intersect(obstacle.BoundBox):
                    continue
                volume=moving.common(obstacle).Volume
                if volume>1e-6:
                    open_failures.append(dict(clamp=i,angle_deg=angle,obstacle=obstacle_name,
                                              intersection_mm3=volume))
    report["manual_opening_sweep"]={"sampled_poses":sample_count,"lift_mm":OPEN_LIFT,
        "angle_step_deg":5.0,"all_open_direction":"+Y","collisions":open_failures,
        "scope":"sampled free clamp at fixed lift; no continuous-motion or elastic-force proof"}
    if open_failures: report["status"]="fail"
    (output/"tray-r2-validation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    if report["status"]=="fail":
        raise RuntimeError("Tray R2 geometry/fit validation failed")
    return report
