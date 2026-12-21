// Convierte un selfie en un personaje recortado de cartulina.
// Todo ocurre en el dispositivo: la foto original no se guarda ni se envía a ningún sitio.
(()=>{
const BASE=document.currentScript.src.replace(/[^/]*$/,"");
const mk=(w,h)=>{const c=document.createElement("canvas");c.width=Math.max(1,Math.round(w));c.height=Math.max(1,Math.round(h));return c};
const g2=(c,r)=>c.getContext("2d",r?{willReadFrequently:true}:undefined);
const limit=(p,ms,msg)=>Promise.race([p,new Promise((_,r)=>setTimeout(()=>r(new Error(msg)),ms))]);

async function abrir(file){
  let im;
  try{im=await createImageBitmap(file,{imageOrientation:"from-image"})}
  catch{const u=URL.createObjectURL(file);try{im=new Image();im.src=u;await im.decode()}catch{throw new Error("no puedo leer esa foto; prueba con un JPG o hazte una nueva")}finally{setTimeout(()=>URL.revokeObjectURL(u),2000)}}
  const k=Math.min(1,768/Math.max(im.width,im.height)),c=mk(im.width*k,im.height*k);g2(c,1).drawImage(im,0,0,c.width,c.height);im.close?.();return c}

let motor=null;
function cargar(){return motor||(motor=(async()=>{
  if(!window.SelfieSegmentation)await new Promise((ok,no)=>{const s=document.createElement("script");s.src=BASE+"selfie_segmentation.js";s.crossOrigin="anonymous";s.onload=ok;s.onerror=()=>no(new Error("no se pudo cargar el recortador"));document.head.append(s)});
  const m=new window.SelfieSegmentation({locateFile:f=>BASE+f});m.setOptions({modelSelection:0,selfieMode:false});await m.initialize();return m})().catch(e=>{motor=null;throw e}))}

async function mascara(c){
  const m=await limit(cargar(),60000,"el recortador tarda demasiado");
  const res=new Promise(ok=>m.onResults(r=>{const t=mk(c.width,c.height),g=g2(t,1);g.drawImage(r.segmentationMask,0,0,t.width,t.height);ok(g.getImageData(0,0,t.width,t.height).data)}));
  await limit(m.send({image:c}),30000,"el recortador tarda demasiado");
  const d=await limit(res,5000,"el recortador no responde"),a=new Float32Array(c.width*c.height);
  for(let i=0;i<a.length;i++)a[i]=Math.min(d[i*4],d[i*4+3])/255;
  return a}

// Se queda solo con la persona más grande y tapa los agujeros.
function limpiar(a,w,h){
  const n=w*h,lab=new Int32Array(n),q=new Int32Array(n);let best=0,bn=0,k=0;
  for(let i=0;i<n;i++){if(lab[i]||a[i]<.5)continue;k++;let s=0,e=0;q[e++]=i;lab[i]=k;
    while(s<e){const p=q[s++],x=p%w;for(const t of[x?p-1:-1,x<w-1?p+1:-1,p-w,p+w])if(t>=0&&t<n&&!lab[t]&&a[t]>=.5){lab[t]=k;q[e++]=t}}
    if(e>bn){bn=e;best=k}}
  if(bn<n*.05)return null;
  const out=new Uint8Array(n);let s=0,e=0;const push=i=>{if(!out[i]&&lab[i]!==best){out[i]=1;q[e++]=i}};
  for(let x=0;x<w;x++)push(x);for(let y=0;y<h;y++){push(y*w);push(y*w+w-1)}
  while(s<e){const p=q[s++],x=p%w;if(x)push(p-1);if(x<w-1)push(p+1);if(p>=w)push(p-w);if(p<n-w)push(p+w)}
  const r=new Float32Array(n);for(let i=0;i<n;i++)r[i]=lab[i]===best?Math.max(.5,a[i]):out[i]?(lab[i]?0:Math.min(a[i],.49)):1;
  return r}

function ovalo(w,h){const a=new Float32Array(w*h),rx=w*.4,ry=h*.44;for(let y=0;y<h;y++)for(let x=0;x<w;x++){const d=Math.hypot((x-w/2)/rx,(y-h/2)/ry);a[y*w+x]=Math.max(0,Math.min(1,(1.03-d)/.06))}return a}

// Filtro de Kuwahara: aplana la foto en manchas, como papel pintado.
function pintar(img,w,h,R){
  const n=(w+1)*(h+1),S=[0,1,2].map(()=>new Float64Array(n)),L=new Float64Array(n),L2=new Float64Array(n),d=img.data,o=new Uint8ClampedArray(d);
  for(let y=0;y<h;y++){let r=0,g=0,b=0,l=0,l2=0;for(let x=0;x<w;x++){const i=(y*w+x)*4,q=(y+1)*(w+1)+x+1,u=q-w-1,v=d[i]*.3+d[i+1]*.59+d[i+2]*.11;
    r+=d[i];g+=d[i+1];b+=d[i+2];l+=v;l2+=v*v;S[0][q]=S[0][u]+r;S[1][q]=S[1][u]+g;S[2][q]=S[2][u]+b;L[q]=L[u]+l;L2[q]=L2[u]+l2}}
  const sum=(A,x0,y0,x1,y1)=>A[y1*(w+1)+x1]-A[y0*(w+1)+x1]-A[y1*(w+1)+x0]+A[y0*(w+1)+x0];
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){let bv=1e18,B=null;
    for(let k=0;k<4;k++){const x0=Math.max(0,k&1?x:x-R),x1=Math.min(w,k&1?x+R+1:x+1),y0=Math.max(0,k&2?y:y-R),y1=Math.min(h,k&2?y+R+1:y+1),N=(x1-x0)*(y1-y0),m=sum(L,x0,y0,x1,y1)/N,va=sum(L2,x0,y0,x1,y1)/N-m*m;if(va<bv){bv=va;B=[x0,y0,x1,y1,N]}}
    const i=(y*w+x)*4;for(let c=0;c<3;c++){const p=sum(S[c],B[0],B[1],B[2],B[3])/B[4];o[i+c]=p*.8+d[i+c]*.2}}
  // color más vivo y luz en escalones suaves
  for(let i=0;i<o.length;i+=4){const l=o[i]*.3+o[i+1]*.59+o[i+2]*.11,st=Math.round(l/22)*22,t=l*.6+st*.4,nl=128+(t-128)*1.08+6;for(let c=0;c<3;c++)o[i+c]=nl+(o[i+c]-l)*1.22}
  img.data.set(o);return img}

// Borde blanco troquelado y canto de cartón, igual que el resto de personajes.
function pegatina(p,B){
  const w=p.width,h=p.height,tinte=col=>{const c=mk(w,h),g=g2(c);g.drawImage(p,0,0);g.globalCompositeOperation="source-in";g.fillStyle=col;g.fillRect(0,0,w,h);return c};
  const c=mk(w+B*2+5,h+B+8),g=g2(c),sello=(t,dx,dy)=>{for(let i=0;i<36;i++){const a=i/36*Math.PI*2;g.drawImage(t,B+Math.cos(a)*B+dx,B+Math.sin(a)*B+dy)}};
  sello(tinte("#d8c39c"),4,6);sello(tinte("#fffdf6"),0,0);g.drawImage(p,B,B);return c}

function exportar(c){
  for(let k=1;k>.3;k*=.82){let t=c;if(k<1){t=mk(c.width*k,c.height*k);const g=g2(t);g.imageSmoothingQuality="high";g.drawImage(c,0,0,t.width,t.height)}
    let u=t.toDataURL("image/webp",.84);if(!u.startsWith("data:image/webp"))u=t.toDataURL("image/png");
    if(u.length<240000)return u}
  throw new Error("la imagen pesa demasiado")}

async function hacer(file){
  const c=await abrir(file),w=c.width,h=c.height;let a=null,auto=true;
  try{a=limpiar(await mascara(c),w,h)}catch(e){console.warn("Selfie:",e)}
  if(!a){a=ovalo(w,h);auto=false}
  let x0=w,y0=h,x1=0,y1=0;for(let y=0;y<h;y++)for(let x=0;x<w;x++)if(a[y*w+x]>.5){x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)}
  const bw=x1-x0+1,bh=y1-y0+1,k=Math.min(520/bh,560/bw),W=Math.round(bw*k),H=Math.round(bh*k);
  const m=mk(w,h),mi=g2(m).createImageData(w,h);for(let i=0;i<a.length;i++)mi.data[i*4+3]=a[i]*255;g2(m).putImageData(mi,0,0);
  const p=mk(W,H),g=g2(p,1);g.imageSmoothingQuality="high";g.drawImage(c,x0,y0,bw,bh,0,0,W,H);
  const im=pintar(g.getImageData(0,0,W,H),W,H,3);
  const m2=mk(W,H),mg=g2(m2,1);mg.imageSmoothingQuality="high";mg.drawImage(m,x0,y0,bw,bh,0,0,W,H);const md=mg.getImageData(0,0,W,H).data;
  for(let i=0;i<W*H;i++){const t=Math.max(0,Math.min(1,(md[i*4+3]/255-.42)/.28));im.data[i*4+3]=255*t*t*(3-2*t)}
  g.putImageData(im,0,0);
  return{img:exportar(pegatina(p,11)),auto}}

// Muñeco de papel para quien no quiera poner su cara.
function muneco(color){
  const c=mk(360,470),g=g2(c),f=(col,...p)=>{g.fillStyle=col;g.beginPath();p.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.fill()};
  f(color,[20,470],[48,330],[130,285],[230,285],[312,330],[340,470]);f("rgba(0,0,0,.14)",[180,285],[230,285],[312,330],[340,470],[180,470]);
  f("#e2b27f",[145,250],[215,250],[222,300],[180,335],[138,300]);
  f("#f3cb9b",[95,85],[180,50],[265,85],[278,175],[232,262],[180,285],[128,262],[82,175]);f("rgba(150,90,40,.16)",[180,50],[265,85],[278,175],[232,262],[180,285]);
  f("#6b452c",[78,150],[80,70],[140,20],[225,14],[285,66],[284,150],[258,104],[180,92],[108,108]);f("rgba(0,0,0,.16)",[225,14],[285,66],[284,150],[258,104],[180,92]);
  g.fillStyle="#4a3426";[138,222].forEach(x=>{g.beginPath();g.ellipse(x,165,9,13,0,0,7);g.fill()});
  g.fillStyle="rgba(229,83,61,.35)";[116,244].forEach(x=>{g.beginPath();g.arc(x,200,15,0,7);g.fill()});
  g.strokeStyle="#4a3426";g.lineWidth=7;g.lineCap="round";g.beginPath();g.arc(180,196,32,.35,Math.PI-.35);g.stroke();
  return exportar(pegatina(c,11))}

window.AQSelfie={hacer,muneco,cargar};
})();
