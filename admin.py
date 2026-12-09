#!/usr/bin/env python3
"""Kaleno admin (local). Run: python3 admin.py  ->  http://127.0.0.1:8766"""
import base64,hashlib,html,json,re,secrets,shutil,subprocess,unicodedata,datetime as dt
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import urllib.request,urllib.parse
from urllib.parse import urljoin,urlparse
R=Path(__file__).resolve().parent;PJ=R/"products.json";CF=R/"config.json";TOKEN=secrets.token_urlsafe(16)
def rj(p,d):
    try:return json.loads(p.read_text("utf8"))
    except Exception:return d
def wj(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=1),"utf8")
def slug(s):
    s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+","-",s).strip("-")[:60] or "produit"
def page(p,c):
    e=html.escape;S=c["site"].rstrip("/");u="../../";im=p["images"];n=e(p["name_fr"]);a=e(p["name_ar"])
    old=f'<s>{p["old_price"]} DH</s> ' if p.get("old_price") else ""
    bl="".join(f'<section class="blk{" r" if i%2 else ""}"><div class="blob"><img loading="lazy" src="{u}{im[(i+1)%len(im)]}" alt="{n}"></div><div><h2>{e(f["t"])}</h2><p>{e(f["d"])}</p></div></section>' for i,f in enumerate(p.get("features",[]))) if im else ""
    ld=json.dumps({"@context":"https://schema.org","@type":"Product","name":p["name_fr"],"image":[f"{S}/{i}" for i in im],"description":p.get("desc",""),"offers":{"@type":"Offer","priceCurrency":"MAD","price":p["price"],"availability":"https://schema.org/InStock"}},ensure_ascii=False)
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{n} — Kaleno</title><meta name="description" content="{e(p.get("desc","")[:155])}"><link rel="canonical" href="{S}/p/{p["slug"]}/">
<meta property="og:title" content="{n}"><meta property="og:image" content="{S}/{im[0] if im else ""}"><link rel="icon" href="{u}assets/icon.png">
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@600;700&family=Poppins:wght@400;600;700;800&display=swap" rel="stylesheet"><link rel="stylesheet" href="{u}style.css">
<script type="application/ld+json">{ld}</script></head><body>
<header><a href="{u}"><img src="{u}assets/logo.png" alt="Kaleno"></a></header>
<main class="w"><section class="blk"><div class="blob"><img src="{u}{im[0] if im else ""}" alt="{n}"></div><div><h1>{n}</h1><div class="ar" dir="rtl">{a}</div><div class="pp">{old}{p["price"]} DH</div><p>{e(p.get("desc",""))}</p><a class="btn" href="#order">Commander / اطلب الآن</a></div></section>
{bl}
<form class="fm" id="of" data-sheet="{e(c.get("sheet",""))}" data-wa="{c["whatsapp"]}" data-p="{n}" data-price="{p["price"]}"><h2 id="order">Commandez maintenant <span class="ar" dir="rtl" style="color:#fff">اطلب الآن</span></h2><p>Paiement à la livraison · الدفع عند الاستلام</p>
<input name="nom" placeholder="Nom complet | الاسم الكامل" required><input name="tel" type="tel" inputmode="tel" pattern="0[5-7][0-9]{{8}}" placeholder="Téléphone | رقم الهاتف" required>
<textarea name="adr" rows="3" placeholder="Adresse + ville | العنوان الكامل والمدينة" required></textarea><button>Confirmer la commande — {p["price"]} DH</button></form></main>
<div class="ft"><b>Kaleno</b> · Gadgets malins pour le quotidien</div><div class="stk"><a class="btn" href="#order">Commander — {p["price"]} DH</a></div><script src="{u}app.js"></script></body></html>'''
def rebuild():
    c,P=rj(CF,{}),rj(PJ,[]);(R/"p").mkdir(exist_ok=True);keep={p["slug"] for p in P}
    for d in (R/"p").iterdir():
        if d.is_dir() and d.name not in keep:shutil.rmtree(d)
    for p in P:
        (R/"p"/p["slug"]).mkdir(exist_ok=True);(R/"p"/p["slug"]/"index.html").write_text(page(p,c),"utf8")
    S=c["site"].rstrip("/");t=dt.date.today().isoformat()
    urls=[(S+"/",t)]+[(f'{S}/p/{p["slug"]}/',p.get("updated",t)) for p in P]
    (R/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"".join(f"  <url>\n    <loc>{l}</loc>\n    <lastmod>{m}</lastmod>\n  </url>\n" for l,m in urls)+"</urlset>\n","utf8")
    (R/"robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {S}/sitemap.xml\n")
def save(b):
    P=rj(PJ,[]);old=next((p for p in P if p["slug"]==b.get("slug")),None);s=old["slug"] if old else slug(b["name_fr"])
    while not old and any(p["slug"]==s for p in P):s+="-2"
    out=[]
    for i in b["images"]:
        m=re.match(r"data:image/(jpeg|png|webp);base64,(.+)$",i,re.S)
        if m:
            raw=base64.b64decode(m.group(2));rel=f"assets/products/{s}-{hashlib.sha1(raw).hexdigest()[:10]}.{'jpg' if m.group(1)=='jpeg' else m.group(1)}"
            (R/rel).write_bytes(raw);out.append(rel)
        elif i.startswith("assets/products/"):out.append(i)
    p={"slug":s,"name_fr":b["name_fr"].strip(),"name_ar":b["name_ar"].strip(),"price":b["price"],"old_price":b.get("old_price",0),"images":out,"features":b.get("features",[]),"desc":b.get("desc","").strip(),"updated":dt.date.today().isoformat()}
    if not p["name_fr"] or not p["price"] or not out:return {"ok":False,"err":"Nom, prix et au moins 1 photo obligatoires."}
    wj(PJ,[p if x["slug"]==s else x for x in P] if old else P+[p]);rebuild();return {"ok":True}
def git(*a):
    r=subprocess.run(["git",*a],cwd=R,capture_output=True,text=True);return r.returncode,(r.stdout+r.stderr).strip()
def publish():
    git("add","-A");rc,_=git("diff","--cached","--quiet");log=[]
    if rc:
        rc,o=git("commit","-m","Kaleno admin: update");log.append(o)
        if rc:return {"ok":False,"log":o}
    rc,o=git("push");log.append(o);return {"ok":rc==0,"log":"\n".join(log)}
UA={"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36","Accept-Language":"en-US,en;q=0.9,fr;q=0.8"}
def get(u,ref=None,mx=3000000):
    if not u.startswith(("http://","https://")):raise ValueError("URL invalide")
    h=dict(UA)
    if ref:h["Referer"]=ref
    with urllib.request.urlopen(urllib.request.Request(u,headers=h),timeout=15) as r:return r.read(mx)
def rank(items):
    def sc(x):
        w,h=x.get("w",0),x.get("h",0)
        return -min(min(w,h),1600)+abs(1-w/h)*500 if w and h else -600
    items=sorted({x["src"]:x for x in items}.values(),key=sc);seen=set();a=[];b=[]
    for x in items:
        (b if x["host"] in seen else a).append(x);seen.add(x["host"])
    return a+b
def bing(q):
    out=[]
    for f in("+filterui:imagesize-large+filterui:aspect-square",""):
        t=get("https://www.bing.com/images/search?q="+urllib.parse.quote(q)+"&qft="+f+"&form=HDRSC2").decode("utf8","ignore")
        for ch in t.split('class="iusc"')[1:]:
            try:d=json.loads(html.unescape(re.search(r' m="([^"]+)"',ch).group(1)))
            except Exception:continue
            s=d.get("murl","")
            if not s.startswith("http") or re.search(r"\.(svg|gif)(\?|$)",s,re.I):continue
            w=re.search(r"(\d{3,5})\s*[x×]\s*(\d{3,5})",ch[:3000])
            out.append({"src":s,"t":d.get("turl",""),"host":urlparse(s).netloc,"w":int(w[1]) if w else 0,"h":int(w[2]) if w else 0})
        if not out:
            for u in re.findall(r'murl(?:&quot;|")\s*:\s*(?:&quot;|")(https?://.*?)(?:&quot;|")',t):
                if not re.search(r"\.(svg|gif)(\?|$)",u,re.I):out.append({"src":u,"t":"","host":urlparse(u).netloc,"w":0,"h":0})
        if len(out)>=8:break
    return rank(out)[:40]
def ddg(q):
    t=get("https://duckduckgo.com/?q="+urllib.parse.quote(q)+"&iax=images&ia=images").decode("utf8","ignore")
    v=re.search(r'vqd=["\']?([\d-]+)',t)
    if not v:return []
    j=json.loads(get("https://duckduckgo.com/i.js?l=us-en&o=json&q="+urllib.parse.quote(q)+"&vqd="+v.group(1)+"&f=,,,,,&p=1",ref="https://duckduckgo.com/").decode("utf8","ignore"))
    return rank([{"src":x["image"],"t":x.get("thumbnail",""),"host":urlparse(x["image"]).netloc,"w":x.get("width",0),"h":x.get("height",0)} for x in j.get("results",[]) if not re.search(r"\.(svg|gif)(\?|$)",x["image"],re.I)])[:40]
def pageimgs(u):
    t=get(u,mx=2500000).decode("utf8","ignore").replace("\\/","/");c=[]
    c+=re.findall(r'<meta[^>]+(?:og:image|twitter:image)[^>]*content=["\']([^"\']+)',t)
    c+=re.findall(r'<img[^>]+(?:data-src|data-original|src)=["\']([^"\']+)',t)
    c+=re.findall(r'https?://[^"\'\s<>\\]+?\.(?:jpe?g|png|webp)',t)
    out=[];seen=set()
    for s in c:
        s=urljoin(u,html.unescape(s));s=re.sub(r"\.(jpe?g|png|webp)_[0-9a-z_.]*$",r".\1",s,flags=re.I)
        if s in seen or not s.startswith("http") or re.search(r"logo|icon|sprite|avatar|pixel|blank|loading|\.svg|\.gif|/\d{1,2}x\d{1,2}",s,re.I):continue
        seen.add(s);out.append({"src":s,"t":s,"host":urlparse(s).netloc})
    return out[:40]
def grab(u):
    p=urlparse(u);d=get(u,ref=p.scheme+"://"+p.netloc+"/",mx=10000000)
    k="jpeg" if d[:2]==b"\xff\xd8" else "png" if d[:4]==b"\x89PNG" else "webp" if d[:4]==b"RIFF" and d[8:12]==b"WEBP" else None
    if not k:raise ValueError("format non supporté")
    return {"ok":True,"data":f"data:image/{k};base64,"+base64.b64encode(d).decode()}
def web(path,b):
    try:
        if path=="images":
            why=[]
            for f in(bing,ddg):
                try:
                    r=f(b["q"])
                    if r:return {"ok":True,"items":r}
                    why.append(f.__name__+": 0 résultat")
                except Exception as e:why.append(f.__name__+": "+str(e)[:70])
            return {"ok":False,"err":"Recherche impossible ("+" | ".join(why)+"). Colle plutôt le lien d'une page produit."}
        if path=="pageimgs":return {"ok":True,"items":pageimgs(b["url"])}
        return grab(b["url"])
    except Exception as e:return {"ok":False,"err":"Erreur : "+str(e)[:160]}
def api(path,b):
    if path=="state":return {"products":rj(PJ,[]),"config":rj(CF,{})}
    if path=="save":return save(b)
    if path=="delete":wj(PJ,[p for p in rj(PJ,[]) if p["slug"]!=b["slug"]]);rebuild();return {"ok":True}
    if path=="config":c=rj(CF,{});c.update({k:str(b[k]).strip() for k in("site","whatsapp","sheet")});wj(CF,c);rebuild();return {"ok":True}
    if path in("images","pageimgs","grab"):return web(path,b)
    if path=="publish":return publish()
    return {"ok":False}
class H(BaseHTTPRequestHandler):
    def send(s,code,body,ct):
        s.send_response(code);s.send_header("Content-Type",ct);s.end_headers();s.wfile.write(body if isinstance(body,bytes) else body.encode())
    def ok(s):return s.headers.get("Host","").split(":")[0] in("127.0.0.1","localhost")
    def do_GET(s):
        if not s.ok():return s.send(403,"no","text/plain")
        p=s.path.split("?")[0]
        if p=="/admin":return s.send(200,UI.replace("@@T@@",TOKEN),"text/html;charset=utf-8")
        if p.startswith("/api/"):
            if s.headers.get("X-Token")!=TOKEN:return s.send(403,"no","text/plain")
            return s.send(200,json.dumps(api(p[5:],None)),"application/json")
        f=(R/(p.lstrip("/") or "index.html"));f=f/"index.html" if f.is_dir() else f
        if f.resolve().is_relative_to(R) and f.suffix in(".html",".css",".js",".json",".png",".jpg",".webp",".xml") and f.exists():
            return s.send(200,f.read_bytes(),{"html":"text/html;charset=utf-8","css":"text/css","js":"text/javascript","json":"application/json","xml":"text/xml"}.get(f.suffix[1:],"image/"+f.suffix[1:]))
        s.send(404,"404","text/plain")
    def do_POST(s):
        if not s.ok() or s.headers.get("X-Token")!=TOKEN:return s.send(403,"no","text/plain")
        b=json.loads(s.rfile.read(int(s.headers.get("Content-Length",0))) or "{}");s.send(200,json.dumps(api(s.path[5:],b)),"application/json")
UI='''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Kaleno Admin</title>
<style>body{font:15px system-ui;background:#f4efe6;color:#0a5c5b;margin:0}main{max-width:760px;margin:auto;padding:16px}h1{color:#0e7c7b}.c{background:#fff;border-radius:18px;padding:16px;margin:12px 0}
input,textarea{width:100%;padding:10px;margin:4px 0 10px;border:1px solid #cdd;border-radius:10px;font:inherit;box-sizing:border-box}button{background:#ff8a5b;color:#0a5c5b;border:0;border-radius:99px;padding:10px 20px;font:inherit;font-weight:700;cursor:pointer}
.g{background:#0e7c7b;color:#fff}.r{display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-bottom:1px solid #eee}#IM img,#CD img{width:72px;height:72px;object-fit:cover;border-radius:12px;margin:3px;cursor:pointer}</style>
<main><h1>Kaleno · Admin</h1><div class=c><b>Produits</b><div id=L></div></div>
<div class=c><b>Produit (ajouter / modifier)</b><br><br>Nom FR<input id=nf>الاسم AR<input id=na dir=rtl>Prix DH<input id=pr type=number>Ancien prix (optionnel)<input id=op type=number>
Photos (la 1ère = principale · clic sur une photo = supprimer)<input id=fi type=file accept=image/* multiple><div id=IM></div>
Recherche automatique des photos (nom du produit, idéalement en anglais)<input id=q placeholder="ex: foldable portable washing machine 12L"><input id=pg placeholder="ou colle le lien d'une page produit (optionnel)"><button class=g onclick=au()>🔎 Trouver les photos automatiquement</button> <small id=st></small><div id=CD></div>
Avantages — une ligne chacun : titre | texte<textarea id=ft rows=5></textarea>Description<textarea id=ds rows=3></textarea><button onclick=sv()>Enregistrer</button> <button class=g onclick=rs()>Nouveau</button></div>
<div class=c><b>Réglages</b><br><br>Site (URL)<input id=c_site>WhatsApp (212...)<input id=c_whatsapp>Google Sheet (URL Apps Script)<input id=c_sheet><button onclick=cf()>Enregistrer</button></div>
<div class=c><button class=g onclick=pb()>🚀 Publier le site</button><pre id=lg></pre></div></main>
<script>const T="@@T@@",$=i=>document.getElementById(i);let E=null,M=[],S;
const api=async(p,b)=>(await fetch("/api/"+p,{method:b?"POST":"GET",headers:{"X-Token":T},body:b?JSON.stringify(b):undefined})).json();
async function ld(){S=await api("state");$("L").innerHTML=S.products.map(p=>`<div class=r><span>${p.name_fr} — ${p.price} DH</span><span><a href="/p/${p.slug}/" target=_blank>↗</a> <button class=g onclick="ed('${p.slug}')">Modifier</button> <button onclick="dl('${p.slug}')">×</button></span></div>`).join("")||"Aucun produit.";["site","whatsapp","sheet"].forEach(k=>$("c_"+k).value=S.config[k]||"")}
const pt=()=>$("IM").innerHTML=M.map((s,i)=>`<img src="${s}" onclick="M.splice(${i},1);pt()">`).join("");
const im=s=>new Promise((r,j)=>{const i=new Image();i.onload=()=>r(i);i.onerror=j;i.src=s});
const cv=(i,m)=>{const k=Math.min(1,m/Math.max(i.width,i.height)),c=document.createElement("canvas");c.width=i.width*k;c.height=i.height*k;c.getContext("2d").drawImage(i,0,0,c.width,c.height);return c};
const sz=async f=>cv(await im(typeof f=="string"?f:URL.createObjectURL(f)),1200).toDataURL("image/jpeg",.82);
$("fi").onchange=async()=>{for(const f of $("fi").files)M.push(await sz(f));$("fi").value="";pt()};
function rs(){E=null;M=[];["nf","na","pr","op","ft","ds"].forEach(i=>$(i).value="");pt()}
function ed(s){const p=S.products.find(x=>x.slug==s);E=s;M=[...p.images];$("nf").value=p.name_fr;$("na").value=p.name_ar;$("pr").value=p.price;$("op").value=p.old_price||"";$("ft").value=p.features.map(f=>f.t+" | "+f.d).join("\\n");$("ds").value=p.desc;pt();scrollTo(0,300)}
async function sv(){const f=$("ft").value.split("\\n").filter(x=>x.trim()).map(l=>{const[a,...b]=l.split("|");return{t:a.trim(),d:b.join("|").trim()}});
const r=await api("save",{slug:E,name_fr:$("nf").value,name_ar:$("na").value,price:+$("pr").value,old_price:+$("op").value||0,images:M,features:f,desc:$("ds").value});alert(r.ok?"✅ Enregistré. Clique « Publier le site ».":r.err);if(r.ok){rs();ld()}}
async function dl(s){if(confirm("Supprimer ?")){await api("delete",{slug:s});ld()}}
async function cf(){await api("config",{site:$("c_site").value,whatsapp:$("c_whatsapp").value,sheet:$("c_sheet").value});alert("✅ Enregistré (toutes les pages mises à jour). Publie.")}
async function pb(){$("lg").textContent="...";const r=await api("publish",{});$("lg").textContent=(r.ok?"✅ Publié\\n":"❌ Erreur\\n")+r.log}
let CD=[];
const hs=i=>{const c=document.createElement("canvas");c.width=c.height=8;const x=c.getContext("2d");x.drawImage(i,0,0,8,8);const d=x.getImageData(0,0,8,8).data,g=[];for(let p=0;p<64;p++)g.push(d[p*4]+d[p*4+1]+d[p*4+2]);const a=g.reduce((s,v)=>s+v)/64;return g.map(v=>v>a?1:0)};
const cd=()=>$("CD").innerHTML=CD.filter(x=>!x.used).slice(0,24).map(x=>`<img src="${x.t||x.src}" referrerpolicy="no-referrer" title="${x.host}" onclick="pk(${CD.indexOf(x)})">`).join("");
async function pk(i){const g=await api("grab",{url:CD[i].src});if(!g.ok)return alert(g.err);M.push(await sz(g.data));CD[i].used=1;pt();cd()}
async function au(){const st=$("st"),u=$("pg").value.trim(),n=Math.max(2,$("ft").value.split("\\n").filter(x=>x.trim()).length+1)-M.length;
 if(n<=0){st.textContent="Tu as déjà assez de photos.";return}
 st.textContent="Recherche…";const r=await api(u?"pageimgs":"images",{q:$("q").value||$("nf").value,url:u});
 if(!r.ok||!r.items.length){st.textContent=r.err||"Aucun résultat. Essaie un nom en anglais ou colle le lien d'une page produit.";return}
 CD=r.items;let got=0;const hh=await Promise.all(M.map(async s=>hs(await im(s))));
 for(const it of CD){if(got>=n)break;st.textContent=`Téléchargement… ${got}/${n}`;
  try{const g=await api("grab",{url:it.src});if(!g.ok)continue;const i=await im(g.data);
   if(Math.min(i.width,i.height)<500||i.width/i.height>1.7||i.height/i.width>1.7)continue;
   const h=hs(i);if(hh.some(o=>o.filter((v,k)=>v!=h[k]).length<=5))continue;
   hh.push(h);M.push(cv(i,1200).toDataURL("image/jpeg",.82));got++;it.used=1;pt()}catch(e){}}
 st.textContent=`✅ ${got}/${n} photos ajoutées. Clique sur une photo pour la supprimer, ou choisis-en une autre ci-dessous. Vérifie qu'il n'y a pas de logo ou de numéro d'un autre vendeur.`;cd()}
ld()</script>'''
if __name__=="__main__":
    rebuild();print("Admin: http://127.0.0.1:8766/admin   |   Aperçu du site: http://127.0.0.1:8766/")
    ThreadingHTTPServer(("127.0.0.1",8766),H).serve_forever()
