# Grafo de carreteras (OSM) para el planificador: nodos en px del mosaico z11 y aristas con distancia y tiempo
import json,math,sys
from collections import defaultdict
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'
L=json.load(open(B+'app/layers.json'));Z,OX,OY=L['z'],L['ox'],L['oy']
def merc(lat,lon):
  n=256*2**Z;x=(lon+180)/360*n;s=math.sin(math.radians(lat));y=(.5-math.log((1+s)/(1-s))/(4*math.pi))*n;return x-OX,y-OY
SPD={'motorway':110,'trunk':95,'primary':80,'secondary':70,'tertiary':55,'motorway_link':60,'trunk_link':55,'primary_link':45,'secondary_link':40,'tertiary_link':35}
ways=[]
for f in ['roads.json','roads2.json']:
  for e in json.load(open(B+'gis/raw/'+f))['elements']:
    if e.get('type')=='way' and 'geometry' in e and e['tags'].get('highway') in SPD:ways.append(e)
seen=set();W=[]
for w in ways:
  if w['id'] in seen:continue
  seen.add(w['id']);W.append(w)
print('ways',len(W))
use=defaultdict(int);coord={}
for w in W:
  for i,(n,g) in enumerate(zip(w['nodes'],w['geometry'])):
    coord[n]=(g['lat'],g['lon']);use[n]+=1 if 0<i<len(w['nodes'])-1 else 2
def hav(a,b):
  la1,lo1=map(math.radians,a);la2,lo2=map(math.radians,b);d=math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2;return 12742000*math.asin(math.sqrt(d))
def rdp(pts,eps):
  if len(pts)<3:return pts
  (x1,y1),(x2,y2)=pts[0],pts[-1];dx,dy=x2-x1,y2-y1;L2=dx*dx+dy*dy or 1e-9;mi,md=0,0
  for i in range(1,len(pts)-1):
    px,py=pts[i];t=max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L2));d=math.hypot(px-x1-t*dx,py-y1-t*dy)
    if d>md:mi,md=i,d
  if md<eps:return [pts[0],pts[-1]]
  return rdp(pts[:mi+1],eps)[:-1]+rdp(pts[mi:],eps)
edges=[]
for w in W:
  t=w['tags'];hw=t['highway'];sp=SPD[hw]
  ms=t.get('maxspeed','')
  if ms.isdigit():sp=min(sp,int(ms)) if int(ms)>=20 else sp
  ow=1 if (t.get('oneway')=='yes' or hw=='motorway' or t.get('junction')=='roundabout') else -1 if t.get('oneway')=='-1' else 0
  ns=w['nodes'];seg=[ns[0]];dist=0
  for i in range(1,len(ns)):
    dist+=hav(coord[ns[i-1]],coord[ns[i]]);seg.append(ns[i])
    if use[ns[i]]>1 or i==len(ns)-1:
      if seg[0]!=seg[-1] or len(seg)>2:edges.append([seg[0],seg[-1],dist,dist/(sp/3.6*.92),ow,seg,hw,t.get('ref','') or t.get('name','')])
      seg=[ns[i]];dist=0
# componente conexa mayor (sin direccion)
adj=defaultdict(list)
for e in edges:adj[e[0]].append(e[1]);adj[e[1]].append(e[0])
comp={};best=None
for n in adj:
  if n in comp:continue
  st=[n];comp[n]=n;cnt=0
  while st:
    u=st.pop();cnt+=1
    for v in adj[u]:
      if v not in comp:comp[v]=n;st.append(v)
  if not best or cnt>best[1]:best=(n,cnt)
print('nodes',len(adj),'largest',best[1])
edges=[e for e in edges if comp[e[0]]==best[0]]
ids={};NX=[]
def nid(n):
  if n not in ids:ids[n]=len(NX);x,y=merc(*coord[n]);NX.append([round(x,1),round(y,1)])
  return ids[n]
E=[];G=[];names=[]
for a,b,d,tm,ow,seg,hw,nm in edges:
  pts=[merc(*coord[n]) for n in seg];pts=rdp(pts,.6);flat=[round(v,1) for p in pts[1:-1] for v in p]
  E.append([nid(a),nid(b),round(d),round(tm),ow,['motorway','trunk','primary','secondary','tertiary'].index(hw.replace('_link','')) if True else 0]);G.append(flat)
out={'n':[v for p in NX for v in p],'e':[v for e in E for v in e],'g':G,'about':'Carreteras de OpenStreetMap (ODbL). Tiempos estimados por tipo de vía.'}
json.dump(out,open(B+'app/rutas.json','w'),separators=(',',':'))
import os;print('nodes',len(NX),'edges',len(E),os.path.getsize(B+'app/rutas.json'))
