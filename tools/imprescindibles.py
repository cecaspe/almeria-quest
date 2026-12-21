# Lista de imprescindibles de Almería + foto principal de su artículo de Wikipedia (licencia libre, con autor)
import json,re,time,html,urllib.request,urllib.parse,os,sys
UA={'User-Agent':'AlmeriaQuestMap/1.0 (hobby map)'}
D=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/fotos/';A=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/app/'
# existentes: id -> artículo
EX={"conjunto-monumental-de-la-alcazaba-de-al":"Alcazaba de Almería","catedral-de-la-encarnacion-de-almeria":"Catedral de la Encarnación de Almería",
"el-cable-ingles":"Cable Inglés","castillo-de-velez-blanco":"Castillo de Vélez-Blanco","mojacar":"Mojácar","nijar":"Níjar","rodalquilar":"Rodalquilar",
"las-negras":"Las Negras","velez-blanco":"Vélez-Blanco","playa-de-monsul":"Ensenada de Mónsul","playa-de-los-genoveses":"Playa de los Genoveses",
"playa-de-los-muertos":"Playa de los Muertos","faro-de-cabo-de-gata":"Faro de Cabo de Gata","mirador-del-arrecife-de-las-sirenas":"Arrecife de las Sirenas",
"la-geoda-de-pulpi":"Geoda de Pulpí","yacimiento-arqueologico-de-los-millares":"Los Millares","minihollywood-oasys":"Oasys MiniHollywood","fort-bravo":"Fort Bravo",
"plataforma-solar-de-almeria":"Plataforma Solar de Almería","observatorio-de-calar-alto":"Observatorio de Calar Alto","castillo-de-san-pedro":"Cala de San Pedro",
"plaza-vieja":"Plaza Vieja (Almería)","castillo-del-marques-de-los-velez":"Castillo del Marqués de los Vélez","agua-amarga":"Agua Amarga",
"la-isleta":"La Isleta del Moro","cuevas-de-sorbas-rutas-y-restaurante":"Karst en Yesos de Sorbas","la-chanca":"La Chanca","cerro-san-cristobal":"Cerro de San Cristóbal (Almería)",
"refugios-de-la-guerra-civil-espanola-de-":"Refugios de la Guerra Civil de Almería","playa-de-cabo-de-gata":"Cabo de Gata"}
# nuevos: id, nombre, tag, artículo, lat, lng, nota
NEW=[
("desierto-de-tabernas","Desierto de Tabernas","turismo/naturaleza","Desierto de Tabernas",37.0533,-2.3833,"El único desierto de Europa: ramblas y badlands donde se rodaron los spaghetti western."),
("sorbas","Sorbas","turismo/pueblo","Sorbas",37.0976,-2.1238,"Casas colgadas sobre el río Aguas y tradición alfarera."),
("laujar-de-andarax","Laujar de Andarax","turismo/pueblo","Laujar de Andarax",36.9937,-2.8893,"Capital de la Alpujarra almeriense, con el nacimiento del Andarax, fuentes y vino de la tierra."),
("lucainena-de-las-torres","Lucainena de las Torres","turismo/pueblo","Lucainena de las Torres",37.0411,-2.2006,"Uno de los pueblos más bonitos de España, con hornos de hierro y la vía verde."),
("vera","Vera","turismo/pueblo","Vera (Almería)",37.2431,-1.8592,"Villa histórica del Levante con su iglesia-fortaleza."),
("cuevas-del-almanzora","Cuevas del Almanzora","turismo/pueblo","Cuevas del Almanzora",37.2968,-1.8806,"Castillo, casas cueva y el museo de Antonio Manuel Campoy."),
("san-jose","San José","turismo/pueblo","San José (Almería)",36.7645,-2.1061,"Corazón turístico de Cabo de Gata, puerta de Genoveses y Mónsul."),
("carboneras","Carboneras","turismo/pueblo","Carboneras",36.9967,-1.8952,"Pueblo marinero con el castillo de San Andrés y calas a un paso."),
("garrucha","Garrucha","turismo/pueblo","Garrucha",37.1808,-1.8220,"Puerto pesquero famoso por su gamba roja."),
("velez-rubio","Vélez-Rubio","turismo/pueblo","Vélez-Rubio",37.6483,-2.0766,"Barroco en la iglesia de la Encarnación y casonas señoriales."),
("maria","María","turismo/pueblo","María (Almería)",37.7106,-2.1651,"Puerta de la Sierra de María, pinares y la ermita de la Virgen de la Cabeza."),
("seron","Serón","turismo/pueblo","Serón",37.3449,-2.5093,"Castillo sobre el Almanzora y jamones curados en la sierra."),
("tabernas","Tabernas","turismo/pueblo","Tabernas",37.0517,-2.3909,"Pueblo del desierto con su castillo nazarí en lo alto."),
("cueva-de-los-letreros","Cueva de los Letreros","turismo/monumento","Cueva de los Letreros",37.6928,-2.0850,"Pinturas rupestres donde aparece el Indalo, símbolo de Almería. Patrimonio de la Humanidad."),
("salinas-de-cabo-de-gata","Salinas de Cabo de Gata","turismo/naturaleza","Salinas de Cabo de Gata",36.7590,-2.2160,"Flamencos y aves en las salinas, con la iglesia de Las Salinas al fondo."),
("cortijo-del-fraile","Cortijo del Fraile","turismo/monumento","Cortijo del Fraile",36.8243,-2.0957,"El cortijo del crimen que inspiró «Bodas de sangre» de Lorca."),
("castillo-de-san-felipe","Castillo de San Felipe (Los Escullos)","turismo/monumento","Castillo de San Felipe (Níjar)",36.8040,-2.0700,"Fortaleza del siglo XVIII sobre la duna fósil de Los Escullos."),
("castillo-de-tabernas","Castillo de Tabernas","turismo/monumento","Castillo de Tabernas",37.0540,-2.3915,"Alcazaba nazarí en un cerro sobre el desierto."),
("castillo-de-seron","Castillo de Serón","turismo/monumento","Castillo de Serón",37.3455,-2.5098,"Fortaleza árabe con vistas al valle del Almanzora."),
]
C=json.load(open(D+'cache.json')) if os.path.exists(D+'cache.json') else {}
def get(u,tries=5):
  for k in range(tries):
    try:
      b=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read();time.sleep(2);return b
    except Exception as e:
      print('  retry',str(e)[:60],u[:80],flush=True);time.sleep(15*(k+1))
  return None
BAD=re.compile(r'(mapa|map|location|localizaci|escudo|bandera|flag|coat|logo|icon|\.svg)',re.I)
def pick(page):
  h=page.decode()
  box=re.search(r'<table class="infobox.*?</table>',h,re.S)
  for part in ([box.group(0)] if box else [])+[h]:
    for m in re.finditer(r'href="(?:https://es\.wikipedia\.org)?/wiki/Archivo:([^"]+)" class="mw-file-description"[^>]*>\s*<img[^>]*src="(//[^"]+)"',part):
      fn=urllib.parse.unquote(m.group(1));src=m.group(2)
      if BAD.search(fn) or '/thumb/' not in src:continue
      return fn,src
  return None
def lic(fn):
  b=get('https://commons.wikimedia.org/wiki/File:'+urllib.parse.quote(fn.replace(' ','_')))
  if not b:return None
  h=b.decode()
  sh=re.search(r'class="licensetpl&#95;short"[^>]*>([^<]+)<',h);lk=re.search(r'class="licensetpl&#95;link"[^>]*>([^<]+)<',h)
  au=re.search(r'id="fileinfotpl&#95;aut"[^>]*>.*?</td>\s*<td[^>]*>(.*?)</td>',h,re.S)
  pd=re.search(r'Public domain|Dominio público',h)
  a=html.unescape(re.sub(r'<[^>]+>','',au.group(1))).strip() if au else ''
  a=re.sub(r'\s+',' ',a)[:80]
  L=html.unescape(sh.group(1)).strip() if sh else ('Dominio público' if pd else '')
  return {'lic':L,'licurl':lk.group(1).strip() if lk else '','author':a or 'Autor en Wikimedia Commons'}
jobs=[(i,t) for i,t in EX.items()]+[(n[0],n[3]) for n in NEW]
for sid,title in jobs:
  if sid in C and C[sid]:continue
  b=get('https://es.wikipedia.org/wiki/'+urllib.parse.quote(title.replace(' ','_')))
  if not b:C[sid]=None;continue
  p=pick(b)
  if not p:print(sid,'sin foto');C[sid]=None;json.dump(C,open(D+'cache.json','w'),ensure_ascii=False);continue
  fn,src=p;src='https:'+re.sub(r'/(\d+)px-','/960px-',src).split('?')[0]
  img=get(src) or get('https:'+p[1].split('?')[0])
  if not img:C[sid]=None;continue
  open(D+'raw/'+sid+'.jpg','wb').write(img)
  L=lic(fn)
  if not L or not L['lic']:print(sid,'sin licencia',fn);C[sid]=None;json.dump(C,open(D+'cache.json','w'),ensure_ascii=False);continue
  C[sid]={'file':fn,'title':title,**L};print(sid,'|',fn,'|',L,flush=True)
  json.dump(C,open(D+'cache.json','w'),ensure_ascii=False)
json.dump({'NEW':NEW},open(D+'new.json','w'),ensure_ascii=False)
print('FIN',sum(1 for v in C.values() if v),'/',len(jobs))
