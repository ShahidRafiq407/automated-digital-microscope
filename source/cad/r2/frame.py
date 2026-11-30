"""R2 bolted aluminium structure and open-aperture XY carriers.

All dimensions are mm. This module defines actual holes and accessible bolted
joints. Drive/head interfaces are added by the integrated manufacturing build.
No kinematic animation is implemented here.
"""
import FreeCAD as App
import Part

V = App.Vector
PARTS = {}
JOINTS = []


def box(size, origin):
    return Part.makeBox(*size, V(*origin))


def bore(shape, center, axis, diameter, length):
    return shape.cut(Part.makeCylinder(diameter/2, length, V(*center), V(*axis)))


def rounded_window(width, depth, height, origin, radius=3):
    x,y,z=origin
    result=box((width-2*radius,depth,height),(x+radius,y,z))
    result=result.fuse(box((width,depth-2*radius,height),(x,y+radius,z)))
    for cx in (x+radius,x+width-radius):
        for cy in (y+radius,y+depth-radius):
            result=result.fuse(Part.makeCylinder(radius,height,V(cx,cy,z)))
    return result.removeSplitter()


def hole(shape, holes, center, axis, diameter, length, callout,
         counterbore=None, counterbore_depth=None):
    shape = bore(shape, center, axis, diameter, length)
    if counterbore:
        shape = bore(shape, center, axis, counterbore, counterbore_depth)
    holes.append({"center": list(center), "axis": list(axis), "diameter": diameter,
                  "depth": length, "callout": callout,
                  "counterbore": counterbore, "counterbore_depth": counterbore_depth})
    return shape


def add(pn, name, shape, holes, notes, material="Aluminium 6061-T6", process="CNC mill / drill / tap"):
    if shape.isNull() or not shape.isValid() or len(shape.Solids) != 1:
        raise ValueError("Invalid finished part: " + pn)
    PARTS[pn] = dict(name=name, shape=shape.removeSplitter(), holes=holes,
                     material=material, process=process, qty=1, notes=notes)
    return PARTS[pn]


def build_parts():
    PARTS.clear()
    JOINTS.clear()
    # Base. Column and guide-bed screws enter from the accessible underside.
    base = box((580, 440, 10), (-290, -220, 0))
    holes = []
    for x in (-270, 270):
        for y in (80, 100, 120):
            base = hole(base, holes, (x,y,-.1), (0,0,1), 6.6, 10.2,
                        "M6 clearance THRU; underside CB Ø11 x6", 11, 6.1)
    for x in (-145,140):
        for y in (-100,0,100):
            base = hole(base, holes, (x,y,-.1), (0,0,1), 6.6, 10.2,
                        "M6 clearance THRU; underside CB Ø11 x6", 11, 6.1)
    # Illuminator fixing pattern is a defined custom adjustable bracket interface.
    for x,y in ((-25,-25),(25,-25),(-25,25),(25,25)):
        base = hole(base, holes, (x,y,10.1),(0,0,-1),3.3,10.2,"M4 x0.7 THRU")
    add("M201", "Base plate", base, holes,
        ["Deburr all edges0.3mm; underside screw heads flush.",
         "Datum A top face; datum B left edge; datum C front edge.",
         "Guide pads and portal columns are separately bolted; do not print this structural part in ABS."])

    for side,x in (("L",-280),("R",260)):
        column = box((20,60,400),(x,70,10))
        holes=[]
        for y in (80,100,120):
            column = hole(column,holes,(x+10,y,9.9),(0,0,1),5,18.1,"M6 x1 depth16; drill depth18")
            column = hole(column,holes,(x+10,y,410.1),(0,0,-1),5,18.1,"M6 x1 depth16; drill depth18")
            JOINTS.append(dict(bolt="ISO4762-M6x20", seat=(x+10,y,4), axis=(0,0,1),
                               source="M201", target="M202"+side, engagement_mm=14))
        add("M202"+side,"Portal column "+side,column,holes,
            ["Bottom and top mating faces square to column axis.",
             "Identical left/right stock; M6 tapped holes on both ends."])

    beam=box((580,60,15),(-290,70,410))
    holes=[]
    for x in (-270,270):
        for y in (80,100,120):
            beam=hole(beam,holes,(x,y,425.1),(0,0,-1),6.6,15.2,
                      "M6 clearance THRU; top CB Ø11 x3",11,3.1)
            JOINTS.append(dict(bolt="ISO4762-M6x25",seat=(x,y,422),axis=(0,0,-1),
                               source="M203",target="M202"+("L" if x<0 else "R"),engagement_mm=13))
    # Front-face joint for the replaceable Z backplate, installed after rail assembly.
    for x in (-48,48):
        beam=hole(beam,holes,(x,69.9,417.5),(0,1,0),5,18.1,"M6 x1 depth16; drill depth18")
    add("M203","Portal top beam",beam,holes,["Front face Y70 is the Z mounting datum."])

    for side,x in (("L",-160),("R",125)):
        bed=box((30,270,40),(x,-135,10))
        holes=[]
        for y in (-100,0,100):
            bed=hole(bed,holes,(x+15,y,9.9),(0,0,1),5,18.1,
                     "M6 x1 depth16; drill depth18")
            JOINTS.append(dict(bolt="ISO4762-M6x20",seat=(x+15,y,4),axis=(0,0,1),
                               source="M201",target="M204"+side,engagement_mm=14))
        # Specified HIWIN MGNR12,245mm with factory E=10mm ends.
        for n in range(10):
            y=-112.5+25*n
            bed=hole(bed,holes,(x+15,y,50.1),(0,0,-1),2.5,8.1,
                     "M3 x0.5 depth6; drill depth8")
        add("M204"+side,"Y rail datum bed "+side,bed,holes,
            ["Rail contact face Z50: common height within0.03mm after assembly/shimming.",
             "Specify HIWIN MGNR12 length245 and E=10mm at both ends; do not substitute an unknown250mm clone.",
             "M3x8 rail screws:4.5mm nominal engagement when rail residual web is3.5mm."])

    # Y carriage: two rear ears support the X screw units outside the light path.
    yplate=box((330,220,8),(-165,-110,63))
    yplate=yplate.cut(rounded_window(250,144,8.2,(-125,-72,62.9)))
    for x in (-79.75,119.75):
        yplate=yplate.fuse(box((44,85,8),(x-22,98,63)))
    yplate=yplate.fuse(box((61,85,8),(148,98,63)))
    yplate=yplate.removeSplitter()
    # R3 concave profile corners permit an ordinary6mm end mill.
    corner_points=[(x+s*22,110) for x in (-79.75,119.75) for s in (-1,1)]
    corner_points += [(148,110),(165,98)]
    corner_edges=[]
    for edge in yplate.Edges:
        if len(edge.Vertexes)!=2:
            continue
        p,q=[v.Point for v in edge.Vertexes]
        if abs(p.x-q.x)<1e-7 and abs(p.y-q.y)<1e-7 and abs(abs(p.z-q.z)-8)<1e-7:
            if any(abs(p.x-x)<1e-7 and abs(p.y-y)<1e-7 for x,y in corner_points):
                corner_edges.append(edge)
    yplate=yplate.makeFillet(3,corner_edges)
    holes=[]
    for x in (-145,140):
        for dx in (-10,10):
            for y in (-10,10):
                yplate=hole(yplate,holes,(x+dx,y,71.1),(0,0,-1),3.4,8.2,
                            "M3 clearance THRU; top CB Ø6.2 x3",6.2,3.1)
    for y in (-90,90):
        for n in range(10):
            x=-112.5+25*n
            yplate=hole(yplate,holes,(x,y,71.1),(0,0,-1),2.5,8.2,"M3 x0.5 THRU")
    # Bolted nut-bridge interface: clears the guide-block screw pattern.
    for y in (-30,30):
        yplate=hole(yplate,holes,(158,y,71.1),(0,0,-1),4.2,8.2,"M5 x0.8 THRU")
    add("M205","Y carriage and X rail plate",yplate,holes,
        ["M3x8 carriage screws have3mm nominal block engagement with3mm counterbore.",
         "Guide fixing faces Z71; window and concave ear corners have R3 tool radii.",
         "X drive support holes are set by the integrated matched-drive build."])

    xplate=box((230,220,8),(-115,-110,84))
    xplate=xplate.cut(rounded_window(170,144,8.2,(-85,-72,83.9)))
    holes=[]
    for y in (-90,90):
        for x in (-10,10):
            for dy in (-10,10):
                xplate=hole(xplate,holes,(x,y+dy,92.1),(0,0,-1),3.4,8.2,
                            "M3 clearance THRU; top CB Ø6.2 x3",6.2,3.1)
    for x in (-97,97):
        for y in (-43,43):
            xplate=hole(xplate,holes,(x,y,92.1),(0,0,-1),3.3,8.2,"M4 x0.7 THRU; removable tray")
    for x in (-60,-35):
        xplate=hole(xplate,holes,(x,100,92.1),(0,0,-1),4.2,8.2,"M5 x0.8 THRU; X nut bridge standoff")
    add("M206","X carriage and removable-tray interface",xplate,holes,
        ["Inner Y edge is72mm, giving8mm material to the inner guide-bolt centers at80mm.",
         "All four M4 tray screws accessed from above; tray removable independently of guides.",
         "M4x12 +0.8 washer +6mm tray gives5.2mm nominal thread engagement; final screw choice may use M4x14.",
         "Opening internal corners R3; mill with6mm tool."])
    return PARTS


if __name__ == "__main__":
    parts=build_parts()
    print({pn:(p["name"],len(p["holes"]),round(p["shape"].Volume,2)) for pn,p in parts.items()})
