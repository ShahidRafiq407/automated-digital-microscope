"""Build the physical R2 microscope. No animation or digital-twin claims.

Run with FreeCAD's Python. Source dimensions are mm. Catalogue geometry is
identified as purchased reference geometry, never fabrication authority.
"""
from pathlib import Path
import sys, json, csv, math, re
import FreeCAD as App
import Part

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
sys.path.insert(0,str(HERE))
import frame, drives, head, tray, illumination, feet, xy_guides, limits
V=App.Vector
OUT=ROOT/'output'/'manufacturing-r2'
PARTS={}
JOINTS=[]


def add(pn,name,shape,material,process,**kw):
    if pn in PARTS: raise ValueError('Duplicate part '+pn)
    PARTS[pn]=dict(name=name,shape=shape,material=material,process=process,
                   qty=1,holes=[],notes=[])
    PARTS[pn].update(kw)
    return PARTS[pn]


def z_components(hparts):
    rot=App.Rotation(V(0,0,1),V(-1,0,0),V(0,-1,0),'XYZ')
    a=dict(L=150,origin=(90,58,238.75),rotation=rot,nut_s=31.25,
           floating_s=6.5,fixed_s=96,motor_s=185)
    drives.build_cots('Z',a)
    face=a['motor_s']; holes=[]
    h=drives.box((45,58,8),(face-45,-29,0))
    h=h.fuse(drives.box((8,58,60),(face-8,-29,0))).removeSplitter()
    h=head.fillet_parallel_edges(h,[(face-8,0,8)],1,3)
    h=drives.cut_hole(h,holes,(face-8-.1,0,30),(1,0,0),22.2,8.2,'Ø22.2 pilot THRU')
    for u in (-15.5,15.5):
        for dz in (-15.5,15.5):
            h=drives.cut_hole(h,holes,(face-8-.1,u,30+dz),(1,0,0),3.4,8.2,'Motor M3 clearance THRU')
            JOINTS.append(dict(bolt='ISO4762-M3x12',seat=drives.local_point(a,(face-8.5,u,30+dz)),
                axis=(0,0,1),source='M221Z',target='C220Z-MOTOR',engagement_mm=3.5,washer_top_mm=.5))
    h=drives.world_shape(a,h)
    wh=[]
    for item in holes:
        item=dict(item);item['center']=list(drives.local_point(a,item['center']))
        item['axis']=list(drives.local_vector(a,item['axis']));wh.append(item)
    for x in (70,110):
        for z in (392.75,407.75):
            tool=drives.slot_z(0,0,0,8.2,5.5,4,'X')
            # Direct stadium in the backplate's XZ plane, adjusting axial Z.
            tool=head.fuse([head.box((5.5,8.2,4),(x-2.75,49.9,z-2)),
                head.cyl(5.5,8.2,(x,49.9,z-2),(0,1,0)),head.cyl(5.5,8.2,(x,49.9,z+2),(0,1,0))])
            h=h.cut(tool)
            wh.append(dict(center=[x,50,z],axis=[0,1,0],diameter=5.5,depth=8,
                slot_length=9.5,slot_direction=[0,0,1],callout='5.5W x9.5 total slot THRU along Z'))
            hp=hparts['H204'];hp['shape']=head.hole(hp['shape'],hp['holes'],(x,57.9,z),(0,1,0),4.2,12.2,'M5x0.8 THRU; Z motor foot')
            JOINTS.append(dict(bolt='ISO4762-M5x16',seat=(x,50,z),axis=(0,1,0),
                source='M221Z',target='H204',engagement_mm=8))
    add('M221Z','Z motor L-bracket',h.removeSplitter(),'Aluminium 6061-T6','CNC mill / drill / tap',
        holes=wh,notes=['8mm foot and motor wall; actual R3 inside corner. Four axial slots provide +/-2mm coupling setup.'])
    grot=App.Rotation(V(1,0,0),V(0,0,1),V(0,-1,0),'XYZ')
    for i,x in enumerate((-25,25)):
        for pn,sh,origin,pncode in (
            ('MGN12R145-Z%d'%i,xy_guides.rail(145),(x,58,272.5),'HIWIN MGNR12 length145 E10/E10'),
            ('MGN12H-Z%d'%i,xy_guides.block(),(x,58,265),'HIWIN MGN12H matched rail block')):
            sh.Placement=App.Placement(V(*origin),grot)
            add(pn,pncode,sh,'Supplier steel assembly','Purchased reference',kind='COTS-reference',purchase=pncode,
                notes=['Published mounting envelope; rolling internals omitted.'])


def optics():
    tube=Part.makeCylinder(15,132.5,V(0,0,143.3)).cut(Part.makeCylinder(10,132.7,V(0,0,143.2)))
    tube=tube.cut(Part.makeCylinder(10.26,6.1,V(0,0,143.2)))
    thread=Part.makeCylinder(12.7,4,V(0,0,275.8)).cut(Part.makeCylinder(10,4.2,V(0,0,275.7)))
    tube=tube.fuse(thread).removeSplitter()
    obj=Part.makeCylinder(12,44,V(0,0,99.3)).fuse(Part.makeCylinder(10.16,4,V(0,0,143.3)))
    camera=Part.makeBox(50.5,50.5,41.4,V(-25.25,-25.25,275.8))
    camera=camera.cut(Part.makeCylinder(12.8,5.1,V(0,0,275.7)))
    for pn,name,sh,code,notes in (
        ('OPT-TUBE','DIN objective to C-mount tube',tube,'Edmund Optics #54-868',
         ['Catalogue body diameter30; length132.5 excluding4mm C-thread. Interior/reference threads simplified.']),
        ('OPT-OBJ','10x DIN Plan objective NA0.25',obj,'Edmund Optics #43-907',
         ['WD1.5; parfocal45.5; bodyØ24x44. Nominal specimenZ97.8, RMSflange143.3.']),
        ('OPT-CAM','5MP C-mount camera',camera,'HAYEAR HY500B',
         ['Published body50.5x50.5x41.4. Orient USBtowardfront(-Y); provide50mm bending envelope.',
          'Camera internal sensor location and external port details are nominal reference only.'])):
        add(pn,name,sh,'Supplier optical assembly','Purchased reference',kind='COTS-reference',purchase=code,notes=notes)


def orient(sh,seat,axis):
    sh=sh.copy();sh.Placement=App.Placement(V(*seat),App.Rotation(V(0,0,1),V(*axis))).multiply(sh.Placement)
    return sh


def fasteners(joints):
    socket={3:(5.5,3,2.5),4:(7,4,3),5:(8.5,5,4),6:(10,6,5)}
    button={3:(5.7,1.65,2),4:(7.6,2.2,2.5),5:(9.5,2.75,3),6:(10.5,3.3,4)}
    wd={3:(7,3.2,.5),4:(9,4.3,.8),5:(10,5.3,1),6:(12,6.4,1.6)}
    nd={3:(5.5,2.4),4:(7,3.2),5:(8,4),6:(10,5)}
    for i,j in enumerate(joints):
        j['id']='F-%03d'%i
        m=re.fullmatch(r'(ISO4762|ISO7380)-M(\d+)x(\d+)',j['bolt'])
        if not m: raise ValueError('Unknown fastener '+str(j))
        kind,d,L=m.group(1),int(m.group(2)),int(m.group(3))
        dk,k,key=(socket if kind=='ISO4762' else button)[d]
        hh=Part.makeCylinder(dk/2,k,V(0,0,-k))
        hx=head._hex(key,k/2+.1);hx.translate(V(0,0,-k-.05));hh=hh.cut(hx)
        shp=hh.fuse(Part.makeCylinder(d/2,L)).removeSplitter()
        add(j['id'],j['bolt'],orient(shp,j['seat'],j['axis']),'Steel fastener','Purchased reference',
            purchase=j['bolt'],kind='COTS-reference',notes=[j.get('note',''),'Nominal thread major envelope; thread helix omitted.'])
        PARTS[j['id']]['motion_group']=motion(j['source'])
        if j.get('washer_top_mm'):
            od,idd,t=wd[d];ax=V(*j['axis']);seat=V(*j['seat'])
            washer=Part.makeCylinder(od/2,t).cut(Part.makeCylinder(idd/2,t+.2,V(0,0,-.1)))
            add(j['id']+'-W','DIN125A-M%d'%d,orient(washer,tuple(seat),tuple(ax)),'Steel','Purchased reference',
                kind='COTS-reference',purchase='DIN125A-M%d'%d)
            PARTS[j['id']+'-W']['motion_group']=motion(j['source'])
        if j.get('nut'):
            # X/Y support through-clamps, second washer and nut below receiving plate.
            od,idd,t=wd[d];af,nh=nd[d];z=j['nut_top_z']
            n=head._hex(af,nh).cut(Part.makeCylinder((d+.1)/2,nh+.2,V(0,0,-.1)))
            add(j['id']+'-N','DIN934-M%d'%d,orient(n,(j['seat'][0],j['seat'][1],z),(0,0,-1)),
                'Steel','Purchased reference',kind='COTS-reference',purchase='DIN934-M%d'%d)
            PARTS[j['id']+'-N']['motion_group']=motion(j['source'])
            w=Part.makeCylinder(od/2,t).cut(Part.makeCylinder(idd/2,t+.2,V(0,0,-.1)))
            add(j['id']+'-WB','DIN125A-M%d'%d,orient(w,(j['seat'][0],j['seat'][1],z+t),(0,0,-1)),
                'Steel','Purchased reference',kind='COTS-reference',purchase='DIN125A-M%d'%d)
            PARTS[j['id']+'-WB']['motion_group']=motion(j['source'])
            j['threaded_parts']=[j['id']+'-N']
        else:j['threaded_parts']=[j['target']]


def foot_hardware():
    for i,(x,y) in enumerate(feet.CENTERS):
        JOINTS.append(dict(bolt='ISO4762-M4x30',seat=(x,y,10.8),axis=(0,0,-1),
            source='M201',target='FOOT-NUT-%d'%i,engagement_mm=3.2,washer_top_mm=.8))
        n=head._hex(7,3.2).cut(Part.makeCylinder(2.05,3.4,V(0,0,-.1)))
        add('FOOT-NUT-%d'%i,'DIN934-M4',orient(n,(x,y,-17.4),(0,0,1)),'Steel','Purchased reference',
            purchase='DIN934-M4',kind='COTS-reference')


def build_parts():
    PARTS.clear();JOINTS.clear()
    f=frame.build_parts();d=drives.build_parts(f);h=head.build_parts();g=xy_guides.build_parts()
    z_components(h)
    l=limits.build_parts(f,h)
    for p in l.values():
        if p.get('motion_group')=='X':p['motion_group']='XY'
    for module in (f,d,h,g,l,feet.build_parts(f),illumination.build_parts()):
        for pn,p in module.items():
            if pn in PARTS:raise ValueError('Duplicate '+pn)
            PARTS[pn]=p
    common=App.Placement(V(-89,-55.5,92),App.Rotation())
    for pn,p in tray.build_parts().items():
        p=dict(p)
        if p.get('include_in_assembly',True):
            p['assembly_placements']=[common.multiply(q) for q in p['assembly_placements']]
        else:p['coupon']=True
        PARTS[pn]=p
    for i,(x,y) in enumerate(tray.SEATS,1):
        x-=89;y-=55.5
        add('SLIDE-%d'%i,'76x26x1 glass slide',Part.makeBox(76,26,1,V(x-38,y-13,96.8)),
            'Glass','Purchased reference',purchase='ISO8037-1 nominal76x26x1 microscope slide',kind='COTS-reference')
        add('COVER-%d'%i,'20x20x0.17 reference coverslip',Part.makeBox(20,20,.17,V(x-10,y-10,97.8)),
            'Glass','Purchased reference',purchase='20x20 nominal No1.5 coverslip; actual prepared-slide envelope to qualify',kind='COTS-reference')
    optics();foot_hardware()
    JOINTS.extend(frame.JOINTS);JOINTS.extend(drives.JOINTS);JOINTS.extend(xy_guides.JOINTS)
    fasteners(JOINTS)
    # The head module already includes hardware, with its explicit joint ledger.
    JOINTS.extend(head.JOINTS)
    JOINTS.extend(limits.JOINTS)
    for pn,p in PARTS.items():
        purchased=p.get('purchased',False) or p.get('kind','').startswith('COTS') or p['process'].lower().startswith('purchas')
        p['purchased']=purchased
        p['purchase']=p.get('purchase') or p.get('purchase_pn') or (p['name'] if purchased else None)
        p.setdefault('assembly_placements',[App.Placement()]);p.setdefault('holes',[]);p.setdefault('notes',[])
        sh=p['shape']
        if sh.isNull() or not sh.isValid() or len(sh.Solids)!=1:raise ValueError('Invalid '+pn)
    return PARTS


def instances(parts):
    result={}
    for pn,p in parts.items():
        if p.get('coupon'):continue
        for i,place in enumerate(p['assembly_placements']):
            sh=p.get('assembly_shape',p['shape']).copy()
            sh.Placement=place.multiply(sh.Placement)
            result[pn+('~%d'%(i+1) if len(p['assembly_placements'])>1 else '')]=dict(pn=pn,shape=sh,part=p)
    return result


def motion(pn):
    if pn.startswith(('T-R2','C-R2','H-M3','H-M4','SLIDE-','COVER-','OPT-')):return 'XY' if not pn.startswith('OPT-') else 'HeadZ'
    if pn=='M206' or pn=='M224':return 'XY'
    if pn=='M205' or pn.startswith(('M220X','M221X','M223')):return 'Y'
    if pn.startswith('C220X'):return 'XY' if pn.endswith(('-NM','-NS','-NW')) else 'Y'
    if pn.startswith('C220Y'):return 'Y' if pn.endswith(('-NM','-NS','-NW')) else 'Fixed'
    if pn.startswith('C210X'):return 'XY' if 'H' in pn else 'Y'
    if pn.startswith('C210Y'):return 'Y' if 'H' in pn else 'Fixed'
    if pn.startswith('C220Z'):return 'HeadZ' if pn.endswith(('-NM','-NS','-NW')) else 'Fixed'
    if pn.startswith('MGN12H-Z'):return 'HeadZ'
    return PARTS.get(pn,{}).get('motion_group','Fixed')


def build_document(parts):
    doc=App.newDocument('Microscope_Manufacturing_R2')
    groups={}
    for label in ('Fixed','Y','XY','HeadZ'):
        groups[label]=doc.addObject('App::DocumentObjectGroup','Group'+label);groups[label].Label=label+' physical parts'
    for iid,item in instances(parts).items():
        pn=item['pn'];p=item['part'];obj=doc.addObject('Part::Feature',re.sub('[^A-Za-z0-9_]','_',iid))
        obj.Label=pn+' | '+p['name'];obj.Shape=item['shape']
        for prop,value in dict(PartNumber=pn,Material=p['material'],ManufacturingProcess=p['process'],
            PurchasePart=p.get('purchase') or '',ManufacturingNotes='\n'.join(p['notes']),
            ReleaseStatus='Engineering first article; see validation report').items():
            obj.addProperty('App::PropertyString',prop,'Manufacturing');setattr(obj,prop,value)
        groups[motion(pn)].addObject(obj)
        if App.GuiUp:
            if p['purchased']:color=(.27,.3,.34)
            elif 'ABS' in p['material']:color=(.09,.43,.63)
            else:color=(.73,.76,.8)
            obj.ViewObject.ShapeColor=color
    doc.recompute()
    for obj in doc.Objects:
        if 'Invalid' in obj.State:raise ValueError(obj.Name+' invalid document state')
    path=ROOT/'cad'/'microscope-manufacturing-r2.FCStd';doc.saveAs(str(path))
    return doc


def serial(p):
    skip={'shape','assembly_shape','free_shape','assembly_placements','open_placements','print_transform'}
    return {k:v for k,v in p.items() if k not in skip}


def export(parts,doc):
    import MeshPart
    folders={name:OUT/name for name in ('parts-step','print-stl','coupons','drawings','reports')}
    for path in folders.values():path.mkdir(parents=True,exist_ok=True)
    report=dict(status='pass',scope='R2 manufacturing geometry and export roundtrip',parts={},
        not_tested=['Physical machining/printing and assembled fit','Optical performance','FDM creep and clamp force',
            'Positioning accuracy/repeatability','Clinical use','Structural strength and vibration'])
    for pn,p in parts.items():
        if p['purchased']:continue
        sh=p['shape'].copy();bb=sh.BoundBox
        shift=V(-bb.XMin,-bb.YMin,-bb.ZMin);sh.translate(shift)
        dest=folders['coupons'] if p.get('coupon') else folders['parts-step']
        path=dest/(pn+'.step');sh.exportStep(str(path));again=Part.read(str(path))
        volerr=abs(again.Volume-sh.Volume);bberr=max(abs(getattr(again.BoundBox,n)-getattr(sh.BoundBox,n)) for n in ('XLength','YLength','ZLength'))
        ok=again.isValid() and len(again.Solids)==1 and volerr<max(.02,sh.Volume*1e-4) and bberr<.02
        r=dict(valid=sh.isValid(),solids=len(sh.Solids),bounds_mm=[bb.XLength,bb.YLength,bb.ZLength],
            step_roundtrip='pass' if ok else 'fail',volume_error_mm3=volerr,bbox_error_mm=bberr,
            export_origin_machine_mm=[bb.XMin,bb.YMin,bb.ZMin])
        if p['process'].startswith('FDM'):
            pr=p['shape'].copy();trans=p.get('print_transform')
            if trans:pr.Placement=trans.multiply(pr.Placement)
            pb=pr.BoundBox;pr.translate(V(-pb.XMin,-pb.YMin,-pb.ZMin))
            mesh=MeshPart.meshFromShape(Shape=pr,LinearDeflection=.04,AngularDeflection=.12,Relative=False)
            mesh.write(str((folders['coupons'] if p.get('coupon') else folders['print-stl'])/(pn+'.stl')))
            r['closed_print_mesh']=bool(mesh.isSolid());ok=ok and bool(mesh.isSolid())
        r['status']='pass' if ok else 'fail';report['parts'][pn]=r
        if not ok:report['status']='fail'
    (folders['reports']/'export-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (folders['reports']/'part-metadata.json').write_text(json.dumps({pn:serial(p) for pn,p in parts.items()},indent=2),encoding='utf-8')
    (folders['reports']/'joint-ledger.json').write_text(json.dumps(JOINTS,indent=2),encoding='utf-8')
    with (OUT/'BOM.csv').open('w',newline='',encoding='utf-8-sig') as stream:
        writer=csv.writer(stream);writer.writerow(['PartNumber','Description','Qty','Material','Process','SupplierCode','Release'])
        for pn,p in parts.items():
            writer.writerow([pn,p['name'],p['qty'],p['material'],p['process'],p.get('purchase') or '',
                'Coupon only' if p.get('coupon') else ('Purchase reference' if p['purchased'] else 'First article inspection required')])
    return report


if __name__=='__main__':
    p=build_parts();print('BUILT records',len(p),'instances',len(instances(p)),'joints',len(JOINTS),flush=True)
    doc=build_document(p)
    if '--export' in sys.argv:
        r=export(p,doc);print('EXPORT',r['status'],len(r['parts']),flush=True)
    print('SAVED',doc.FileName,flush=True)
