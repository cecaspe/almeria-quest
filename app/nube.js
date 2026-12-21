// Spots y personajes compartidos entre los amigos (Supabase, sin librerías).
(()=>{
const C=window.AQ_CONFIG||{},URL_=String(C.supabaseUrl||"").trim().replace(/\/+$/,""),KEY=String(C.supabaseKey||"").trim();
const on=/^https?:\/\//.test(URL_)&&!!KEY;
let clave="";try{clave=localStorage.getItem("aq-grupo")||""}catch{}
async function rpc(fn,body){
  const h={"Content-Type":"application/json",apikey:KEY};if(KEY.startsWith("eyJ"))h.Authorization="Bearer "+KEY;
  let r;try{r=await fetch(URL_+"/rest/v1/rpc/"+fn,{method:"POST",headers:h,body:JSON.stringify({p_clave:clave,...body}),signal:AbortSignal.timeout?.(20000)})}catch{throw new Error("no hay conexión")}
  const t=await r.text();let d=null;try{d=t?JSON.parse(t):null}catch{}
  if(!r.ok){const m=d?.message||"error "+r.status,e=new Error(/check constraint/.test(m)?"hay algún dato que no vale (¿está en Almería?)":m);e.clave=/clave incorrecta/.test(m);throw e}
  return d}
window.AQNube={on,
  get clave(){return clave},set clave(v){clave=String(v||"").trim();try{clave?localStorage.setItem("aq-grupo",clave):localStorage.removeItem("aq-grupo")}catch{}},
  leer:()=>rpc("aq_leer",{}),caras:ids=>rpc("aq_caras",{p_ids:ids}),
  persona:y=>rpc("aq_guardar_persona",{p_id:y.id,p_secreto:y.secret,p_nombre:y.name,p_frase:y.phrase,p_color:y.color,p_img:y.img}),
  borrarPersona:y=>rpc("aq_borrar_persona",{p_id:y.id,p_secreto:y.secret}),
  spot:(y,s)=>rpc("aq_guardar_spot",{p_autor:y.id,p_secreto:y.secret,p_spot:s}),
  borrarSpot:(y,id)=>rpc("aq_borrar_spot",{p_autor:y.id,p_secreto:y.secret,p_id:id})};
})();
