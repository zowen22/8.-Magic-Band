import sys,pickle;sys.path.append(sys.argv[1]+"/lib")
import numpy as np,trimesh,shapely,matplotlib;matplotlib.use("Agg");import matplotlib.pyplot as plt
from shapely.geometry import Polygon,Point,MultiPoint
S,OUT=sys.argv[1],sys.argv[2]
P=pickle.load(open(S+"/data/shell.pkl","rb"));C=np.array([128.,128.])
def loops(name,z):
    n,g,v,f=[p for p in P if p[1]==name][0]
    s=trimesh.Trimesh(v,f,process=False).section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    return [Polygon(l[:,:2]) for l in s.discrete]
wall=max(loops("2",1.0),key=lambda p:p.area)          # outer edge of clear mouse wall
ringin=min(loops("6",1.0),key=lambda p:p.area)         # inner edge of clear outer ring
Ri=np.linalg.norm(np.array(ringin.exterior.coords)-C,axis=1).min()
GAP=0.3; R=Ri-GAP
disc=Point(C).buffer(R,quad_segs=64); cut=wall.buffer(GAP,join_style="mitre")
board=disc.difference(cut)
def rect(c,t):  # 4 long along t, 2 deep
    t=t/np.linalg.norm(t);n=np.array([-t[1],t[0]])
    return Polygon([c+2*t+n,c-2*t+n,c-2*t-n,c+2*t-n])
outer=[]
rc=np.sqrt(R**2-4)-1
for i in range(38):
    a=2*np.pi*i/38;u=np.array([np.cos(a),np.sin(a)]);outer.append(rect(C+rc*u,np.array([-u[1],u[0]])))
path=cut.buffer(1.0).exterior;L=path.length;inner=[];moved=0
for i in range(34):
    best=None
    for ds in sorted(np.arange(-1.5,1.51,0.1),key=abs):
        s=(i+0.5)*L/34+ds
        p=np.array(path.interpolate(s).coords[0]);tg=np.array(path.interpolate(s+1.5).coords[0])-np.array(path.interpolate(s-1.5).coords[0])
        n=np.array([-tg[1],tg[0]])/np.linalg.norm(tg)
        q=np.array(cut.exterior.interpolate(cut.exterior.project(Point(p))).coords[0]);away=(p-q)/np.linalg.norm(p-q)
        for k in np.arange(0,1.51,0.05):
            r=rect(p+k*away,tg)
            if r.difference(board).area<0.01 and all(r.intersection(o).area<0.01 for o in inner+outer):
                cost=abs(ds)+k
                if best is None or cost<best[0]: best=(cost,r)
                break
    moved+=best[0]>0.05;inner.append(best[1])
leds=outer+inner
ov=[(i,j) for i in range(len(leds)) for j in range(i) if leds[i].intersection(leds[j]).area>0.01]
pinA=np.array([153.51,121.84]);pins=[pinA]
allled=shapely.union_all(leds)
def clear(c):  # worst gap from a stake head (4.6 dia) to LEDs, board edge, existing pin
    pt=Point(c)
    return min(pt.distance(allled)-2.3, pt.distance(board.exterior)-2.3, min(pt.distance(Point(q)) for q in [pinA])-4.6,
               *[pt.distance(h) for h in board.interiors]) if board.contains(pt) else -9
def best_on(cands,key):
    ok=[c for c in cands if key(c)[0]>=0.3]
    return max(ok,key=lambda c:key(c)[1]) if ok else None
top=best_on([C+[0,y] for y in np.arange(30,39,0.05)],lambda c:(clear(c),np.linalg.norm(c-C)))
bot=best_on([C-[0,y] for y in np.arange(26,39,0.05)],lambda c:(clear(c),clear(c)))
pairs=[(x,y) for x in np.arange(20,39,0.1) for y in np.arange(-12,12.01,0.25)]
m=lambda q:min(clear(C+[q[0],q[1]]),clear(C+[-q[0],q[1]]))
good=[q for q in pairs if m(q)>=0.5]
print("pair options",len(good),"best gap",round(max(map(m,pairs)),2))
lvl=min(good,key=lambda q:(abs(q[1]),-m(q))) if good else max(pairs,key=m)
left,right=C+[-lvl[0],lvl[1]],C+[lvl[0],lvl[1]]
for n,q in (("top",top),("bottom",bot),("left",left),("right",right)):
    print(n,None if q is None else np.round(q-C,2).tolist(),None if q is None else "gap %.2f"%clear(q))
pins=[pinA]+[q for q in (top,bot,left,right) if q is not None]
holes=shapely.union_all([Point(p).buffer(1.55,quad_segs=24) for p in pins])
b=board.difference(holes)
def extr(poly,z,h):
    polys=list(poly.geoms) if poly.geom_type=="MultiPolygon" else [poly]
    out=[]
    for pl in polys:
        tris=shapely.constrained_delaunay_triangles(pl)
        V=np.vstack([np.array(t.exterior.coords)[:3] for t in tris.geoms])
        for i in range(0,len(V),3):
            a,c,d=V[i:i+3]
            if (c-a)[0]*(d-a)[1]-(c-a)[1]*(d-a)[0]<0: V[i+1],V[i+2]=d.copy(),c.copy()
        V,inv=np.unique(np.round(V,5),axis=0,return_inverse=True)
        m=trimesh.creation.extrude_triangulation(V,inv.reshape(-1,3),h);m.apply_translation([0,0,z]);out.append(m)
    return out
# CONNECTOR: XH 4-pin SMD (about 12.5 x 8 x 7 mm with pads) clear of reader, LEDs and holes
ang=np.radians(-75);M=np.array([[np.cos(ang),-np.sin(ang)],[np.sin(ang),np.cos(ang)]])
reader=Polygon([C+M@np.array(q) for q in [(-19.56,-30),(19.56,-30),(19.56,30),(-19.56,30)]])
def box(c,a,l,w):
    u=np.array([np.cos(a),np.sin(a)]);n=np.array([-u[1],u[0]])
    return Polygon([c+u*l/2+n*w/2,c-u*l/2+n*w/2,c-u*l/2-n*w/2,c+u*l/2-n*w/2])
keep=shapely.union_all([allled.buffer(0.8),holes.buffer(1.5)])
area=board.difference(keep).difference(reader.buffer(1.0))
ys=[y for y in np.arange(10,36,0.25) if area.contains(box(C+[0,y],0,12.5,8))]
y=(min(ys)+max(ys))/2;con=box(C+[0,y],0,12.5,8);assert area.contains(con)
print("connector at 12 oclock, rel axis",[0,round(float(y),2)],"range",min(ys),max(ys),"gap to reader",round(con.distance(reader),1))
# BACKUP HOLES: 4 plated holes, 2.54 pitch, to solder wires if a cable is wired wrong
room=board.difference(shapely.union_all([allled.buffer(0.6),holes.buffer(1.0),con.buffer(0.8),reader.buffer(0.5)])).buffer(-0.3)
best=None
for x in np.arange(92,164,0.5):
    for y in np.arange(92,164,0.5):
        c=np.array([x,y])
        for a in np.radians(np.arange(0,180,15)):
            d=np.linalg.norm(c-np.array(con.centroid.coords[0]))
            if best and d>=best[0]: continue
            if room.contains(box(c,a,9.8,2.2)): best=(d,c,a)
u=np.array([np.cos(best[2]),np.sin(best[2])])
jp=[best[1]+u*2.54*k for k in (-1.5,-0.5,0.5,1.5)]
b=b.difference(shapely.union_all([Point(p).buffer(0.5,quad_segs=12) for p in jp]))
print("backup holes rel axis",[np.round(p-C,2).tolist() for p in jp])
parts=extr(b,2.0,0.8)+[m for r in leds for m in extr(r,2.75,2.05)]
if con is not None: parts+=extr(con,2.75,7.05)
print("open parts",[i for i,m in enumerate(parts) if not m.is_watertight])
mesh=trimesh.util.concatenate(parts)
try:
    u=trimesh.boolean.union(parts);mesh=u
except Exception as e: print("no union:",type(e).__name__)
mesh.export(OUT+"/LED_board_dummy.stl")
print("R",round(R,2),"wall ring inner",round(float(Ri),2),"parts",b.geom_type,"inner path",round(L,1),"pitch",round(L/34,2),"outer pitch",round(2*np.pi*rc/38,2))
print("moved",moved,"led overlaps",ov,"led area off board",[i for i,r in enumerate(leds) if r.difference(board).area>0.05])
print("min web width",round(float(Point(C).distance(Point(C))+min(R-np.linalg.norm(np.array(c)-C) for c in cut.exterior.coords)),2))
print("pins rel axis",[np.round(p-C,2).tolist() for p in pins])
fig,ax=plt.subplots(figsize=(9,9))
for g in ([b] if b.geom_type=="Polygon" else b.geoms):
    ax.fill(*g.exterior.xy,color="#2e7d32")
    for h in g.interiors: ax.fill(*h.xy,color="white")
for i,r in enumerate(leds): ax.fill(*r.exterior.xy,color="#ffb300" if i<38 else "#29b6f6")
if con is not None: ax.fill(*con.exterior.xy,color="#e53935")
for q in jp: ax.add_patch(plt.Circle(q,0.8,color="white",zorder=5))
ax.plot(*reader.exterior.xy,color="k",lw=1)
ax.plot(*wall.exterior.xy,"k--",lw=.8);ax.add_patch(plt.Circle(C,Ri,fill=False,ls="--"))
ax.set_aspect("equal");ax.axis("off");ax.set_title("LED board dummy, seen from inside the ornament\nyellow: 38 outer, blue: 34 mouse, red: XH plug, small dots: backup holes, black box: reader, dashed: clear walls")
plt.tight_layout();plt.savefig(OUT+"/LED_board_dummy.png",dpi=110)
