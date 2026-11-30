"""R2 teaching brightfield illuminator, dimensions mm, static manufacturing CAD.

Purchased lens/iris are retained in an ABS carrier. CAD optics are mechanical
envelopes/profile approximations, not an optical prescription or a ray trace.
World optical axis is X=Y=0; glass top is Z97.8. Nominal lens vertex Z73.
Use build_parts() metadata placements, as with tray.py, when assembling hardware.
"""
import math
import json
from pathlib import Path
import FreeCAD as App
import Part

V=App.Vector
LENS_TOP=73.0
FOCUS_RANGE=(-15.0,14.0)
LENS_D=25.4
LENS_CT=14.0
LENS_ET=1.41
LENS_R2=70.0
S2_SAG=LENS_R2-math.sqrt(LENS_R2**2-(LENS_D/2)**2)
EDGE_BOTTOM=LENS_TOP-LENS_ET-S2_SAG
EDGE_TOP=LENS_TOP-S2_SAG
PAD=.4
BARREL_BOTTOM=EDGE_BOTTOM-PAD-44.0
BARREL_TOP=EDGE_BOTTOM-PAD
IRIS_BOTTOM=53.0
GLASS_TOP=97.8
# Explicit, bounded instance-pair exceptions for nominal thread envelopes and
# the stated compliant lens-edge contact. Never suppress entire components.
ALLOWED_INTERFERENCES=[]
JOINTS=[]


def interface_ledger():
    allowed=[];joints=[]
    def thread(a,ai,b,bi,eng,limit,reason):
        allowed.append(dict(a=a,ai=ai,b=b,bi=bi,max_volume_mm3=limit,
                            reason=reason,type='nominal_thread_engagement'))
        joints.append(dict(bolt_part=a,bolt_instance=ai,target=b,target_instance=bi,
                           engagement_mm=eng,thread_expected=True,note=reason))
    for i in range(4):
        thread('H-IL-M4X12',i,'M201',0,7.2,29.1,'M4 nominal shaft into M201 M4 tap-drill envelope;7.2mm engagement')
    for i in range(2):
        thread('H-IL-M3X16',i,'IL205',0,6,13.1,'M3 nominal shaft into6mm aluminium web M3 tap drill')
        thread('H-IL-M3X12',i,'H-IL-M3N',i,2.4,4.3,'M3 stand screw into its captured standard steel nut')
    thread('H-IL-PIN',0,'H-IL-M3N',2,2.4,4.3,'M3 safety-slot screw into right-side captured nut')
    thread('H-IL-M4LOCK',0,'H-IL-M4N',0,3.2,11.3,'M4 hand clamp into front captured nut; gentle hand clamp only')
    for i in range(3):
        thread('H-IL-M2X6',i,'IL205',0,3.6,4.2,'M2 clip screw into aluminium M2 tap-drill envelope')
        thread('H-IL-M2X12',i,'H-IL-M2N',i,1.6,1.9,'M2 lens cap screw into radially loaded captured steel nut')
        thread('H-IL-IRISPIN',i,'H-IL-M25N',i,2,3.0,'M2.5 flush iris stop set screw into recessed captured steel nut')
    for i,limit in ((0,.75),(1,.09)):
        allowed.append(dict(a='P-IL-LENS21199',ai=0,b='IL207',bi=i,max_volume_mm3=limit,
            reason='Intentional compliant peripheral silicone seat overlap with approximated purchased lens-edge profile;not a rigid collision',
            type='compliant_seat_contact'))
    return allowed,joints


ALLOWED_INTERFERENCES,JOINTS=interface_ledger()


def box(a,b,c,x=0,y=0,z=0): return Part.makeBox(a,b,c,V(x,y,z))
def cyl(r,h,x=0,y=0,z=0,axis=(0,0,1)):
    return Part.makeCylinder(r,h,V(x,y,z),V(*axis))
def ring(od,id,h,z=0):
    return cyl(od/2,h,z=z).cut(cyl(id/2,h+.2,z=z-.1)).removeSplitter()
def fuse(shapes):
    s=shapes[0]
    for t in shapes[1:]: s=s.fuse(t)
    return s.removeSplitter()
def hexagon(af,h):
    r=af/math.sqrt(3)
    pts=[V(r*math.cos(i*math.pi/3),r*math.sin(i*math.pi/3),0) for i in range(6)]
    return Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,0,h))
def slot(d,travel,center,axis=(0,0,1),direction=(1,0,0),depth=10):
    # Extruded stadium with end centers separated by `travel`.
    c=V(*center); a=V(*axis); u=V(*direction); w=a.cross(u)
    ends=[c+u*(-travel/2),c+u*(travel/2)]
    sh=[Part.makeCylinder(d/2,depth,p,a) for p in ends]
    pts=[ends[0]+w*d/2,ends[1]+w*d/2,ends[1]-w*d/2,ends[0]-w*d/2]
    sh.append(Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(a*depth))
    return fuse(sh)
def placement(x=0,y=0,z=0,axis=(0,0,1)):
    return App.Placement(V(x,y,z),App.Rotation(V(0,0,1),V(*axis)))
def entry(shape,name,material,process,qty=1,places=None,notes=None,holes=None):
    if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1:
        raise ValueError('Invalid illuminator part: '+name)
    return dict(shape=shape.removeSplitter(),name=name,material=material,process=process,
                qty=qty,assembly_placements=places or [placement()],notes=notes or [],holes=holes or [])
def screw(d,length,head_d,head_h):
    return fuse([cyl(d/2,length,z=-length),cyl(head_d/2,head_h)])
def washer(od,id,h): return ring(od,id,h)
def rotated_box(l,w,h,r,ang,z):
    s=box(l,w,h,r,-w/2,z); s.rotate(V(),V(0,0,1),ang); return s
def bore_y(shape,x,y,z,d,depth,direction=1):
    return shape.cut(cyl(d/2,depth,x,y,z,(0,direction,0)))


def build_parts():
    parts={}
    fdm='FDM ABS; qualify fit coupon; no metal threads printed'
    # X centering via four 6 mm travel slots; M4 heads/washer sit 4 mm deep.
    foot=box(72,72,8,-36,-36,10).cut(cyl(23,8.2,z=9.9))
    foot=foot.cut(box(28,14,8.2,-14,12,9.9))
    for x in (-25,25):
        for y in (-25,25):
            foot=foot.cut(slot(4.5,6,(x,y,9.9),depth=8.2))
            foot=foot.cut(slot(10,6,(x,y,14),depth=4.1))
    for x in (-16,16):
        foot=foot.cut(cyl(1.7,8.2,x,31,9.9))
        nut=hexagon(5.8,3.1);nut.translate(V(x,31,10))
        foot=foot.cut(nut)
    parts['IL201']=entry(foot,'Illuminator X-adjustable foot','ABS',fdm,notes=[
        'World Z10..18. M201 base taps at (+/-25,+/-25). Four slots give X +/-3 mm.',
        '4 mm deep cap slots seat 9OD x4.3ID x0.8 washers; M4x12 nominal thread engagement7.2 mm.',
        'Two underside M3 nut traps are loaded BEFORE fastening foot to base.',
        'Central opening/notch clears low LED heatsink through its full adjustment range.'])
    # Stand Y slide, low collar, nut pockets and a rear slotted LED support.
    stand=fuse([box(64,16,4,-32,20,18),box(48,8,33,-24,24,22),
                ring(44,34.4,14,41),box(14,12,13,-7,-32,42),
                box(8,12,12,20,-6,42),box(36,6,14,-18,20,41)])
    stand=stand.cut(cyl(17.2,14.2,z=40.9))
    for x in (-16,16):
        stand=stand.cut(slot(3.4,6,(x,31,17.9),direction=(0,1,0),depth=4.2))
        stand=stand.cut(slot(8,6,(x,31,22),direction=(0,1,0),depth=33.2))
    # Rear base screw heads stay clear for every Y adjustment position.
    for x in (-25,25):
        stand=stand.cut(slot(10.6,6,(x,25,17.9),direction=(0,1,0),depth=37.3))
    # The adjustable LED web passes through the rear foot, mating at Y24.
    stand=stand.cut(box(24.6,4.1,21.4,-12.3,19.9,17.9))
    # Left-side iris lever has its own full-height clearance; front clamp is separate.
    stand=stand.cut(box(6,6,14.2,-22.5,-3,40.9))
    for x in (-8,8):
        stand=stand.cut(slot(3.4,6,(x,23.9,32),axis=(0,1,0),direction=(0,0,1),depth=8.2))
    # Front M4 hand screw uses a side-loaded nut; washer/head remain accessible.
    stand=bore_y(stand,0,-32.1,48,4.5,16)
    nut=hexagon(7.2,3.5);nut.rotate(V(),V(1,0,0),90);nut.translate(V(0,-25,48))
    stand=stand.cut(nut).cut(box(8,3.5,7.2,0,-28.5,44.4))
    # Right-side M3 captive nut/pin, kept away from the rear LED-neck relief.
    stand=stand.cut(cyl(1.7,14,28.1,0,48,(-1,0,0)))
    nut=hexagon(5.8,2.8);nut.rotate(V(),V(0,1,0),90);nut.translate(V(24.2,0,48))
    stand=stand.cut(nut).cut(box(2.8,8,5.8,24.2,0,45.1))
    parts['IL202']=entry(stand,'Y-adjustable stand and focus collar','ABS',fdm,notes=[
        'Y +/-3 via two M3 slots at X+/-16,Y31; nominal bore34.4 for barrelOD34.0. Finish coupon clearance by sanding/reaming.',
        'Fourteen mm tall collar at Z41..55 remains below the moving stage levels.',
        'M4 screw with captured nut bears gently on ABS barrel; deburr its tip and use hand force only. No unmodeled pad is required.',
        'M3 right-side pin enters barrel slot; it limits axial adjustment to -15..+14 and prevents an unclamped drop.',
        'LED rear slot end centers29,35 vs nominal heatsink screw34 give LED adjustment -5..+1 mm.'])
    # Carrier: no custom precision thread. A ledge, soft edge pads and cap retain
    # the optic; the iris is captured by a lower shelf and three radial pins.
    carrier=ring(34,27.8,44,BARREL_BOTTOM)
    carrier=carrier.fuse(ring(27.8,15.5,2,50.6))
    carrier=carrier.fuse(ring(27.8,25.2,.4,BARREL_TOP-.4))
    # Retainer screw bosses are outside lens OD, joined to the barrel wall.
    cap_bottom=EDGE_TOP+PAD
    lens_screws=[]
    for ang in (30,150,270):
        a=math.radians(ang); x=14.8*math.cos(a); y=14.8*math.sin(a)
        carrier=carrier.fuse(cyl(2.0,cap_bottom-BARREL_TOP+.2,x,y,BARREL_TOP-.2))
        carrier=carrier.cut(cyl(1.1,10.5,x,y,cap_bottom-10.5))
        # Radially loaded standard M2 nut, retained by an intact roof. No thin
        # heat-insert wall or unverified insert OD controls this low-load joint.
        pocket=hexagon(4.2,1.8);pocket.rotate(V(),V(0,0,1),30+ang)
        pocket.translate(V(x,y,BARREL_TOP-5.5))
        carrier=carrier.cut(pocket)
        carrier=carrier.cut(rotated_box(5,4.2,1.8,14.8,ang,BARREL_TOP-5.5))
        lens_screws.append((x,y,cap_bottom+2.4))
    # Left-side window gives access to the shortened iris lever, away from clamp.
    carrier=carrier.cut(box(6.6,6,4.2,-18.1,-3,53.1))
    # End centers34.2,62.8, including0.2radial clearance, give -15..+14.
    carrier=carrier.cut(slot(3.4,28.6,(12.9,0,48.5),axis=(1,0,0),direction=(0,0,1),depth=5.0))
    # Narrow rear window clears the fixed LED sink's thermal neck at every focus.
    carrier=carrier.cut(box(6.6,5.5,27.5,-3.3,12.8,BARREL_BOTTOM-.1))
    # Low longitudinal reliefs clear the heads of the three LED edge clips.
    for ang in (30,150,270):
        carrier=carrier.cut(rotated_box(6,6,19.8,12.0,ang,BARREL_BOTTOM-.1))
    # Iris stop screw insert holes: put the pins above the compliant upper pad.
    iris_pin_places=[]
    for ang in (60,180,300):
        a=math.radians(ang);u=(math.cos(a),math.sin(a),0)
        p=V(17*u[0],17*u[1],59.65)
        carrier=carrier.cut(Part.makeCylinder(1.25,8,p,V(-u[0],-u[1],0)))
        pocket=hexagon(5.2,3.0)
        pocket.Placement=placement(17.3*u[0],17.3*u[1],59.65,(-u[0],-u[1],0))
        carrier=carrier.cut(pocket)
        iris_pin_places.append(placement(16.6*u[0],16.6*u[1],59.65,(-u[0],-u[1],0)))
    # Clearance seats around the three peripheral bosses and cap screw shanks.
    for z in (EDGE_BOTTOM-.4,EDGE_TOP):
        carrier=carrier.cut(ring(28.2,25.2,.4,z))
    parts['IL203']=entry(carrier,'Axially sliding lens and iris carrier','ABS',fdm,notes=[
        'Nominal barrelOD34; source lens vertexTOP73. Carrier shift -15..+14 is manual condenser focus, not objectiveZ.',
        'S1 strong aspheric face points DOWN toward LED; S2 R70 weak convex face points UP toward slide.',
        'No claim of an exact molded aspheric surface prescription; purchased lens is not manufactured from this CAD.',
        'Lens edge seats use0.4 mm soft annuli. Buy the 25.4mm lens; never press glass into an undersized printed bore.',
        'M2 cap nuts AF4x1.6 load radially below the lens. M2.5 iris-stop nuts AF5x2.0 sit recessed in radial hex wells; qualify nut-fit coupon.',
        'Original long iris lever is removed. Fit M1.7x0.35 short handle on LEFT within38mm swept diameter, aligned with collar clearance.'])
    cap=ring(34,25.2,2)
    for x,y,z in lens_screws: cap=cap.cut(cyl(1.1,2.2,x,y,-.1))
    parts['IL204']=entry(cap,'Lens peripheral retaining cap','ABS',fdm,
        places=[placement(z=cap_bottom)],notes=['Three M2x12 screws and0.4mm washers; seat against three bosses, do not crush lens.'])
    # LED heat sink, CNC part, source board has NO assumed mounting-hole PCD.
    sink=fuse([cyl(13.6,6,z=20),box(6,14,6,-3,10,20),box(24,6,18,-12,18,20)])
    for x in (-8,8): sink=bore_y(sink,x,24.1,34,2.5,9.1,-1)
    led_clip_places=[]
    for ang in (30,150,270):
        a=math.radians(ang);x=12.1*math.cos(a);y=12.1*math.sin(a)
        sink=sink.cut(cyl(.8,5.1,x,y,20.9))
        led_clip_places.append((x,y,ang))
    sink_holes=[dict(center=[x,24,34],axis=[0,-1,0],diameter=2.5,depth=6,callout='M3x0.5 THRU6mm web') for x in (-8,8)]
    sink_holes += [dict(center=[x,y,26],axis=[0,0,-1],diameter=1.6,depth=5.1,callout='M2x0.4 depth4; drill5.1') for x,y,a in led_clip_places]
    parts['IL205']=entry(sink,'LED heat sink and rear adjustment web','Aluminium6061-T6','CNC mill / drill / tap',holes=sink_holes,notes=[
        'Two M3x0.5 THRU holes atX+/-8,Z34 enter rearY24 through6mm web; six mm nominal thread engagement.',
        'Three M2x0.4 tapped holes on12.1mm radius, usable depth4mm, hold peripheral spring clips.',
        'LED board rests on flatZ26 thermal compound surface; max allowed assembly shift is +1mm, min-5mm.',
        'Fit a physical stop/shim at the top of the rear slots so conservative LEDenvelope never exceedsZ35.',
        'Nominal1W is an electrical rating; qualify continuous temperature and dim with a constant-currentdriver.'])
    # Movable clip geometry uses source 20mm-across-flats star. Contact positions
    # require confirmation on the supplied board; slots avoid trusting notchPCD.
    clip=box(4.3,5,.5,9.2,-2.5,0).cut(slot(2.2,1,(12.1,0,-.1),depth=.7))
    clip_places=[]
    for x,y,ang in led_clip_places:
        pl=App.Placement(V(0,0,27.5),App.Rotation(V(0,0,1),ang));clip_places.append(pl)
    parts['IL206']=entry(clip,'LED adjustable edge spring clip','0.5mm stainless spring sheet','Laser cut / deburr',3,clip_places,
        notes=['Slot1mm radial travel. Position on bare star-board perimeter, away from all solder pads and emitter.',
               'Source notch-hole PCD is not specified; these clips clamp edges instead. Verify real board before final clamp.'])
    # Source lens mechanical visualization. S2 is an actual R70 arc sampled in
    # radius. S1 parabola matches published vertex/edge/CT only: CAD envelope.
    pts=[V(0,0,LENS_TOP-LENS_CT)]
    strong_sag=EDGE_BOTTOM-(LENS_TOP-LENS_CT)
    for i in range(1,25):
        r=12.7*i/24;pts.append(V(r,0,LENS_TOP-LENS_CT+strong_sag*(r/12.7)**2))
    pts.append(V(12.7,0,EDGE_TOP))
    for i in range(23,-1,-1):
        r=12.7*i/24;pts.append(V(r,0,LENS_TOP-(LENS_R2-math.sqrt(LENS_R2**2-r*r))))
    optic=Part.Face(Part.makePolygon(pts+[pts[0]])).revolve(V(),V(0,0,1),360)
    parts['P-IL-LENS21199']=entry(optic,'Edmund21-199 purchased aspheric condenser','H-K51 glass','Purchased',notes=[
        '25.4 +0/-0.2OD; CT14+/-0.3; ET1.41; S2R70; EFL16+/-5%; BFL7.3 at587.6nm.',
        'CAD S1 profile is a mechanical approximation. Source drawing prnt_21199.pdf controls purchased-part envelope.'])
    iris=ring(24,15,5)
    parts['P-IL-IRIS34289']=entry(iris,'Edmund34-289 purchased iris envelope','Brass / steel','Purchased',
        places=[placement(z=IRIS_BOTTOM)],notes=['OD24 x5; variable aperture1.2..15. Model shown fullyopen; leaf/gear internals omitted.'])
    # A short replacement M1.7 screw is installed instead of the long handle.
    parts['H-IL-IRIS-HANDLE']=entry(screw(1.7,5,3,1.2),'M1.7x0.35 short iris handle','Steel','Purchased',
        places=[placement(-17,0,55.5,(-1,0,0))],notes=['Left-facing short handle; set exposed length withinD38 and align with collar slot. Verify delivered lever socket datum.'])
    # LED star envelope is hexagonal20acrossflats with6.1mm nominal total height.
    led=hexagon(20,1.5)
    led=fuse([led,cyl(4,2.6,z=1.5),Part.makeSphere(2,V(0,0,4.1)).common(cyl(4,2.0,z=4.1))])
    parts['P-IL-LED518']=entry(led,'Adafruit518 / Betlux1W white star LED envelope','MCPCB / LED','Purchased',
        places=[placement(z=26)],notes=['Primary datasheet20mmacrossflats, PCB1.5, R1.6 notches; mounting notches omitted.',
        '6000K, rated350mA constantcurrent. No connection to24V; use an appropriate dimmablecurrentdriver.',
        'CRI / histology color performance notspecified; qualify whitebalance and prepared-slideimagequality.'])
    # Soft peripheral retainers; deliberate tiny compressed contact is not a
    # rigid-part collision. Apertures exceed source clear aperture22.86.
    lens_pad=ring(28,25.2,.4)
    for x,y,z in lens_screws:lens_pad=lens_pad.cut(cyl(1.25,.6,x,y,-.1))
    parts['IL207']=entry(lens_pad,'Lens soft peripheral annulus','Silicone sheet0.4mm','Die/laser cut',2,
        [placement(z=EDGE_BOTTOM-.4),placement(z=EDGE_TOP)],notes=['Soft preload only at glass edge; inspect bevel/contact, never tighten through glass.'])
    parts['IL208']=entry(ring(26.8,15.5,.4),'Iris compliant seat annulus','Silicone sheet0.4mm','Die/laser cut',2,
        [placement(z=52.6),placement(z=58)],notes=['Lower shelf Z50.6..52.6; upper radial stop pins lowestZ58.4.'])
    # Purchased fastener envelopes, no helical threads.
    hardware=[
      ('H-IL-M4X12',screw(4,12,7,4),'M4x12 socket head base screw',4,[placement(x,y,14.8) for x in (-25,25) for y in (-25,25)]),
      ('H-IL-M4W',washer(9,4.3,.8),'M4 washer9ODx4.3IDx0.8',4,[placement(x,y,14) for x in (-25,25) for y in (-25,25)]),
      ('H-IL-M3X12',screw(3,12,5.5,3),'M3x12 stand screw',2,[placement(x,31,22.5) for x in (-16,16)]),
      ('H-IL-M3W',washer(7,3.2,.5),'M3 washer7ODx3.2IDx0.5',4,[placement(x,31,22) for x in (-16,16)]+[placement(x,32.5,34,(0,-1,0)) for x in (-8,8)]),
      ('H-IL-M3N',hexagon(5.5,2.4).cut(cyl(1.3,2.6,z=-.1)),'M3 hex nut5.5AFx2.4',3,[placement(x,31,10.7) for x in (-16,16)]+[placement(26.6,0,48,(-1,0,0))]),
      ('H-IL-M3X16',screw(3,16,5.5,3),'M3x16 LED heatsink screw',2,[placement(x,32.5,34,(0,1,0)) for x in (-8,8)]),
      ('H-IL-PIN',screw(3,14,5.5,3),'M3x14 barrel safety slot pin',1,[placement(28.5,0,48,(1,0,0))]),
      ('H-IL-M4LOCK',screw(4,16,8,4),'M4x16 hand clamp screw',1,[placement(0,-33,48,(0,-1,0))]),
      ('H-IL-M4LOCKW',washer(9,4.3,1),'M4 clamp washer9ODx4.3IDx1',1,[placement(0,-32,48,(0,-1,0))]),
      ('H-IL-M4N',hexagon(7,3.2).cut(cyl(1.7,3.4,z=-.1)),'M4 captured nut7AFx3.2',1,[placement(0,-25,48,(0,-1,0))]),
      ('H-IL-M2X12',screw(2,12,3.8,2),'M2x12 lens cap screw',3,[placement(x,y,z) for x,y,z in lens_screws]),
      ('H-IL-M2W',washer(5,2.2,.4),'M2 washer5ODx2.2IDx0.4',6,[placement(x,y,cap_bottom+2) for x,y,z in lens_screws]+[placement(x,y,28) for x,y,a in led_clip_places]),
      ('H-IL-M2X6',screw(2,6,3.8,2),'M2x6 LED clip screw',3,[placement(x,y,28.4) for x,y,a in led_clip_places]),
      ('H-IL-M2N',hexagon(4,1.6).cut(cyl(.8,1.8,z=-.1)),'M2 captive hex nut AF4x1.6',3,[App.Placement(V(x,y,BARREL_TOP-5.4),App.Rotation(V(0,0,1),30+a)) for (x,y,z),a in zip(lens_screws,(30,150,270))]),
      ('H-IL-M25N',hexagon(5,2).cut(cyl(1.05,2.2,z=-.1)),'M2.5 captive hex nut AF5x2.0',3,iris_pin_places),
      ('H-IL-IRISPIN',cyl(1.25,8,z=-8),'M2.5x8 flush socket set screw iris stop',3,[placement(16.8*math.cos(math.radians(a)),16.8*math.sin(math.radians(a)),59.65,(math.cos(math.radians(a)),math.sin(math.radians(a)),0)) for a in (60,180,300)]),
    ]
    for pn,sh,name,qty,places in hardware:
        parts[pn]=entry(sh,name,'Purchased steel/brass','Purchased',qty,places,
            notes=['Schematic envelope only; procure exact stated size; install/qualify received hardware.'])
    return parts


def validate_and_export(output_dir):
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    parts=build_parts()
    report=dict(status='pass',scope='Illuminator topology, nominal dimensions and export roundtrip',parts={},
        focus_lens_vertex_range_mm=[LENS_TOP+d for d in FOCUS_RANGE],highest_retainer_z_mm=EDGE_TOP+PAD+2+FOCUS_RANGE[1],
        highest_cap_fastener_z_mm=EDGE_TOP+PAD+2.4+2+FOCUS_RANGE[1],
        not_tested=['illumination uniformity / optical performance','real lens edge profile/contact',
                    'FDM fit/creep','LED temperature','real iris handle datum','assembled hardware clearance sweep'])
    for pn,p in parts.items():
        sh=p['shape'];sh.exportStep(str(out/(pn+'.step')))
        again=Part.read(str(out/(pn+'.step')))
        volume_error=abs(again.Volume-sh.Volume)
        bbox_error=max(abs(getattr(again.BoundBox,n)-getattr(sh.BoundBox,n)) for n in ('XLength','YLength','ZLength'))
        ok=again.isValid() and len(again.Solids)==1 and volume_error<max(.01,sh.Volume*1e-4) and bbox_error<.05
        report['parts'][pn]=dict(valid=sh.isValid(),solids=len(sh.Solids),volume_mm3=sh.Volume,
            bbox_mm=[sh.BoundBox.XLength,sh.BoundBox.YLength,sh.BoundBox.ZLength],roundtrip='pass' if ok else 'fail',
            step_volume_error_mm3=volume_error,step_bbox_error_mm=bbox_error)
        if not ok:report['status']='fail'
        if p['process'].startswith('FDM'):
            import MeshPart
            normalized=sh.copy();bb=normalized.BoundBox;normalized.translate(V(-bb.XMin,-bb.YMin,-bb.ZMin))
            mesh=MeshPart.meshFromShape(Shape=normalized,LinearDeflection=.05,AngularDeflection=.15,Relative=False)
            mesh.write(str(out/(pn+'.stl')))
            report['parts'][pn]['stl_closed_mesh']=bool(mesh.isSolid())
            if not mesh.isSolid():report['status']='fail'
    (out/'illumination-r2-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if report['status']!='pass':raise RuntimeError('Illuminator export validation failed')
    return report
