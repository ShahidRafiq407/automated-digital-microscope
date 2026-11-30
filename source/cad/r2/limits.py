"""R2 physical limit switch carriers, independent XY stops and cable anchors.

All geometry is static, machine coordinates, mm. OP positions must be set on the
received switches with continuity measurement: the manufacturer's OP tolerance is
not a positioning accuracy specification. No controller or dynamic model here.
"""
from pathlib import Path
from math import pi, sin, cos, sqrt
import json
import FreeCAD as App
import Part
V=App.Vector
PARTS={}; JOINTS=[]
SOURCE='https://omronfs.omron.com/en_US/ecb/products/pdf/en-d2f.pdf'

def box(a,b,c,x,y,z): return Part.makeBox(a,b,c,V(x,y,z))
def cyl(d,h,p,axis=(0,0,1)): return Part.makeCylinder(d/2,h,V(*p),V(*axis))
def fuse(items):
    s=items[0]
    for t in items[1:]: s=s.fuse(t)
    return s.removeSplitter()
def hole(s,hs,p,axis,d,depth,note,cb=None,cbdepth=None):
    s=s.cut(cyl(d,depth,p,axis))
    if cb: s=s.cut(cyl(cb,cbdepth,p,axis))
    hs.append(dict(center=list(p),axis=list(axis),diameter=d,depth=depth,
                   callout=note,counterbore=cb,counterbore_depth=cbdepth))
    return s
def add(pn,name,s,holes=None,notes=None,material='Aluminium 6061-T6',motion='Fixed',purchased=False,purchase=None):
    s=s.removeSplitter()
    if not s.isValid() or len(s.Solids)!=1: raise ValueError('Invalid limits part '+pn)
    PARTS[pn]=dict(name=name,shape=s,holes=holes or [],notes=notes or [],qty=1,
      material=material,motion_group=motion,purchased=purchased,purchase_pn=purchase,
      process='Purchased; mechanical envelope' if purchased else ('FDM ABS; coupon-qualified' if material=='ABS' else 'CNC mill/drill/tap'))
def mutate(parts,pn,p,axis,d,depth,note,cb=None,cbdepth=None):
    q=parts[pn]; before=q['shape'].Volume
    q['shape']=hole(q['shape'],q['holes'],p,axis,d,depth,note,cb,cbdepth).removeSplitter()
    if before-q['shape'].Volume<1e-3: raise ValueError('Limit interface misses '+pn+' '+str(p))
def transform(s,place):
    t=s.copy();t.Placement=place.multiply(t.Placement);return t
def screw(pn,d,L,p,axis,source,target,eng,motion='Fixed',washer=False):
    dims={2:(3.8,2,1.5),3:(5.5,3,2.5),4:(7,4,3)};hd,hh,key=dims[d]
    r=key/sqrt(3);pts=[V(r*cos(i*pi/3),r*sin(i*pi/3),-hh-.01) for i in range(6)]
    h=cyl(hd,hh,(0,0,-hh)).cut(Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,0,hh/2+.02)))
    place=App.Placement(V(*p),App.Rotation(V(0,0,1),V(*axis)))
    add(pn,'ISO4762-M%dx%d'%(d,L),transform(h.fuse(cyl(d,L,(0,0,0))),place),
      material='Steel',motion=motion,purchased=True,purchase='ISO4762-M%dx%d'%(d,L))
    JOINTS.append(dict(id=pn,bolt='ISO4762-M%dx%d'%(d,L),seat=list(p),axis=list(axis),
      source=source,target=target,threaded_parts=[target],engagement_mm=eng))
    if washer:
        od=5 if d==2 else 7;th=.4 if d==2 else .5
        w=cyl(od,th,(0,0,0)).cut(cyl(d+.2,th+.2,(0,0,-.1)))
        add(pn+'-W','M%d plain washer'%d,transform(w,place),material='Steel',motion=motion,purchased=True,
            purchase='M%d washer OD%g ID%g t%g'%(d,od,d+.2,th))

def switch(name,place,carrier,compression=0):
    # Published body and mounting datums. PCB/terminal internals simplified;
    # exact selected D3 solder terminals are envelope keepouts below the body.
    body=box(12.8,5.8,5,0,0,0)
    for x,d in ((3.15,2.25),(9.65,2.05)):
        body=body.cut(cyl(d,6,(x,-.1,2),(0,1,0)))
    body=body.fuse(cyl(2.2,1-compression,(6.4,2.9,5)))
    add('LS-'+name,'Omron D2F-01F-D3 pin-plunger switch',transform(body,place),
      notes=['Official source '+SOURCE,'Body12.8x5.8x5; mounting pitch6.5; hole centre height2.',
        '0.74N max operating force; OP5.5±0.3; OT minimum0.25mm. Set electrical opening on actual switch.',
        'Terminals/solder and 10mm flexible lead envelope must be kept clear; no internal switch model.',
        'Wire COM/NC; use micro-load current within manufacturer ratings; motor stopping must be commissioned.'],
      material='Purchased switch assembly',purchased=True,purchase='OMRON D2F-01F-D3')
    inv=place.Rotation
    for i,x in enumerate((3.15,9.65)):
        p=place.multVec(V(x,-.4,2));axis=inv.multVec(V(0,1,0))
        # Carriers lie directly after the 5.8mm switch body in local +Y.
        hp=place.multVec(V(x,5.7,2))
        PARTS[carrier]['shape']=hole(PARTS[carrier]['shape'],PARTS[carrier]['holes'],tuple(hp),tuple(axis),1.6,6.2,
            'M2x0.4 depth6; switch mounting; drill6.2').removeSplitter()
        screw('LH-'+name+'-S'+str(i),2,12,tuple(p),tuple(axis),'LS-'+name,carrier,5.8,washer=True)

def build_parts(frame_parts,head_parts):
    PARTS.clear();JOINTS.clear()
    # Y carriage flag: an outer finger gives the rigid stops a different contact
    # path from the plunger. Two tapped holes attach the foot to solid side rail.
    s=fuse([box(50,20,8,-195,30,71),box(30,20,8,-195,30,63)]);hs=[]
    for y in (35,45):
        s=hole(s,hs,(-155,y,70.9),(0,0,1),4.5,8.2,'M4 clearance THRU')
        mutate(frame_parts,'M205',(-155,y,71.1),(0,0,-1),3.3,8.2,'M4x0.7 THRU; Y limit flag')
        screw('LH-YFLAG-'+str(y),4,16,(-155,y,79),(0,0,-1),'L301YF','M205',8,motion='Y')
    add('L301YF','Y moving limit and stop flag',s,hs,motion='Y',notes=['Flag facesY30/50. X−195..−187 rigid contact strip; switch contactsX−175.'])
    for side,origin,depth,hardface in [('N',-44,23.85,-20.15),('P',100.15,23.85,100.15)]:
        s=box(40,depth,53.2,-205,origin,10)
        s=s.fuse(box(8,depth,16.8,-195,origin,63.2)).removeSplitter();hs=[]
        by=-36 if side=='N' else 116
        for x in (-199,-171):
            s=hole(s,hs,(x,by,9.9),(0,0,1),3.3,16.1,'M4x0.7 depth14; drill16, underside')
            mutate(frame_parts,'M201',(x,by,-.1),(0,0,1),4.5,10.2,'M4 clearance THRU; undersideCB7.5x6',7.5,6.1)
            screw('LH-Y'+side+'-BASE'+str(x),4,16,(x,by,6),(0,0,1),'M201','L302Y'+side,12)
        add('L302Y'+side,'Y '+side+' fixed switch carrier and rigid stop',s,hs,
          notes=['Rigid stop faceY%g givesY travel ±50.15mm.'%hardface,
                 'Solid aluminium carrier; set switch OP atY±50 with shim stock and continuity; no switch-body impact.',
                 'Switch nominalOP tolerance±0.3: final lateral setting needs selective shims; target OP-to-stop0.15mm.'])
        # Plate/screw axis through local Y points DOWN (-worldZ).
        rot=App.Rotation(V(1 if side=='N' else -1,0,0),V(0,0,-1),V(0,1 if side=='N' else -1,0),'XYZ')
        p=V(-181.4 if side=='N' else -168.6,-25.5 if side=='N' else 105.5,69)
        switch('Y'+side,App.Placement(p,rot),'L302Y'+side)
    # X flag and carriers ride together with Y; switches face along X, with
    # screw access from above and rigid contacts outside the body width.
    s=fuse([box(20,50,8,30,-140,92),box(20,30,8,30,-140,84)]);hs=[]
    for x in (35,45):
        s=hole(s,hs,(x,-100,91.9),(0,0,1),4.5,8.2,'M4 clearance THRU')
        mutate(frame_parts,'M206',(x,-100,92.1),(0,0,-1),3.3,8.2,'M4x0.7 THRU; X limit flag')
        screw('LH-XFLAG-'+str(x),4,16,(x,-100,100),(0,0,-1),'L301XF','M206',8,motion='X')
    add('L301XF','X moving limit and stop flag',s,hs,motion='X',notes=['Flag facesX30/50. Rigid contact stripY−140..−132.'])
    for side,origin,depth,hardface in [('N',-54,23.85,-30.15),('P',110.15,23.85,110.15)]:
        s=fuse([box(depth,51,6,origin,-150,71),box(depth,40,7.2,origin,-150,77),
                box(depth,8,16.8,origin,-140,84.2)]);hs=[]
        bx=(-48,-38) if side=='N' else (116,126)
        for x in bx:
            s=hole(s,hs,(x,-104,70.9),(0,0,1),4.5,6.2,'M4 clearance THRU')
            mutate(frame_parts,'M205',(x,-104,71.1),(0,0,-1),3.3,8.2,'M4x0.7 THRU; X endstop carrier')
            screw('LH-X'+side+'-BASE'+str(x),4,14,(x,-104,77),(0,0,-1),'L302X'+side,'M205',8,motion='Y')
        add('L302X'+side,'X '+side+' switch carrier and rigid stop',s,hs,motion='Y',
            notes=['Rigid stop faceX%g givesX travel±60.15mm.'%hardface,
                   'Switch is on Y carriage and senses only X relative travel; set actual OP±60 with continuity and shims.'])
        rot=App.Rotation(V(0,-1 if side=='N' else 1,0),V(0,0,-1),V(1 if side=='N' else -1,0,0),'XYZ')
        p=V(-35.5 if side=='N' else 115.5,-113.6 if side=='N' else -126.4,90)
        switch('X'+side,App.Placement(p,rot),'L302X'+side)
        for pn in PARTS:
            if pn.startswith(('LS-X'+side,'LH-X'+side+'-S')): PARTS[pn]['motion_group']='Y'
    # Z endstop flag wraps forward around the left side of the moving plate.
    # It passes before a fixed carrier without touching it. Existing H206 stops
    # remain the independent Z travel stops and must be adjusted on the bench.
    s=fuse([box(38,5.4,16,-90,30,252),box(12,7,16,-64,30,252)]);hs=[]
    for z in (256,264):
        s=hole(s,hs,(-56,29.9,z),(0,1,0),3.4,7.2,'M3 clearance THRU')
        mutate(head_parts,'H203',(-56,36.9,z),(0,1,0),2.5,7.1,'M3x0.5 depth6; drill7, Z limit flag')
        screw('LH-ZFLAG-'+str(z),3,12,(-56,30,z),(0,1,0),'L301ZF','H203',5,motion='HeadZ')
    add('L301ZF','Z moving front-left limit flag',s,hs,motion='HeadZ',notes=['Flag lower252 upper268 at nominal focus. Front paddle endsY35.4; fixed carrier startsY35.8.'])
    s=box(31,22.2,44,-96,35.8,240);hs=[]
    for z in (244,276):
        s=hole(s,hs,(-72,35.7,z),(0,1,0),4.5,22.4,'M4 clearance; frontCB7.5x14.3',7.5,14.3)
        mutate(head_parts,'H204',(-72,57.9,z),(0,1,0),3.3,10.1,'M4x0.7 depth8; drill10; Z switches')
        screw('LH-ZC-'+str(z),4,16,(-72,50,z),(0,1,0),'L302Z','H204',8)
    add('L302Z','Z fixed two-switch carrier',s,hs,notes=['Set lower electricalOP at−0.3 and upper at+5mm; actual H206 stops adjusted0.15mm farther out.',
      'At nominal focus the lower plunger is0.2mm compressed, below its operating point; represented loaded geometry.'])
    switch('ZN',App.Placement(V(-88.9,30,246.2),App.Rotation()),'L302Z',compression=.2)
    switch('ZP',App.Placement(V(-76.1,30,278.5),App.Rotation(V(-1,0,0),V(0,1,0),V(0,0,-1),'XYZ')),'L302Z')
    # Slotted zip-tie saddles: cable is not clamped directly under a screw head.
    s=box(40,4,30,120,70,360);hs=[]
    for x,z in ((128,368),(152,382)):
        s=hole(s,hs,(x,69.9,z),(0,1,0),3.4,4.2,'M3 clearance THRU')
        mutate(head_parts,'H204',(x,70.1,z),(0,-1,0),2.5,8.1,'M3x0.5 depth6; drill8; fixed cable anchor')
        screw('LH-CABLE-'+str(x),3,10,(x,74,z),(0,-1,0),'L303FIX','H204',6)
    for x in (136,144): s=s.cut(box(3.5,4.2,15,x-1.75,69.9,367.5))
    add('L303FIX','Fixed camera/motor service-loop cable tie saddle',s,hs,material='ABS',
      notes=['Use two2.5mm cable ties and soft sleeve. Route camera USB forward then up/outboard; keep a flexible service loop forZ travel.',
             'Cable bend radius and connector strain depend on actual cable; check manually through full travel.'])
    s=box(18,6,12,43,31,309);hs=[]
    for x in (47,57):
        s=hole(s,hs,(x,30.9,315),(0,1,0),3.4,6.2,'M3 clearance THRU')
        mutate(head_parts,'H203',(x,36.9,315),(0,1,0),2.5,7.1,'M3x0.5 depth6; drill7; moving cable saddle')
        screw('LH-MCABLE-'+str(x),3,12,(x,31,315),(0,1,0),'L303MOV','H203',6,motion='HeadZ')
    s=s.cut(box(3.5,6.2,9,50.25,30.9,310.5))
    add('L303MOV','Moving camera cable tie saddle',s,hs,material='ABS',motion='HeadZ',
      notes=['TwoM3x12 into6mm plate threads; fit2.5mm tie through centre slot; soft sleeve protects cable.'])
    return PARTS

def validate(output_dir):
    import frame,head,drives
    f=frame.build_parts();drives.build_parts(f);h=head.build_parts();p=build_parts(f,h)
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    report={'status':'pass','parts':{},'source':SOURCE,'units':'mm','not_tested':[
      'Real switch OP adjustment and minimum current','Motor stopping distance/firmware','Cable bend/strain','Physical first-article fit and strength']}
    for pn,q in p.items():
        q['shape'].exportStep(str(out/(pn+'.step')));s=Part.read(str(out/(pn+'.step')))
        ok=s.isValid() and len(s.Solids)==1 and abs(s.Volume-q['shape'].Volume)<.01
        report['parts'][pn]={'valid':q['shape'].isValid(),'solids':len(q['shape'].Solids),'step_roundtrip':'pass' if ok else 'fail'}
        if not ok:report['status']='fail'
    (out/'limits-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report

if __name__=='__main__':
    import sys
    print(json.dumps(validate(sys.argv[1] if len(sys.argv)>1 else 'output/cad/r2/limits'),indent=2))
