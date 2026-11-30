"""R2 matched MISUMI Tr12x2 X/Y drives and machinable mounting interfaces.

World-space geometry; no animation. Purchased-part threads/rolling internals are
catalog reference geometry, never custom manufacturing drawings. See the R2
interface schedule for supplier sources, assumptions and adjustable datums.
"""
import math
import FreeCAD as App
import Part

V = App.Vector
PARTS = {}
JOINTS = []
WARNINGS = []
AXES = {
    'X': dict(L=260, origin=(-86.25,154,95), angle=0, nut_s=86.25,
              floating_s=6.5, fixed_s=206, motor_s=295),
    'Y': dict(L=240, origin=(183,-76.25,10), angle=90, nut_s=76.25,
              floating_s=6.5, fixed_s=186, motor_s=275),
}


def box(size, origin):
    return Part.makeBox(*size,V(*origin))


def cylinder(d,length,origin,axis=(1,0,0)):
    return Part.makeCylinder(d/2,length,V(*origin),V(*axis))


def cut_hole(shape, holes, center, axis, diameter, depth, callout,
             cb=None, cb_depth=None):
    shape=shape.cut(cylinder(diameter,depth,center,axis))
    if cb:
        shape=shape.cut(cylinder(cb,cb_depth,center,axis))
    holes.append(dict(center=list(center),axis=list(axis),diameter=diameter,
                      depth=depth,callout=callout,counterbore=cb,
                      counterbore_depth=cb_depth))
    return shape


def slot_z(cx,cy,z,depth,width,center_travel,along='X'):
    r=width/2
    if along=='X':
        result=box((center_travel,width,depth),(cx-center_travel/2,cy-r,z))
        ends=((cx-center_travel/2,cy),(cx+center_travel/2,cy))
    else:
        result=box((width,center_travel,depth),(cx-r,cy-center_travel/2,z))
        ends=((cx,cy-center_travel/2),(cx,cy+center_travel/2))
    for x,y in ends:
        result=result.fuse(cylinder(width,depth,(x,y,z),(0,0,1)))
    return result.removeSplitter()


def add_slot(shape,holes,cx,cy,z,depth,width,travel,along,callout):
    shape=shape.cut(slot_z(cx,cy,z,depth,width,travel,along))
    holes.append(dict(center=[cx,cy,z],axis=[0,0,1],diameter=width,
                      depth=depth,slot_total_length=width+travel,
                      slot_direction=along,callout=callout))
    return shape


def add(pn,name,shape,holes=None,notes=None,kind='CUSTOM',material='Aluminium6061-T6',
        purchase=None,group='Fixed'):
    shape=shape.removeSplitter()
    if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1:
        raise ValueError('Invalid drive part '+pn+' solids='+str(len(shape.Solids)))
    PARTS[pn]=dict(name=name,shape=shape,holes=holes or [],notes=notes or [],
                   material=material,process=('CNC mill/drill/tap' if kind=='CUSTOM' else 'Purchased; reference CAD'),
                   qty=1,kind=kind,purchase=purchase,motion_group=group)
    return PARTS[pn]


def local_point(a,p):
    place=App.Placement(V(*a['origin']),rotation(a))
    return tuple(place.multVec(V(*p)))


def local_vector(a,p):
    return tuple(rotation(a).multVec(V(*p)))


def rotation(a):
    return a.get('rotation',App.Rotation(V(0,0,1),a.get('angle',0)))


def world_shape(a,shape):
    result=shape.copy()
    result.Placement=App.Placement(V(*a['origin']),rotation(a)).multiply(result.Placement)
    return result


def purchased(a,pn,name,shape,code,notes=None,group='Fixed'):
    return add(pn,name,world_shape(a,shape),notes=notes,kind='COTS-reference',
               material='Supplier component',purchase=code,group=group)


def annulus(od,id,length,s):
    return cylinder(od,length,(s,0,30)).cut(cylinder(id,length+.2,(s-.1,0,30)))


def hex_prism(af,length,s,bore_d):
    r=af/math.sqrt(3)
    pts=[V(s,r*math.cos(math.pi/6+i*math.pi/3),30+r*math.sin(math.pi/6+i*math.pi/3)) for i in range(6)]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(V(length,0,0)).cut(cylinder(bore_d,length+.2,(s-.1,0,30)))


def build_cots(axis,a):
    prefix='C220'+axis
    L=a['L']; shoulder=L-61
    screw=cylinder(8,10,(0,0,30)).fuse(cylinder(12,L-71,(10,0,30)))
    screw=screw.fuse(cylinder(8,26,(shoulder,0,30)))
    screw=screw.fuse(cylinder(6,35,(L-35,0,30)))
    # Supplied NETW5 E-ring groove: B7 to shoulder, m0.7, e5.
    groove=cylinder(8.2,.7,(2.3,0,30)).cut(cylinder(5,.9,(2.2,0,30)))
    screw=screw.cut(groove)
    purchased(a,prefix+'-S',axis+' factory end-machined screw',screw,
              'MISUMI MTWK12-%d-S35'%L,
              ['Tr12x2 main thread and M8x1 lock thread shown as nominal cylinders; buy factory-finished part.',
               'Q8 bearing seat; E6 drive stub. No bearings are fitted to raw threads.'],group=axis+'Drive')

    for side,sc,length in [('F',a['fixed_s'],22),('U',a['floating_s'],20)]:
        h=box((length,52,35),(sc-length/2,-26,0))
        h=h.fuse(box((length,25,48),(sc-length/2,-12.5,0)))
        h=h.cut(cylinder(22.02,length+.2,(sc-length/2-.1,0,30)))
        holes=[]
        for u in (-19,19):
            h=cut_hole(h,holes,(sc,u,-.1),(0,0,1),6.6,35.2,'Supplier foot Ø6.6 THRU')
        if side=='F':
            for u in (-10,10):
                h=cut_hole(h,holes,(sc-11-.1,u,10),(1,0,0),5,12.1,'Supplier M6 depth12; simplified tap drill')
        part=purchased(a,prefix+'-'+side+'H',axis+(' fixed' if side=='F' else ' floating')+' support housing',h,
                       'MISUMI '+('MTWZ8-SET' if side=='F' else 'MTUZ8 included in MTWZ8-SET'),
                       ['Catalog A52 B48 C25 J35 h30. Axial housing registration is adjustable ±5mm via custom pad slots.',
                        'Bearing pocket22H7 represented by22.02mm reference clearance; do not manufacture this purchased housing.'])
        part['holes_local']=holes
        if side=='F':
            for i,bs in enumerate((shoulder+.5,shoulder+7.5),1):
                purchased(a,prefix+'-FB'+str(i),axis+' fixed608 bearing'+str(i),annulus(22,8.02,7,bs),
                           'Included in MTWZ8 fixed support',
                           ['Rolling internals omitted; bearing assembly8x22x7 nominal. Factory preload is retained.'])
            purchased(a,prefix+'-COL',axis+' supplied collar',annulus(11.5,8.05,3,shoulder+15),
                      'Included MTWZ8 collar ID8 OD11.5 t3')
            purchased(a,prefix+'-LOCK',axis+' fixed bearing locknut',hex_prism(14,8,shoulder+18,8.1),
                      'Included MISUMI BNR8 M8x1',
                      ['M8x1 bore shown by clearance cylinder. Internal thread protector/set screw omitted.'])
        else:
            purchased(a,prefix+'-UB',axis+' floating608 bearing',annulus(22,8.02,7,3),
                      'Included B608ZZ8x22x7')
            clip=annulus(9.3,5.03,.65,2.325)
            clip=clip.cut(box((1,10,8),(2.2,0,26)))
            purchased(a,prefix+'-RING',axis+' supplied NETW5 E-ring reference',clip,
                      'Included NETW5 E-ring',
                      ['Clip outside profile is a reference installation envelope; supplied NETW5 is mandatory.'])

    a0=a['nut_s']
    main=cylinder(44,5,(a0,0,30)).fuse(cylinder(22,16.5,(a0,0,30)))
    main=main.cut(cylinder(12.08,16.7,(a0-.1,0,30)))
    for u,v in ((15.5,0),(0,15.5),(-15.5,0),(0,-15.5)):
        main=main.cut(cylinder(5.4,5.2,(a0-.1,u,30+v)))
    purchased(a,prefix+'-NM',axis+' MTBLR12 main flanged nut',main,'MISUMI MTBLR12 assembly',
              ['FlangeØ44x5, fourØ5.4 onPCD31; Tr12x2 internal thread simplified.',
               'Do not fit OD10 washers under M5 heads: only0.25mm radial clearance remains toØ22 body.'],group=axis)
    purchased(a,prefix+'-NS',axis+' MTBLR12 secondary nut',annulus(22,12.08,16,a0+20.5),
              'Included MTBLR12 secondary nut',
              ['Keep free to float against wave spring. M3 handling screws accessed on receipt.'],group=axis)
    purchased(a,prefix+'-NW',axis+' MTBLR12 wave spring envelope',annulus(17,12.2,4,a0+16.5),
              'Included MTBLR12 wave spring',
              ['Installed spring space4mm is inferred from total36.5-J16.5-B16. Wave form is not a manufacturing model.'],group=axis)

    cs=L-7
    coupling=cylinder(20,25,(cs,0,30))
    coupling=coupling.cut(cylinder(6.04,7.5,(cs-.01,0,30)))
    coupling=coupling.cut(cylinder(5.04,7.5,(cs+25.01,0,30),(-1,0,0)))
    for start in (cs,cs+17.5):
        coupling=coupling.cut(box((7.5,1,11),(start,-.5,30)))
    purchased(a,prefix+'-COUP',axis+' 5-to-6 clamp jaw coupling',coupling,'STEPPERONLINE MH2025-5-6',
              ['OD20 L25, hubL1=7.5, middleL2=10; each shaft engagement7mm leaves0.5mm at blind hub end.',
               'Jaw tooth and spider details are reference envelopes; buy the complete specified coupling.'],group=axis+'Drive')

    face=a['motor_s']
    motor=box((39,42.3,42.3),(face,-21.15,8.85))
    motor=motor.fuse(cylinder(22,2,(face,0,30),(-1,0,0)))
    motor=motor.fuse(cylinder(5,24,(face,0,30),(-1,0,0)))
    motor=motor.cut(box((15,8,4),(face-24,-4,32)))
    for u in (-15.5,15.5):
        for dz in (-15.5,15.5):
            motor=motor.cut(cylinder(2.5,4.5,(face-.01,u,30+dz)))
    purchased(a,prefix+'-MOTOR',axis+' NEMA17 motor',motor,'STEPPERONLINE17HS15-1504S1',
              ['42.3MAX body;39±1 length; pilotØ22x2; shaftØ5x24±1 with15mm D-flat.',
               'FourM3 depth4.5MIN on31±0.2 square. Motor coils/cable internals omitted.'])


def mutate_slot(frame_parts,pn,cx,cy,z,depth,width,travel,along,note):
    p=frame_parts[pn]
    before=p['shape'].Volume
    p['shape']=add_slot(p['shape'],p['holes'],cx,cy,z,depth,width,travel,along,note).removeSplitter()
    if abs(p['shape'].Volume-before)<1e-6:
        WARNINGS.append(pn+' requested slot misses current material at '+str((cx,cy,z)))


def mutate_tap(frame_parts,pn,center,axis,d,depth,note):
    p=frame_parts[pn]
    before=p['shape'].Volume
    p['shape']=cut_hole(p['shape'],p['holes'],center,axis,d,depth,note).removeSplitter()
    if abs(p['shape'].Volume-before)<1e-6:
        WARNINGS.append(pn+' requested tap already present or misses material at '+str(center))


def build_support_mounts(frame_parts):
    for label,x in [('Float',-79.75),('Fixed',119.75)]:
        h=box((44,58,20.5),(x-22,125,71))
        h=h.fuse(box((22,58,3.5),(x-11,125,91.5))).removeSplitter()
        holes=[]
        for y in (135,173):
            h=add_slot(h,holes,x,y,70.9,24.2,6.6,10,'X','M6 support axial adjustment slot6.6x16.6 THRU')
            mutate_slot(frame_parts,'M205',x,y,62.9,8.2,6.6,10,'X','M6 support/pedestal slot6.6x16.6 THRU')
            JOINTS.append(dict(bolt='ISO7380-M6x80',seat=(x,y,131.6),axis=(0,0,-1),
                               source='C220X-'+('UH' if label=='Float' else 'FH'),
                               target='M205',via='M220X'+label,engagement_mm=5,
                               washer_top_mm=1.6,washer_bottom_mm=1.6,nut='M6',nut_top_z=61.4,
                               note='Through-clamp35support+24pad+8frame; tipZ51.6. Assemble actual housing within±5mm slots.'))
        add('M220X'+label,'X '+label.lower()+' support pedestal',h,holes,
            ['Stepped one-piece pad:44x58x20.5 lower section and22x58x3.5 neck; top95 establishes Xshaft125.',
             'Use matching6.6x16.6 axial slots through Ycarriage ear; no guessed fixed housing registration.'],group='Y')
    for sy in (-69.75,109.75):
        for x in (164,202):
            mutate_slot(frame_parts,'M201',x,sy,-.1,10.2,6.6,10,'Y','Ysupport M6 axial slot6.6x16.6 THRU')
            JOINTS.append(dict(bolt='ISO7380-M6x55',seat=(x,sy,46.6),axis=(0,0,-1),
                               source='C220Y-'+('UH' if sy<0 else 'FH'),target='M201',
                               engagement_mm=5,washer_top_mm=1.6,washer_bottom_mm=1.6,
                               nut='M6',nut_top_z=-1.6,note='Bottom nut projects below base; use stand feet>=12mm. Screw tipZ-8.4.'))


def motor_bracket(axis,frame_parts):
    a=AXES[axis]; face=a['motor_s']; holes=[]
    # Local coordinates put mounting padv0 and motor shaftv30.
    foot_t=8 if axis=='X' else 6
    base_v=-24 if axis=='X' else 0
    h=box((45,58,foot_t),(face-45,-29,base_v))
    wall_top=60 if axis=='X' else 52
    h=h.fuse(box((8,58,wall_top-base_v),(face-8,-29,base_v))).removeSplitter()
    from head import fillet_parallel_edges
    h=fillet_parallel_edges(h,[(face-8,0,base_v+foot_t)],1,3)
    h=cut_hole(h,holes,(face-8-.1,0,30),(1,0,0),22.2,8.2,'Ø22.2 pilot clearance THRU')
    for u in (-15.5,15.5):
        for dz in (-15.5,15.5):
            h=cut_hole(h,holes,(face-8-.1,u,30+dz),(1,0,0),3.4,8.2,'MotorM3 clearance THRU')
            JOINTS.append(dict(bolt='ISO4762-M3x12',seat=local_point(a,(face-8.5,u,30+dz)),
                               axis=local_vector(a,(1,0,0)),source='M221'+axis,target='C220'+axis+'-MOTOR',
                               engagement_mm=3.5,washer_top_mm=.5))
    # Frame mounting foot lies atbaseZ10 forY, or YplateZ71 forX.
    # Main reference notes describe world dimensions; COTS geometry remains onaxis.
    wh=world_shape(a,h)
    world_holes=[]
    for u in (-15.5,15.5):
        for dz in (-15.5,15.5):
            c=local_point(a,(face-8-.1,u,30+dz))
            world_holes.append(dict(center=list(c),axis=list(local_vector(a,(1,0,0))),diameter=3.4,depth=8.2,callout='MotorM3 clearance THRU'))
    world_holes.append(dict(center=list(local_point(a,(face-8-.1,0,30))),axis=list(local_vector(a,(1,0,0))),diameter=22.2,depth=8.2,callout='Ø22.2 pilot THRU'))
    if axis=='X':
        for x in (175,190):
            for y in (134,174):
                wh=add_slot(wh,world_holes,x,y,70.9,8.2,5.5,4,'X','M5 motor foot axial adjustment slot5.5x9.5 THRU')
                mutate_tap(frame_parts,'M205',(x,y,71.1),(0,0,-1),4.2,8.2,'M5x0.8 THRU motor platform')
                JOINTS.append(dict(bolt='ISO4762-M5x16',seat=(x,y,79),axis=(0,0,-1),source='M221X',target='M205',engagement_mm=8))
    else:
        for x in (163,203):
            for y in (166.75,181.75):
                wh=add_slot(wh,world_holes,x,y,9.9,6.2,5.5,4,'Y','M5 motor foot axial adjustment slot5.5x9.5 THRU')
                mutate_tap(frame_parts,'M201',(x,y,10.1),(0,0,-1),4.2,10.2,'M5x0.8 THRU motor mount')
                JOINTS.append(dict(bolt='ISO4762-M5x16',seat=(x,y,16),axis=(0,0,-1),source='M221Y',target='M201',engagement_mm=10))
    add('M221'+axis,axis+' motor L-bracket',wh,world_holes,
        ['CNC one-piece L bracket,8mm motor wall; clear shaft/pilot and all four M3 fasteners.',
         'Motor foot slots permit±2mm axial adjustment; set7mm engagement into each coupling hub.',
         'Internal L corner has actualR3 tool fillet.'],group=('Y' if axis=='X' else 'Fixed'))


def nut_brackets(frame_parts):
    h=box((52.5,8,59),(156.5,-8,12))
    h=h.cut(box((9.5,8.2,22),(156.5,-8.1,50)))
    h=h.fuse(box((59,80,8),(150,-40,71))).removeSplitter()
    holes=[]
    h=cut_hole(h,holes,(183,-8.1,40),(0,1,0),22.5,8.2,'Ø22.5 body clearance THRU')
    for dx,dz in ((15.5,0),(0,15.5),(-15.5,0),(0,-15.5)):
        h=cut_hole(h,holes,(183+dx,-8.1,40+dz),(0,1,0),4.2,8.2,'M5x0.8 THRU, PCD31')
        JOINTS.append(dict(bolt='ISO4762-M5x12',seat=(183+dx,5,40+dz),axis=(0,-1,0),source='C220Y-NM',target='M223',engagement_mm=7,note='No washers; recessed tip clears supported housing at Y=-50. HeadOD8.5 leaves0.25mm radial clearance toØ22 nut body.'))
    for y in (-30,30):
        h=cut_hole(h,holes,(158,y,79.1),(0,0,-1),5.5,8.2,'M5 clearance THRU; CBØ9x5',9,5.1)
        JOINTS.append(dict(bolt='ISO4762-M5x12',seat=(158,y,74),axis=(0,0,-1),source='M223',target='M205',engagement_mm=8))
    add('M223','Y nut T-bracket and bridge',h,holes,
        ['One-piece CNC bracket. Left notchX<166 startsZ50 toclear rightMGN12H block and Yframe.',
         'FourPCD31 holes tappedM5; spring/secondarynut remain free. Motor-side M5 heads use no washers.',
         'Install Yguide block fasteners before bolting on this removable nut bridge.'],group='Y')

    h=box((8,56,56),(-8,126,97))
    h=h.fuse(box((8,16,8),(-8,110,92)))
    h=h.fuse(box((75,22,8),(-75,88,92))).removeSplitter()
    from head import fillet_parallel_edges
    h=fillet_parallel_edges(h,[(0,126,100)],0,3)
    h=fillet_parallel_edges(h,[(-8,110,0)],2,3)
    holes=[]
    h=cut_hole(h,holes,(-8.1,154,125),(1,0,0),22.5,8.2,'Ø22.5 body clearance THRU')
    for dy,dz in ((15.5,0),(0,15.5),(-15.5,0),(0,-15.5)):
        h=cut_hole(h,holes,(-8.1,154+dy,125+dz),(1,0,0),4.2,8.2,'M5x0.8 THRU, PCD31')
        JOINTS.append(dict(bolt='ISO4762-M5x12',seat=(5,154+dy,125+dz),axis=(-1,0,0),source='C220X-NM',target='M224',engagement_mm=7,note='No washers; recessed tip clears supported housing at X=-60. 0.25mm head-to-body radial clearance.'))
    for x in (-60,-35):
        h=cut_hole(h,holes,(x,100,100.1),(0,0,-1),5.5,8.2,'M5 clearance THRU; CBØ9x1.5',9,1.6)
        mutate_tap(frame_parts,'M206',(x,100,92.1),(0,0,-1),4.2,8.2,'M5x0.8 THRU Xnut bracket')
        JOINTS.append(dict(bolt='ISO4762-M5x16',seat=(x,100,98.5),axis=(0,0,-1),source='M224',target='M206',engagement_mm=8))
    add('M224','X nut L-bracket',h,holes,
        ['One-piece CNC bracket, foot75x22x8 with twoM5counterbores.',
         'Foot is removable for guide-screw access. Keep the rear flange mainnut rigid and secondarynut free.',
         'Inside L corners have actualR3 fillets; mating faces stay on the defined datums.'],group='X')


def build_parts(frame_parts):
    PARTS.clear(); JOINTS.clear(); WARNINGS.clear()
    for axis,a in AXES.items():
        build_cots(axis,a)
    build_support_mounts(frame_parts)
    motor_bracket('X',frame_parts)
    motor_bracket('Y',frame_parts)
    nut_brackets(frame_parts)
    for pn,p in frame_parts.items():
        if not p['shape'].isValid() or len(p['shape'].Solids)!=1:
            raise ValueError('Drive interface mutation invalidated '+pn)
    return PARTS


if __name__=='__main__':
    import frame
    f=frame.build_parts()
    p=build_parts(f)
    print('Drive parts:',len(p),'joints:',len(JOINTS),'warnings:',WARNINGS)
    print({pn:round(v['shape'].Volume,3) for pn,v in p.items() if v['kind']=='CUSTOM'})
