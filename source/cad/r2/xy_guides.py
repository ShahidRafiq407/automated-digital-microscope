"""Published HIWIN MGN12H / MGNR12 interfaces for the R2 XY assembly."""
import FreeCAD as App
import Part
V=App.Vector
JOINTS=[]


def rail(length=245):
    count=int((length-20)/25)+1
    result=Part.makeBox(12,length,8,V(-6,-length/2,0))
    for i in range(count):
        y=-length/2+10+25*i
        result=result.cut(Part.makeCylinder(1.75,8.2,V(0,y,-.1)))
        result=result.cut(Part.makeCylinder(3,4.6,V(0,y,3.5)))
    return result.removeSplitter()


def block():
    result=Part.makeBox(27,45.4,10,V(-13.5,-22.7,3))
    result=result.cut(Part.makeBox(12.4,45.6,5.2,V(-6.2,-22.8,2.9)))
    for x in (-10,10):
        for y in (-10,10):
            result=result.cut(Part.makeCylinder(1.25,3.6,V(x,y,13.1),V(0,0,-1)))
    return result.removeSplitter()


def build_parts():
    JOINTS.clear()
    parts={}
    for axis,centers,z in (("Y",(-145,140),50),("X",(-90,90),71)):
        for i,c in enumerate(centers,1):
            rotation=App.Rotation() if axis=="Y" else App.Rotation(V(0,0,1),90)
            origin=V(c,0,z) if axis=="Y" else V(0,c,z)
            placement=App.Placement(origin,rotation)
            rp="C210"+axis+"R"+str(i)
            bp="C210"+axis+"H"+str(i)
            for pn,shape,name,purchase in ((rp,rail(),axis+" guide rail "+str(i),"HIWIN MGNR12 length245 E10/E10"),
                                           (bp,block(),axis+" guide block "+str(i),"HIWIN MGN12H, Z0/H matched")):
                shape.Placement=placement
                parts[pn]=dict(name=name,shape=shape,material="Supplier steel assembly",
                    process="Purchased; published interface reference",kind="COTS-reference",purchase=purchase,qty=1,holes=[],
                    notes=["Internal rolling paths/seals simplified; critical mounting dimensions follow manufacturer.",
                           "Rail/block remain paired; rail length245mm with factory E10 ends."])
            for j in range(10):
                p=placement.multVec(V(0,-112.5+25*j,3.5))
                JOINTS.append(dict(bolt="ISO4762-M3x8",seat=tuple(p),axis=(0,0,-1),
                    source=rp,target=("M204"+("L" if c<0 else "R")) if axis=="Y" else "M205",
                    engagement_mm=4.5,thread_expected=True))
            for x in (-10,10):
                for y in (-10,10):
                    p=placement.multVec(V(x,y,18))
                    JOINTS.append(dict(bolt="ISO4762-M3x8",seat=tuple(p),axis=(0,0,-1),
                        source="M205" if axis=="Y" else "M206",target=bp,
                        engagement_mm=3,thread_expected=True))
    return parts
