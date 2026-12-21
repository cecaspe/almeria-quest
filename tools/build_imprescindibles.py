import json,os
from PIL import Image
D=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/fotos/';A=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/app/'
exec(open(D+'imprescindibles.py').read().split('C=json.load')[0].split('UA=')[0])
src=open(D+'imprescindibles.py').read();ns={};exec(src[src.index('EX='):src.index('C=json.load')],ns);EX,NEW=ns['EX'],ns['NEW']
C=json.load(open(D+'cache.json'));os.makedirs(A+'fotos',exist_ok=True)
F={}
for sid,v in C.items():
  if not v or not os.path.exists(D+'raw/'+sid+'.jpg'):continue
  im=Image.open(D+'raw/'+sid+'.jpg').convert('RGB');k=min(1,860/im.width);im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS)
  im.save(A+'fotos/'+sid+'.webp','WEBP',quality=74,method=6)
  F[sid]={'src':'fotos/'+sid+'.webp','author':v['author'],'lic':v['lic'],'url':'https://commons.wikimedia.org/wiki/File:'+v['file'].replace(' ','_'),'alt':v['title']}
spots=[{'id':i,'name':n,'tags':[t,'turismo/top'],'lat':la,'lng':lo,'note':no,'addr':''} for i,n,t,a,la,lo,no in NEW]
json.dump({'about':'Imprescindibles de Almería. Fotos de Wikimedia Commons con su autor y licencia.','must':list(EX.keys()),'spots':spots,'fotos':F},open(A+'imprescindibles.json','w'),ensure_ascii=False,separators=(',',':'))
tot=sum(os.path.getsize(A+'fotos/'+f) for f in os.listdir(A+'fotos'))
print(len(F),'fotos',tot//1024,'KB; sin foto:',[k for k in list(EX)+[n[0] for n in NEW] if k not in F])
