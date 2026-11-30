"""Printed feet and rubber pads, clearing the base's underside fasteners."""
from math import cos,sin,pi,sqrt
import FreeCAD as App
import Part

V=App.Vector
CENTERS=[(x,y) for x in (-225,225) for y in (-190,0,190)]


def build_parts(frame_parts):
    foot=Part.makeCylinder(15,20)
    foot=foot.cut(Part.makeCylinder(2.25,20.2,V(0,0,-.1)))
    r=7.3/sqrt(3)
    points=[V(r*cos(i*pi/3),r*sin(i*pi/3),2.5) for i in range(6)]
    pocket=Part.Face(Part.makePolygon(points+[points[0]])).extrude(V(0,0,3.4))
    entry=Part.makeBox(16,7.3,3.4,V(-16,-3.65,2.5))
    foot=foot.cut(pocket.fuse(entry)).removeSplitter()
    pad=Part.makeCylinder(15,2)
    def entry(shape,name,material,process,z,notes):
        return dict(shape=shape,name=name,material=material,process=process,qty=6,
                    notes=notes,assembly_placements=[App.Placement(V(x,y,z),App.Rotation()) for x,y in CENTERS])
    base=frame_parts["M201"]
    for x,y in CENTERS:
        base["shape"]=base["shape"].cut(Part.makeCylinder(2.25,10.2,V(x,y,-.1)))
        base["holes"].append(dict(center=[x,y,0],axis=[0,0,1],diameter=4.5,depth=10,
                                  callout="M4 clearance THRU; printed foot attachment"))
    return {
        "P209":entry(foot,"Foot with side-entry M4 captive nut","ABS","FDM; floor down; no support in nut slot",-20,
                      ["Ø30x20; M4 nut AF7.3 pocket Z2.5..5.9 from foot bottom.",
                       "M4x30 and0.8mm washer from base top; nominal tip0.8mm above foot bottom.",
                       "Load nut sideways before installing; glue2mm rubber pad to flat underside."]),
        "R209":entry(pad,"Anti-slip foot pad","EPDM rubber,2mm sheet","Cut Ø30; adhesive backing",-22,
                      ["Consumable pad, not a precision datum; attach with thin adhesive.",
                       "22mm total under-base clearance keeps bottom nuts and screw tips off the table."]),
    }
