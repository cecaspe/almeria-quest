import json,math,sys,numpy as np
sys.setrecursionlimit(100000)
from PIL import Image
A=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/app/'
L=json.load(open(A+'layers.json'));Z,OX,OY=L['z'],L['ox'],L['oy'];N=2**Z*256
dem=np.asarray(Image.open(A+'dem.png').convert('RGB')).astype(np.float32);E=dem[:,:,0]*256+dem[:,:,1]-500;EH,EW=E.shape
def merc(la,lo):return((lo+180)/360*N-OX,(1-math.asinh(math.tan(la*math.pi/180))/math.pi)/2*N-OY)
def hav(a,b):
  R=6371000;p1,p2=math.radians(a[0]),math.radians(b[0]);dp=p2-p1;dl=math.radians(b[1]-a[1])
  return 2*R*math.asin(math.sqrt(math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2))
def elev(x,y):
  x=min(max(x,0),EW-1.001);y=min(max(y,0),EH-1.001);i,j=int(x),int(y);fx,fy=x-i,y-j
  return float(E[j,i]*(1-fx)*(1-fy)+E[j,i+1]*fx*(1-fy)+E[j+1,i]*(1-fx)*fy+E[j+1,i+1]*fx*fy)
def rdp(P,eps):
  if len(P)<3:return P
  a,b=np.array(P[0]),np.array(P[-1]);d=b-a;n=np.hypot(*d)
  pts=np.array(P);dist=np.abs(d[0]*(pts[:,1]-a[1])-d[1]*(pts[:,0]-a[0]))/n if n>0 else np.hypot(*(pts-a).T)
  i=int(np.argmax(dist))
  if dist[i]>eps:return rdp(P[:i+1],eps)[:-1]+rdp(P[i:],eps)
  return[P[0],P[-1]]
def chain(segs):
  segs=[s[:] for s in segs if len(s)>1];out=[]
  key=lambda p:(round(p[0],6),round(p[1],6))
  while segs:
    c=segs.pop(0);grow=True
    while grow:
      grow=False
      for k,s in enumerate(segs):
        if key(s[0])==key(c[-1]):c+=s[1:]
        elif key(s[-1])==key(c[-1]):c+=s[::-1][1:]
        elif key(s[-1])==key(c[0]):c=s+c[1:]
        elif key(s[0])==key(c[0]):c=s[::-1]+c[1:]
        else:continue
        segs.pop(k);grow=True;break
    out.append(c)
  return out
d=json.load(open(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/senderos/hiking_geom.json'))
R=[];seen=set()
for e in d['elements']:
  t=e['tags'];name=t.get('name') or t.get('ref')
  if not name or t.get('network') not in('rwn','lwn'):continue
  segs=[[(g['lat'],g['lon']) for g in m['geometry'] if g] for m in e.get('members',[]) if m['type']=='way' and m.get('geometry') and m.get('role','') in('','main','forward','backward')]
  ch=chain(segs)
  if not ch:continue
  ch.sort(key=lambda c:-sum(hav(c[i],c[i+1]) for i in range(len(c)-1)))
  main=ch[0];lens=[hav(main[i],main[i+1]) for i in range(len(main)-1)];Lm=sum(lens)
  tot=sum(sum(hav(c[i],c[i+1]) for i in range(len(c)-1)) for c in ch)
  try:km=float(str(t.get('distance','')).replace(',','.').split()[0])
  except:km=0
  if not(1<km<60):km=tot/1000
  if not(2.5<=km<=36):continue
  if Lm<0.5*tot*1000/1000 and Lm<.5*km*1000:pass
  xy=[merc(*p) for p in main];inb=sum(1 for x,y in xy if 0<=x<EW and 0<=y<EH)/len(xy)
  if inb<.6:continue
  # perfil: 60 muestras a lo largo del tramo principal
  cum=[0];[cum.append(cum[-1]+l) for l in lens];prof=[]
  for k in range(61):
    s=Lm*k/60;i=max(0,min(len(lens)-1,next((j for j in range(len(lens)) if cum[j+1]>=s),len(lens)-1)));f=(s-cum[i])/lens[i] if lens[i] else 0
    x=xy[i][0]+(xy[i+1][0]-xy[i][0])*f;y=xy[i][1]+(xy[i+1][1]-xy[i][1])*f;prof.append(round(elev(x,y)))
  sm=np.convolve(np.pad(prof,2,mode='edge'),np.ones(5)/5,'valid');up=float(np.sum(np.clip(np.diff(sm),0,None)));dn=float(np.sum(np.clip(-np.diff(sm),0,None)))
  def num(k):
    try:return float(str(t.get(k,'')).replace(',','.').split()[0])
    except:return None
  asc=num('ascent');des=num('descent')
  asc=up if (not asc or asc>4000 or asc<.6*up) else asc
  des=dn if (not des or des>4000 or des<.6*dn) else des
  asc=round(asc);des=round(des)
  h=km/4;v=asc/400+des/600;hrs=max(h,v)+min(h,v)/2
  loop=t.get('roundtrip')=='yes' or hav(main[0],main[-1])<300
  dif='fácil' if (asc<350 and km<10) else 'difícil' if (asc>900 or km>22) else 'moderada'
  geo=[[round(c[0],1),round(c[1],1)] for c in rdp([merc(*p) for p in main],.45)]
  extra=[[[round(c[0],1),round(c[1],1)] for c in rdp([merc(*p) for p in c2],.6)] for c2 in ch[1:] if len(c2)>1][:12]
  k=(name,round(km))
  if k in seen:continue
  seen.add(k)
  R.append({'id':'r'+str(e['id']),'n':name,'ref':t.get('ref',''),'km':round(km,1),'up':asc,'dn':des,'h':round(hrs,1),'loop':loop,'dif':dif,'net':t.get('network'),
    'desc':(t.get('description') or t.get('note') or '')[:200],'from':t.get('from',''),'to':t.get('to',''),'web':t.get('website',''),
    'g':geo,'x':extra,'pr':prof,'mx':round(max(prof)),'mn':round(min(prof)),'b':[round(min(p[0] for p in geo)),round(min(p[1] for p in geo)),round(max(p[0] for p in geo)),round(max(p[1] for p in geo))]})
R.sort(key=lambda r:r['n'])
json.dump({'about':'Senderos señalizados (PR/SL) de OpenStreetMap © colaboradores de OSM (ODbL). Perfil y desnivel aproximados con el MDT del mapa.','r':R},open(A+'senderos.json','w'),ensure_ascii=False,separators=(',',':'))
import os;print(len(R),os.path.getsize(A+'senderos.json'))
for r in R[:15]:print(r['n'],r['ref'],r['km'],r['up'],r['h'],r['dif'],r['loop'],len(r['g']))
