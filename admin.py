#!/usr/bin/env python3
"""Kaleno admin (local). Run: python3 admin.py  ->  http://127.0.0.1:8766"""
import base64,hashlib,html,json,os,re,secrets,shutil,subprocess,time,unicodedata,datetime as dt
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import urllib.request,urllib.parse,urllib.error
from urllib.parse import urljoin,urlparse
R=Path(__file__).resolve().parent;PJ=R/"products.json";CF=R/"config.json";TOKEN=secrets.token_urlsafe(16)
def rj(p,d):
    try:return json.loads(p.read_text("utf8"))
    except Exception:return d
def wj(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=1),"utf8")
def slug(s):
    s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+","-",s).strip("-")[:60] or "produit"
WA='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38a9.9 9.9 0 0 0 4.74 1.21h.01c5.46 0 9.91-4.45 9.91-9.91 0-2.65-1.03-5.14-2.9-7.01A9.82 9.82 0 0 0 12.04 2zm0 18.15h-.01a8.2 8.2 0 0 1-4.18-1.15l-.3-.18-3.12.82.83-3.04-.2-.31a8.2 8.2 0 0 1-1.26-4.38c0-4.54 3.7-8.24 8.25-8.24 2.2 0 4.27.86 5.82 2.42a8.18 8.18 0 0 1 2.41 5.83c0 4.55-3.7 8.23-8.24 8.23zm4.52-6.16c-.25-.12-1.47-.72-1.69-.81-.23-.08-.39-.12-.56.12-.17.25-.64.81-.78.97-.14.17-.29.19-.54.06-.25-.12-1.05-.39-2-1.23-.74-.66-1.23-1.47-1.38-1.72-.14-.25-.02-.38.11-.51.11-.11.25-.29.37-.43.12-.14.17-.25.25-.41.08-.17.04-.31-.02-.43-.06-.12-.56-1.34-.76-1.84-.2-.48-.4-.42-.56-.42h-.48c-.17 0-.43.06-.66.31-.22.25-.86.85-.86 2.07 0 1.22.89 2.4 1.01 2.56.12.17 1.75 2.67 4.23 3.74.59.26 1.05.41 1.41.52.59.19 1.13.16 1.56.1.48-.07 1.47-.6 1.67-1.18.21-.58.21-1.07.14-1.18-.06-.1-.23-.16-.48-.29z"/></svg>'
TRUCK='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h11v9H3zM14 10h4l3 3v3h-7z"/><circle cx="7.5" cy="17.5" r="1.6"/><circle cx="17" cy="17.5" r="1.6"/></svg>'
CATS=("gadgets","cosmetique","complements","bien-etre")
ARROW='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="%s"/></svg>'
def is_gif(s):return bool(re.search(r"\.gif(\?|$)",s,re.I))
def cover(im):return next((i for i in im if not is_gif(i)),im[0] if im else "")
def fmt_phone(wa):
    d=re.sub(r"\D","",wa)
    d="0"+d[3:] if d.startswith("212") else d
    return " ".join(d[i:i+2] for i in range(0,len(d),2))
RV=R/"reviews.json";KF=Path.home()/".kaleno-avis-key"   # clé hors du dépôt : jamais publiée
def avis_html(s):
    e=html.escape;L=[r for r in rj(RV,[]) if r.get("slug")==s][::-1]
    items="".join(f'<li><p dir="auto">{e(r["text"])}</p><b dir="auto">{e(r["nom"])}</b></li>' for r in L)
    body=f'<ul class="av-list">{items}</ul>' if L else '<p class="av-none">Soyez le premier à donner votre avis · <span dir="rtl">كن أول من يكتب رأيه</span></p>'
    more=f'<button type="button" class="av-all"{"" if len(L)>3 else " hidden"}>Voir tous les avis ({len(L)}) · <span dir="rtl">عرض كل الآراء</span></button>' if L else ""
    x='<button type="button" class="av-x" aria-label="Masquer les avis / إخفاء الآراء"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>' if L else ""
    return f'''<section class="avis" id="avis"><svg class="av-top" viewBox="0 0 1440 30" preserveAspectRatio="none" aria-hidden="true"><path class="f-cream" d="M0 16C260 -2 560 4 860 18S1260 30 1440 10V30H0Z"/></svg><div class="w"><div class="av-head"><h2>Avis des clients <span class="ar" dir="rtl">آراء الزبائن</span></h2>{x}</div>{body}{more}
<details class="av-w"><summary><span dir="rtl">اكتب رأيك</span> · Donnez votre avis</summary><button type="button" class="av-fx" aria-label="Fermer le formulaire / إغلاق"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button><form id="avf" data-slug="{e(s)}">
<input name="nom" maxlength="40" placeholder="اسمك / Votre prénom" aria-label="الاسم / Prénom" required>
<textarea name="avis" rows="3" maxlength="400" placeholder="اكتب رأيك / Votre avis" aria-label="رأيك / Votre avis" required></textarea>
<input class="av-hp" name="site_web" tabindex="-1" autocomplete="off" aria-hidden="true">
<button class="btn">إرسال / Envoyer</button></form></details><a class="btn av-cta" href="#order">Commander / اطلب الآن</a></div><svg class="wave" viewBox="0 0 1440 64" preserveAspectRatio="none" aria-hidden="true"><path class="f-deep" d="M0 34C260 6 560 14 860 36S1260 52 1440 22V64H0Z"/></svg></section>'''
def avis_add(slug,nom,text,rid=None):
    nom,text=str(nom).strip()[:40],str(text).strip()[:400]
    if not nom or not text or not any(p["slug"]==slug for p in rj(PJ,[])):return {"ok":False,"err":"Produit, nom et avis obligatoires."}
    L=rj(RV,[]);rid=rid or secrets.token_hex(8)
    if not any(r["id"]==rid for r in L):wj(RV,L+[{"id":rid,"slug":slug,"nom":nom,"text":text,"date":dt.date.today().isoformat()}])
    rebuild();return {"ok":True}
def sheet(d):
    u=rj(CF,{}).get("sheet","");k=KF.read_text("utf8").strip() if KF.exists() else ""
    if not u or not k:return {"ok":False,"err":"Remplis « Google Sheet » et « Clé des avis » dans Réglages."}
    try:
        with urllib.request.urlopen(urllib.request.Request(u,data=urllib.parse.urlencode(dict(d,key=k)).encode()),timeout=25) as r:return json.loads(r.read())
    except Exception as e:return {"ok":False,"err":"Google Sheet (script à jour ?) : "+str(e)[:120]}
def avis_api(path,b):
    if path=="avis_list":return sheet({"action":"list"})
    if path=="avis_key":KF.write_text(b["key"].strip(),"utf8");return {"ok":True}
    if path=="avis_add":return avis_add(b["slug"],b["nom"],b["text"])
    if path=="avis_del":wj(RV,[r for r in rj(RV,[]) if r["id"]!=b["id"]]);rebuild();return {"ok":True}
    if b["ok"]:
        r=avis_add(b["slug"],b["nom"],b["avis"],b["id"])
        if not r["ok"]:return r
    return sheet({"action":"mod","id":b["id"],"st":"ok" if b["ok"] else "no"})
# ───────────────────────── Suivi des visiteurs (GoatCounter : gratuit, sans cookies) ─────────────────────────
GF=Path.home()/".kaleno-goatcounter-token"   # token API : hors du dépôt, jamais publié
A_START="/* ANALYTICS-START: ajouté par admin.py depuis Réglages - ne pas modifier à la main */"
A_END="/* ANALYTICS-END */"
ANALYTICS_JS=r"""(function(){
  var CODE=@@CODE@@;
  /* page produit /p/<slug>/ -> « slug » ; accueil et autres -> « accueil » */
  var m=location.pathname.match(/\/p\/([^\/]+)/),slug=m?m[1]:"accueil";
  var s=document.createElement("script");s.async=true;s.src="https://gc.zgo.at/count.js";
  s.setAttribute("data-goatcounter","https://"+CODE+".goatcounter.com/count");
  document.head.appendChild(s);
  function ev(name){try{if(window.goatcounter&&window.goatcounter.count)window.goatcounter.count({path:name+"/"+slug,title:name,event:true})}catch(x){}}
  document.addEventListener("click",function(e){
    var a=e.target.closest&&e.target.closest("a[href]");if(!a)return;
    var h=a.getAttribute("href")||"";
    if(h==="#order")ev("cta");                       /* clic sur « Commander / اطلب الآن » */
    else if(h.indexOf("wa.me")>-1)ev("whatsapp");     /* clic sur WhatsApp */
  },true);
  document.addEventListener("submit",function(e){if(e.target&&e.target.id==="of")ev("commande")},true);   /* commande envoyée */
})();"""
def parse_gc(v):
    """'' = aucun · str = code valide · None = invalide (accepte aussi https://code.goatcounter.com)"""
    v=str(v or "").strip().lower()
    if not v:return ""
    m=re.fullmatch(r"(?:https?://)?([a-z0-9][a-z0-9-]{0,40})(?:\.goatcounter\.com)?/?",v)
    return m.group(1) if m else None
def apply_tracking(c):
    """écrit (ou retire) le bloc de suivi à la fin de app.js, d'après config.json"""
    f=R/"app.js";src=f.read_text("utf8");a=src.find(A_START)
    if a!=-1:src=src[:a]+src[src.index(A_END,a)+len(A_END):]
    src=src.rstrip()+"\n";code=parse_gc(c.get("goatcounter")) or ""
    if code:src+="\n"+A_START+"\n"+ANALYTICS_JS.replace("@@CODE@@",json.dumps(code))+"\n"+A_END+"\n"
    if src!=f.read_text("utf8"):f.write_text(src,"utf8")
def ver():return hashlib.md5((R/"style.css").read_bytes()+(R/"app.js").read_bytes()).hexdigest()[:8]
def bump_index():
    """index.html est statique : on met à jour ses numéros de version (style.css / app.js) pour vider le cache"""
    f=R/"index.html"
    if not f.exists():return
    t=f.read_text("utf8");n=re.sub(r"((?:style\.css|app\.js)\?v=)[^\"']+",r"\g<1>"+ver(),t)
    if n!=t:f.write_text(n,"utf8")
def gc_token():return GF.read_text("utf8").strip() if GF.exists() else ""
def gc_save_token(tok):
    if tok:
        GF.write_text(tok,"utf8")
        try:os.chmod(GF,0o600)
        except OSError:pass
    elif GF.exists():GF.unlink()
class GCError(Exception):pass
def gc_get(code,token,path,**params):
    req=urllib.request.Request(f"https://{code}.goatcounter.com/api/v0/{path}?"+urllib.parse.urlencode(params),headers={"Authorization":"Bearer "+token,"Accept":"application/json","User-Agent":"Kaleno-Admin"})
    try:
        with urllib.request.urlopen(req,timeout=12) as r:return json.loads(r.read().decode("utf8"))
    except urllib.error.HTTPError as e:
        if e.code in(401,403):raise GCError("GoatCounter refuse le token. Crée un nouveau token avec la permission « Read statistics ».")
        if e.code==404:raise GCError("Site GoatCounter introuvable. Vérifie le code dans Réglages.")
        if e.code==429:raise GCError("GoatCounter est occupé. Réessaie dans un instant.")
        raise GCError(f"Erreur GoatCounter {e.code}.")
    except (OSError,ValueError):raise GCError("Impossible de joindre GoatCounter. Vérifie ta connexion internet.")
def gc_range(days):
    end=dt.datetime.now(dt.timezone.utc).replace(minute=0,second=0,microsecond=0)+dt.timedelta(hours=1);f="%Y-%m-%dT%H:%M:%SZ"
    return (end-dt.timedelta(days=days)).strftime(f),end.strftime(f)
def gc_stats(code,token,days):
    start,end=gc_range(days)
    def get(path,**kw):
        o=gc_get(code,token,path,start=start,end=end,**kw);time.sleep(.3);return o   # GoatCounter : 4 requêtes/seconde max
    total,hits=get("stats/total"),get("stats/hits",limit=100)
    refs,locs=get("stats/toprefs",limit=8),get("stats/locations",limit=8)
    P={p["slug"]:p for p in rj(PJ,[])};prod={};pages=[];tot={"commande":0,"cta":0,"whatsapp":0}
    row=lambda s:prod.setdefault(s,{"views":0,"cta":0,"orders":0,"wa":0})
    for x in hits.get("hits") or []:
        path=str(x.get("path") or "").lstrip("/");n=int(x.get("count") or 0);k,_,s=path.partition("/");s=s.strip("/")
        if x.get("event"):
            if k in tot:tot[k]+=n;r=row(s);r[{"commande":"orders","cta":"cta","whatsapp":"wa"}[k]]+=n
        elif k=="p" and s:row(s.split("/")[0])["views"]+=n
        else:pages.append({"path":"/"+path,"title":str(x.get("title") or ""),"count":n})
    series=[{"d":str(d.get("day") or "")[:10],"v":int(d["daily"]) if d.get("daily") is not None else int(sum(d.get("hourly") or []))} for d in total.get("stats") or []]
    if days==1:   # 24 h : une barre par heure
        t0=dt.datetime.strptime(start,"%Y-%m-%dT%H:%M:%SZ");series=[]
        for d in sorted(total.get("stats") or [],key=lambda x:str(x.get("day") or "")):
            try:base=dt.datetime.strptime(str(d.get("day"))[:10],"%Y-%m-%d")
            except ValueError:continue
            hrs=list(d.get("hourly") or [])+[0]*24
            for i,v in enumerate(hrs[:24]):
                ts=base+dt.timedelta(hours=i)
                if t0<=ts<t0+dt.timedelta(hours=24):series.append({"d":ts.strftime("%Y-%m-%dT%H:%M:%SZ"),"v":int(v or 0)})
    names=lambda o:[{"name":str(r.get("name") or "").strip() or "Direct / inconnu","count":int(r.get("count") or 0)} for r in o.get("stats") or []]
    vis=max(0,int(total.get("total") or 0)-int(total.get("total_events") or 0))
    plist=[{"slug":s,"name":(P.get(s) or {}).get("name_fr",s),"cover":next(iter((P.get(s) or {}).get("images") or []),""),**v} for s,v in prod.items() if s!="accueil"]
    plist.sort(key=lambda r:(-r["orders"],-r["views"]))
    return {"days":days,"hourly":days==1,"visitors":vis,"orders":tot["commande"],"cta":tot["cta"],"wa":tot["whatsapp"],"series":series,
            "pages":sorted(pages,key=lambda p:-p["count"])[:8],"refs":names(refs),"countries":names(locs),"products":plist[:10],
            "fetchedAt":dt.datetime.now().strftime("%H:%M")}
_gc_cache={}
def gc_api(path,b):
    c=rj(CF,{})
    if path=="gc_token":gc_save_token(str(b.get("token") or "").strip());_gc_cache.clear();return {"ok":True}
    if path=="gc_test":
        typed=parse_gc(b.get("goatcounter"))
        if typed is None:return {"ok":False,"err":"Le code ne peut contenir que des lettres, chiffres et tirets (ex : kaleno)."}
        code=typed or parse_gc(c.get("goatcounter")) or "";token=str(b.get("token") or "").strip() or gc_token()
        if not code:return {"ok":False,"err":"Entre d'abord le code GoatCounter."}
        if not token:return {"ok":False,"err":"Colle d'abord ton token API."}
        s,e=gc_range(7)
        try:t=gc_get(code,token,"stats/total",start=s,end=e)
        except GCError as x:return {"ok":False,"err":str(x)}
        return {"ok":True,"visitors":max(0,int(t.get("total") or 0)-int(t.get("total_events") or 0))}
    days=b.get("days") if b.get("days") in(1,7,30,90) else 7
    code,token=parse_gc(c.get("goatcounter")) or "",gc_token()
    if not code or not token:return {"ok":True,"configured":False,"hasCode":bool(code),"hasToken":bool(token)}
    hit=_gc_cache.get((code,days))
    if hit and time.time()-hit[0]<60 and not b.get("refresh"):return hit[1]
    try:res={"ok":True,"configured":True,**gc_stats(code,token,days)}
    except GCError as x:return {"ok":False,"err":str(x)}
    _gc_cache[(code,days)]=(time.time(),res);return res
def page(p,c):
    e=html.escape;S=c["site"].rstrip("/");u="../../";im=p["images"];n=e(p["name_fr"]);a=e(p["name_ar"])
    wa=c["whatsapp"];price=p["price"];old=p.get("old_price") or 0
    off=round((1-price/old)*100) if old and old>price else 0
    cv=cover(im);desc=p.get("desc","");tel="+"+re.sub(r"\D","",wa);show=fmt_phone(wa)
    V=ver()
    badge='<span class="badge">PROMO</span>' if off else ""
    slides="".join(
        '<figure class="gal-slide">'+(badge if i==0 else "")+
        f'<img src="{u}{x}" alt="{n} — photo {i+1}" decoding="async"'+(' fetchpriority="high"' if i==0 else "" if i==1 else ' loading="lazy"')+'></figure>'
        for i,x in enumerate(im))
    many=len(im)>1
    dots=('<div class="gal-dots">'+"".join(f'<button type="button" aria-label="Photo {i+1}"></button>' for i in range(len(im)))+'</div>') if many else ""
    thumbs=('<div class="gal-thumbs">'+"".join(f'<button type="button" aria-label="Photo {i+1}"><img src="{u}{x}" alt="" loading="lazy"></button>' for i,x in enumerate(im))+'</div>') if many else ""
    nav=('<button type="button" class="gal-nav prev" aria-label="Photo précédente">'+ARROW%"M15 5l-7 7 7 7"+'</button>'
         '<button type="button" class="gal-nav next" aria-label="Photo suivante">'+ARROW%"M9 5l7 7-7 7"+'</button>') if many else ""
    gallery=f'<div class="gal" id="gal" dir="ltr" role="region" aria-roledescription="carousel" aria-label="Photos du produit"><div class="gal-track" tabindex="0">{slides}</div>{nav}{dots}{thumbs}</div>'
    trust='<ul class="trust"><li>Paiement à la livraison · <span class="ar" dir="rtl">الدفع عند الاستلام</span></li></ul>'
    oldp=f"<s>{old} DH</s>" if off else ""
    feats="".join(
        f'<article class="feat"><div class="feat-img"><img loading="lazy" decoding="async" src="{u}{im[(i+1)%len(im)]}" alt="{n}"></div>'
        f'<div><h2 dir="auto">{e(f["t"])}</h2><p dir="auto">{e(f["d"])}</p></div></article>' for i,f in enumerate(p.get("features",[]))) if im else ""
    feats=f'<div class="feats">{feats}</div>' if feats else ""
    ld=json.dumps({"@context":"https://schema.org","@type":"Product","name":p["name_fr"],"brand":{"@type":"Brand","name":"Kaleno"},
        "image":[f"{S}/{i}" for i in im if not is_gif(i)] or [f"{S}/{cv}"],"description":desc,
        "offers":{"@type":"Offer","priceCurrency":"MAD","price":price,"availability":"https://schema.org/InStock","url":f'{S}/p/{p["slug"]}/',"shippingDetails":{"@type":"OfferShippingDetails","shippingRate":{"@type":"MonetaryAmount","value":0,"currency":"MAD"},"shippingDestination":{"@type":"DefinedRegion","addressCountry":"MA"}}}},ensure_ascii=False)
    d155=e(desc[:155])
    wave_top='<svg class="wave" viewBox="0 0 1440 64" preserveAspectRatio="none" aria-hidden="true"><path class="f-deep" d="M0 34C260 6 560 14 860 36S1260 52 1440 22V64H0Z"/></svg>'
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{n} — Kaleno</title><meta name="description" content="{d155}"><meta name="theme-color" content="#172b3d"><link rel="canonical" href="{S}/p/{p["slug"]}/">
<meta property="og:type" content="product"><meta property="og:title" content="{n}"><meta property="og:description" content="{d155}"><meta property="og:url" content="{S}/p/{p["slug"]}/"><meta property="og:image" content="{S}/{cv}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{u}assets/icon.png"><link rel="apple-touch-icon" href="{u}assets/icon.png"><link rel="preload" as="image" href="{u}{im[0]}" fetchpriority="high">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800&family=Poppins:wght@400;500;600;700;800&display=swap" rel="stylesheet"><link rel="stylesheet" href="{u}style.css?v={V}">
<script type="application/ld+json">{ld}</script></head><body class="has-stk">
<a class="fbar" href="#order"><span class="fbar-in"><span class="fbar-tr" aria-hidden="true">{TRUCK}<i></i><i></i><i></i></span><span class="fbar-fr">Livraison gratuite</span><b class="ar" dir="rtl">التوصيل مجاني</b></span></a>
<header class="top"><div class="top-in"><a href="{u}" aria-label="Kaleno — accueil"><img src="{u}assets/logo.svg" alt="Kaleno" width="102" height="30"></a><a class="ic-btn wa" href="https://wa.me/{wa}" aria-label="WhatsApp — écrivez-nous">{WA}</a></div></header>
<main>
<section class="pfold"><div class="pfold-in">{gallery}
<div class="pinfo"><h1>{n}</h1><p class="ar" dir="rtl">{a}</p><div class="pprice"><div class="pp"><b>{price}<small>DH</small></b>{oldp}</div><a class="btn" id="cta" href="#order">Commander / اطلب الآن</a></div>
{trust}</div></div>
<svg class="pfold-wave" viewBox="0 0 1440 30" preserveAspectRatio="none" aria-hidden="true"><path class="f-cream" d="M0 16C260 -2 560 4 860 18S1260 30 1440 10V30H0Z"/></svg></section>
<section class="pbody"><div class="w">{trust}<p class="pdesc" dir="auto">{e(desc)}</p>{feats}</div></section>
<section class="order">{wave_top.replace("f-deep","f-deep")}
<form class="fm" id="of" data-sheet="{e(c.get("sheet",""))}" data-p="{n}" data-price="{price}"><h2 id="order">Commandez maintenant <span class="ar" dir="rtl">اطلب الآن</span></h2><p class="fm-note"><span>Paiement à la livraison</span><span dir="rtl">الدفع عند الاستلام</span></p>
<div class="fm-sum"><img src="{u}{cv}" alt=""><span>{n}<b>{price} DH</b></span></div>
<p class="fm-free">{TRUCK}<span>Livraison gratuite</span><b dir="rtl">التوصيل مجاني</b></p>
<div class="fm-warn" role="note"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l8 3v6c0 4.5-3.200 7.800-8 9-4.800-1.200-8-4.500-8-9V6zM12 8v5M12 16.500v.01"/></svg><div><p dir="rtl" lang="ar"><b>تنويه:</b> نحن نتعامل مع الزبائن الجادين فقط. إذا لم تكن متأكداً من أنك ستستلم الطلبية، فلا تقم بملء الاستمارة.</p></div></div>
<input name="nom" autocomplete="name" placeholder="اكتب اسمك الكامل / Votre nom complet" aria-label="الاسم الكامل / Nom complet" required>
<input name="tel" type="tel" inputmode="tel" autocomplete="tel" pattern="0[5-7][0-9]{{8}}" placeholder="اكتب رقم هاتفك / Votre téléphone" title="Ex : 0612345678 · مثال: 0612345678" aria-label="رقم الهاتف / Téléphone" required>
<textarea name="adr" rows="2" autocomplete="street-address" placeholder="اكتب العنوان والمدينة / Votre adresse et votre ville" aria-label="العنوان والمدينة / Adresse et ville" required></textarea>
<button class="btn">Commander / اطلب الآن</button>
<p class="fm-help"><span>Une question ?</span> <a href="https://wa.me/{wa}">WhatsApp {show}</a></p></form></section>
{avis_html(p["slug"])}
</main>
<footer class="ft ft-s"><img class="ft-logo" src="{u}assets/logo.svg" alt="Kaleno" width="156" height="46"><p class="ft-tag">L’art de vivre <span>malin.</span></p><p class="ar" dir="rtl">فن العيش الذكي</p></footer>
<div class="stk"><div class="stk-p"><b>{price} DH</b>{oldp}</div><a class="btn" href="#order">Commander / اطلب الآن</a></div>
<script src="{u}app.js?v={V}"></script></body></html>'''
def merci(c):
    e=html.escape;V=ver()
    steps="".join(f'<li><div><h2>{t}</h2><p>{d}</p><small dir="ltr">{fr}</small></div></li>' for t,d,fr in(
      ("سنتصل بك لتأكيد الطلبية","سيتم التواصل معك على الرقم الذي أدخلته، فأبقِ هاتفك قريباً منك.","Nous vous contactons pour confirmer votre commande."),
      ("استلم طلبيتك","بعد التأكيد نرسلها إليك بتوصيل مجاني. المرجو أن تكون متواجداً لاستلامها.","Après confirmation, livraison gratuite : merci de la réceptionner."),
      ("افحصها ثم ادفع","يمكنك فحص المنتج قبل أن تدفع، والدفع يكون عند الاستلام.","Vérifiez le produit avant de payer à la livraison.")))
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex">
<title>Merci — Kaleno</title><meta name="theme-color" content="#172b3d"><link rel="icon" href="../assets/icon.png">
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800&family=Poppins:wght@400;500;600;700;800&display=swap" rel="stylesheet"><link rel="stylesheet" href="../style.css?v={V}"></head><body>
<header class="top"><div class="top-in"><a href="../" aria-label="Kaleno"><img src="../assets/logo.svg" alt="Kaleno" width="102" height="30"></a></div></header>
<main><section class="mx-hero"><svg class="mx-ok" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12.5l5 5L20 6.5"/></svg>
<h1 id="mx-h" dir="rtl">شكراً لك! توصلنا بطلبك</h1><p id="mx-s">Merci ! Votre commande est bien reçue.</p>
<p class="mx-sum" id="mx-sum" hidden><span id="mx-p"></span><span dir="rtl">رقم هاتفك: <b dir="ltr" id="mx-tel"></b></span></p>
<svg class="pfold-wave" viewBox="0 0 1440 30" preserveAspectRatio="none" aria-hidden="true"><path class="f-cream" d="M0 16C260 -2 560 4 860 18S1260 30 1440 10V30H0Z"/></svg></section>
<div class="mx"><ol dir="rtl">{steps}</ol>
<a class="btn" href="../">العودة إلى المتجر / Boutique</a></div>
<svg class="wave" viewBox="0 0 1440 64" preserveAspectRatio="none" aria-hidden="true"><path class="f-deep" d="M0 34C260 6 560 14 860 36S1260 52 1440 22V64H0Z"/></svg></main>
<footer class="ft ft-s"><img class="ft-logo" src="../assets/logo.svg" alt="Kaleno" width="156" height="46"><p class="ft-tag">L’art de vivre <span>malin.</span></p><p class="ar" dir="rtl">فن العيش الذكي</p></footer>
<script src="../app.js?v={V}"></script></body></html>'''
def rebuild():
    c,P=rj(CF,{}),rj(PJ,[]);apply_tracking(c);bump_index();(R/"p").mkdir(exist_ok=True);keep={p["slug"] for p in P}
    for d in (R/"p").iterdir():
        if d.is_dir() and d.name not in keep:shutil.rmtree(d)
    for p in P:
        (R/"p"/p["slug"]).mkdir(exist_ok=True);(R/"p"/p["slug"]/"index.html").write_text(page(p,c),"utf8")
    (R/"merci").mkdir(exist_ok=True);(R/"merci"/"index.html").write_text(merci(c),"utf8")
    S=c["site"].rstrip("/");t=dt.date.today().isoformat()
    urls=[(S+"/",t)]+[(f'{S}/p/{p["slug"]}/',p.get("updated",t)) for p in P]
    (R/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"".join(f"  <url>\n    <loc>{l}</loc>\n    <lastmod>{m}</lastmod>\n  </url>\n" for l,m in urls)+"</urlset>\n","utf8")
    (R/"robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {S}/sitemap.xml\n")
def save(b):
    P=rj(PJ,[]);old=next((p for p in P if p["slug"]==b.get("slug")),None);s=old["slug"] if old else slug(b["name_fr"])
    while not old and any(p["slug"]==s for p in P):s+="-2"
    out=[]
    for i in b["images"]:
        m=re.match(r"data:image/(jpeg|png|webp|gif);base64,(.+)$",i,re.S)
        if m:
            raw=base64.b64decode(m.group(2))
            if m.group(1)=="gif" and raw[:3]!=b"GIF":continue
            rel=f"assets/products/{s}-{hashlib.sha1(raw).hexdigest()[:10]}.{'jpg' if m.group(1)=='jpeg' else m.group(1)}"
            (R/rel).write_bytes(raw);out.append(rel)
        elif i.startswith("assets/products/"):out.append(i)
    p={"slug":s,"name_fr":b["name_fr"].strip(),"name_ar":b["name_ar"].strip(),"price":b["price"],"old_price":b.get("old_price",0),"images":out,"features":b.get("features",[]),"desc":b.get("desc","").strip(),"category":b.get("category") if b.get("category") in CATS else "gadgets","updated":dt.date.today().isoformat()}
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
GIF_MAX=8*1024*1024
GIF_RE=re.compile(r"\.gif(\?|#|/|$)",re.I)
BAD=r"logo|icon|sprite|avatar|pixel|blank|loading|spinner|/\d{1,2}x\d{1,2}"
def get(u,ref=None,mx=3000000):
    if not u.startswith(("http://","https://")):raise ValueError("URL invalide")
    h=dict(UA)
    if ref:h["Referer"]=ref
    with urllib.request.urlopen(urllib.request.Request(u,headers=h),timeout=20) as r:return r.read(mx)
def rank(items):
    def sc(x):
        w,h=x.get("w",0),x.get("h",0)
        return -min(min(w,h),1600)+abs(1-w/h)*500 if w and h else -600
    items=sorted({x["src"]:x for x in items}.values(),key=sc);seen=set();a=[];b=[]
    for x in items:
        (b if x["host"] in seen else a).append(x);seen.add(x["host"])
    return a+b
def keep(s,gif):
    """photos : on écarte svg/gif · GIF : on ne garde que les .gif"""
    if gif:return bool(GIF_RE.search(s))
    return not re.search(r"\.(svg|gif)(\?|$)",s,re.I)
def bing(q,gif=False):
    out=[]
    if gif and "gif" not in q.lower():q+=" gif"
    for f in(("+filterui:photo-animatedgif","") if gif else ("+filterui:imagesize-large+filterui:aspect-square","")):
        t=get("https://www.bing.com/images/search?q="+urllib.parse.quote(q)+"&qft="+f+"&form=HDRSC2").decode("utf8","ignore")
        for ch in t.split('class="iusc"')[1:]:
            try:d=json.loads(html.unescape(re.search(r' m="([^"]+)"',ch).group(1)))
            except Exception:continue
            s=d.get("murl","")
            if not s.startswith("http") or not keep(s,gif):continue
            w=re.search(r"(\d{3,5})\s*[x×]\s*(\d{3,5})",ch[:3000])
            out.append({"src":s,"t":d.get("turl",""),"host":urlparse(s).netloc,"w":int(w[1]) if w else 0,"h":int(w[2]) if w else 0})
        if not out:
            for u in re.findall(r'murl(?:&quot;|")\s*:\s*(?:&quot;|")(https?://.*?)(?:&quot;|")',t):
                if keep(u,gif):out.append({"src":u,"t":"","host":urlparse(u).netloc,"w":0,"h":0})
        if len(out)>=8:break
    return rank(out)[:40]
def ddg(q,gif=False):
    if gif and "gif" not in q.lower():q+=" gif"
    t=get("https://duckduckgo.com/?q="+urllib.parse.quote(q)+"&iax=images&ia=images").decode("utf8","ignore")
    v=re.search(r'vqd=["\']?([\d-]+)',t)
    if not v:return []
    j=json.loads(get("https://duckduckgo.com/i.js?l=us-en&o=json&q="+urllib.parse.quote(q)+"&vqd="+v.group(1)+"&f="+(",,,type:gif,," if gif else ",,,,,")+"&p=1",ref="https://duckduckgo.com/").decode("utf8","ignore"))
    return rank([{"src":x["image"],"t":x.get("thumbnail",""),"host":urlparse(x["image"]).netloc,"w":x.get("width",0),"h":x.get("height",0)} for x in j.get("results",[]) if keep(x["image"],gif)])[:40]
def gif_links(t,base):
    """tous les .gif trouvés dans une page (og:image d'abord, puis <img>, puis liens bruts)"""
    t=t.replace("\\/","/").replace("\\u002F","/");c=[]
    c+=re.findall(r'<meta[^>]+(?:og:image|twitter:image)[^>]*content=["\']([^"\']+)',t)
    c+=re.findall(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:og:image|twitter:image)',t)
    c+=re.findall(r'<img[^>]+(?:data-src|data-original|src)=["\']([^"\']+)',t)
    c+=re.findall(r'https?://[^"\'\s<>\\]+?\.gif(?:\?[^"\'\s<>\\]*)?',t)
    out=[];seen=set()
    for s in c:
        s=urljoin(base,html.unescape(s))
        if s in seen or not s.startswith("http") or not GIF_RE.search(s) or re.search(BAD,s,re.I):continue
        seen.add(s);out.append(s)
    return out
def pageimgs(u,gif=False):
    t=get(u,mx=2500000).decode("utf8","ignore").replace("\\/","/")
    if gif:return [{"src":s,"t":"","host":urlparse(s).netloc,"gif":True} for s in gif_links(t,u)[:40]]
    c=[]
    c+=re.findall(r'<meta[^>]+(?:og:image|twitter:image)[^>]*content=["\']([^"\']+)',t)
    c+=re.findall(r'<img[^>]+(?:data-src|data-original|src)=["\']([^"\']+)',t)
    c+=re.findall(r'https?://[^"\'\s<>\\]+?\.(?:jpe?g|png|webp)',t)
    out=[];seen=set()
    for s in c:
        s=urljoin(u,html.unescape(s));s=re.sub(r"\.(jpe?g|png|webp)_[0-9a-z_.]*$",r".\1",s,flags=re.I)
        if s in seen or not s.startswith("http") or re.search(r"logo|icon|sprite|avatar|pixel|blank|loading|\.svg|\.gif|/\d{1,2}x\d{1,2}",s,re.I):continue
        seen.add(s);out.append({"src":s,"t":s,"host":urlparse(s).netloc})
    return out[:40]
def sniff(d):
    if d[:6] in(b"GIF87a",b"GIF89a"):return "gif"
    if d[:2]==b"\xff\xd8":return "jpeg"
    if d[:4]==b"\x89PNG":return "png"
    if d[:4]==b"RIFF" and d[8:12]==b"WEBP":return "webp"
def grab(u,gif=False,_sub=False):
    p=urlparse(u);d=get(u,ref=p.scheme+"://"+p.netloc+"/",mx=10000001);k=sniff(d)
    if k=="gif":
        if len(d)>GIF_MAX:raise ValueError("GIF trop lourd (%.1f Mo, max 8 Mo)"%(len(d)/1048576))
        return {"ok":True,"gif":True,"size":len(d),"data":"data:image/gif;base64,"+base64.b64encode(d).decode()}
    if gif:
        if d[4:8]==b"ftyp" or d[:4]==b"\x1aE\xdf\xa3":raise ValueError("Ce lien est une vidéo (MP4/WebM), pas un GIF. Cherche le lien qui finit par .gif")
        if not k and not _sub:   # une page web (Giphy, Tenor, fiche produit…) : on y cherche un GIF
            for c in gif_links(d.decode("utf8","ignore"),u)[:6]:
                try:return grab(c,True,True)
                except Exception:continue
            raise ValueError("Aucun GIF trouvé sur ce lien")
        raise ValueError("Ce lien n'est pas un GIF")
    if not k:raise ValueError("format non supporté")
    if len(d)>10000000:raise ValueError("image trop lourde")
    return {"ok":True,"data":f"data:image/{k};base64,"+base64.b64encode(d).decode()}
def web(path,b):
    try:
        gif=bool(b.get("gif"))
        if path=="images":
            why=[]
            for f in(bing,ddg):
                try:
                    r=f(b["q"],gif)
                    if r:return {"ok":True,"items":[dict(x,gif=True) for x in r] if gif else r}
                    why.append(f.__name__+": 0 résultat")
                except Exception as e:why.append(f.__name__+": "+str(e)[:70])
            return {"ok":False,"err":"Recherche impossible ("+" | ".join(why)+"). "+("Colle plutôt le lien du GIF." if gif else "Colle plutôt le lien d'une page produit.")}
        if path=="pageimgs":return {"ok":True,"items":pageimgs(b["url"],gif)}
        return grab(b["url"],gif)
    except Exception as e:return {"ok":False,"err":"Erreur : "+str(e)[:160]}
def api(path,b):
    if path=="state":return {"products":rj(PJ,[]),"config":rj(CF,{}),"avis":rj(RV,[]),"hasToken":bool(gc_token())}
    if path in("gc_stats","gc_test","gc_token"):return gc_api(path if path!="gc_stats" else "gc_stats",b or {})
    if path.startswith("avis_"):return avis_api(path,b)
    if path=="save":return save(b)
    if path=="delete":wj(PJ,[p for p in rj(PJ,[]) if p["slug"]!=b["slug"]]);rebuild();return {"ok":True}
    if path=="config":
        g=parse_gc(b.get("goatcounter"))
        if g is None:return {"ok":False,"err":"Code GoatCounter invalide (lettres, chiffres et tirets seulement)."}
        c=rj(CF,{});c.update({k:str(b[k]).strip() for k in("site","whatsapp","sheet")});c["goatcounter"]=g;wj(CF,c);rebuild();return {"ok":True}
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
        if f.resolve().is_relative_to(R) and f.suffix in(".html",".css",".js",".json",".png",".jpg",".webp",".gif",".svg",".woff2",".xml") and f.exists():
            return s.send(200,f.read_bytes(),{"html":"text/html;charset=utf-8","css":"text/css","js":"text/javascript","json":"application/json","xml":"text/xml","svg":"image/svg+xml","jpg":"image/jpeg","woff2":"font/woff2"}.get(f.suffix[1:],"image/"+f.suffix[1:]))
        s.send(404,"404","text/plain")
    def do_POST(s):
        if not s.ok() or s.headers.get("X-Token")!=TOKEN:return s.send(403,"no","text/plain")
        b=json.loads(s.rfile.read(int(s.headers.get("Content-Length",0))) or "{}");s.send(200,json.dumps(api(s.path[5:],b)),"application/json")
UI='''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Kaleno Admin</title>
<style>:root{--deep:#172b3d;--coral:#ff8a5b;--cream:#fff6ea;--lagoon:#21445e;--ink:#0f1e2e}
body{font:15px system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--cream);color:var(--ink);margin:0}
header{background:var(--deep);padding:14px 16px}header div{max-width:760px;margin:auto;display:flex;align-items:center;gap:14px}header img{height:30px}header span{color:var(--cream);opacity:.75;font-weight:600}
main{max-width:760px;margin:auto;padding:16px}.c{background:#fff;border-radius:22px;padding:16px;margin:12px 0}
input,textarea,select{width:100%;padding:10px 12px;margin:4px 0 10px;border:1px solid #cfdad7;border-radius:12px;font:inherit;box-sizing:border-box;background:#fff;color:var(--ink)}input:focus,textarea:focus{outline:2px solid var(--coral);border-color:var(--coral)}
button{background:var(--coral);color:var(--ink);border:0;border-radius:99px;padding:10px 20px;font:inherit;font-weight:700;cursor:pointer}button:hover{filter:brightness(1.06)}
.g{background:var(--deep);color:var(--cream)}.r{display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-bottom:1px solid #eee}
.t{position:relative;display:inline-block;margin:3px;cursor:pointer;vertical-align:top}.t img{width:72px;height:72px;object-fit:cover;border-radius:12px;display:block;background:#eef3f2}
.t em{position:absolute;left:4px;bottom:4px;background:var(--coral);color:var(--ink);font:800 10px/1 system-ui;font-style:normal;padding:3px 5px;border-radius:99px}
.seg{display:inline-flex;background:#e8f0ee;border-radius:99px;padding:4px;gap:4px;margin:4px 0 8px}.seg button{background:transparent;color:var(--ink);padding:7px 16px}.seg button.on{background:var(--deep);color:#fff}
.gl{background:var(--cream);border-radius:16px;padding:12px;margin:8px 0 12px}small{color:#456}hr{border:0;border-top:1px solid #e3ebe9;margin:14px 0}
.tl{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px;margin:10px 0}.tl div{background:var(--cream);border-radius:16px;padding:10px 12px}.tl b{display:block;font-size:24px;line-height:1.1}.tl span{font-size:12px;color:#456}.tl .hi{background:var(--coral)}.tl .hi span{color:var(--ink)}
.bs{display:flex;align-items:flex-end;gap:2px;height:90px;margin:10px 0 2px}.bs i{flex:1;background:var(--lagoon);border-radius:3px 3px 0 0;min-height:3px;opacity:.85}.bs i:hover{background:var(--coral);opacity:1}
.ax{display:flex;justify-content:space-between;font-size:11px;color:#456}.lc{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin-top:12px}.lc h4{margin:0 0 4px;font-size:13px}
.lr{display:flex;justify-content:space-between;gap:8px;padding:4px 0;border-bottom:1px solid #eef2f1;font-size:13px}.lr span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.pt2{width:100%;border-collapse:collapse;font-size:13px;margin-top:6px}.pt2 th,.pt2 td{padding:6px 4px;text-align:right;border-bottom:1px solid #eef2f1}.pt2 th:first-child,.pt2 td:first-child{text-align:left}.pt2 th{font-size:11px;color:#456;font-weight:600}</style>
<header><div><img src=/assets/logo.svg alt=Kaleno><span>Admin</span></div></header><main><div class=c><b>📊 Statistiques</b> <span class=seg id=SR><button id=sd1 onclick="st(1)">24 h</button><button id=sd7 class=on onclick="st(7)">7 jours</button><button id=sd30 onclick="st(30)">30 jours</button><button id=sd90 onclick="st(90)">90 jours</button></span> <button class=g onclick="st(0,1)">↻</button><div id=ST><p>Chargement…</p></div></div>
<div class=c><b>Produits</b><div id=L></div></div>
<div class=c><b>Produit (ajouter / modifier)</b><br><br>Nom FR<input id=nf>الاسم AR<input id=na dir=rtl>Prix DH<input id=pr type=number>Ancien prix (optionnel)<input id=op type=number>Catégorie<select id=ct><option value=gadgets>Gadgets</option><option value=cosmetique>Cosmétique</option><option value=complements>Compléments alimentaires</option><option value=bien-etre>Bien-être</option></select>
Photos et GIF (la 1ère = principale · clic sur une image = supprimer)<input id=fi type=file accept=image/* multiple><div id=IM></div>
<div class=gl><b>🎞️ Tu as un GIF ? Colle juste son lien</b><input id=gl placeholder="https://…/mon-gif.gif   (ou le lien d'une page Giphy / Tenor)"><button class=g onclick=ag()>➕ Ajouter ce GIF</button> <small id=gs>Le GIF garde son animation (max 8 Mo).</small></div>
Recherche automatique<br><span class=seg><button id=m_p class=on onclick="sm('photo')">📷 Photos</button><button id=m_g onclick="sm('gif')">🎞️ GIF</button></span>
<input id=q placeholder="ex: foldable portable washing machine 12L"><input id=pg placeholder="ou colle le lien d'une page produit (optionnel)"><button class=g id=sb onclick=au()>🔎 Trouver les photos automatiquement</button> <small id=st></small><div id=CD></div>
Avantages — une ligne chacun : titre | texte<textarea id=ft rows=5></textarea>Description<textarea id=ds rows=3></textarea><button onclick=sv()>Enregistrer</button> <button class=g onclick=rs()>Nouveau</button></div>
<div class=c><b>Avis clients / آراء الزبائن</b><p><button class=g onclick=al()>↻ Voir les avis en attente</button> <small id=as></small></p><div id=AP></div>
<hr><small>Avis publiés</small><div id=AV></div><hr><small>Ajouter un avis reçu d'un vrai client (WhatsApp…), avec son accord</small><select id=a_s></select><input id=a_n placeholder="Prénom" dir=auto><textarea id=a_t rows=2 maxlength=400 dir=auto placeholder="Son avis"></textarea><button onclick=aa()>Ajouter</button></div>
<div class=c><b>Réglages</b><br><br>Site (URL)<input id=c_site>WhatsApp (212...)<input id=c_whatsapp>Google Sheet (URL Apps Script)<input id=c_sheet>Suivi des visiteurs — code GoatCounter <small>(la 1ère partie de https://<b>CODE</b>.goatcounter.com · vide = suivi désactivé)</small><input id=c_goatcounter placeholder="kaleno"><button onclick=cf()>Enregistrer</button><hr>Clé des avis (la même que KEY dans Apps Script)<input id=ak type=password><button class=g onclick=sk()>Enregistrer la clé</button><hr>Token API GoatCounter <small>(Settings → API → nouveau token, permission « Read statistics » · reste sur cet ordinateur, jamais publié)</small><input id=gtk type=password autocomplete=off placeholder="Coller le token"><button class=g onclick=gt()>Enregistrer le token</button> <button class=g onclick=gx()>Tester la connexion</button> <small id=gs2></small><p><small>Mise en route : 1) crée un site gratuit sur goatcounter.com  2) copie son code ci-dessus et clique « Enregistrer »  3) crée le token API et enregistre-le  4) clique « Publier le site » pour activer le suivi. Pour ne pas te compter toi-même : ouvre une fois ton site avec <b>#toggle-goatcounter</b> à la fin de l'adresse.</small></p></div>
<div class=c><button class=g onclick=pb()>🚀 Publier le site</button><pre id=lg></pre></div></main>
<script>const T="@@T@@",$=i=>document.getElementById(i);let E=null,M=[],S;
const api=async(p,b)=>(await fetch("/api/"+p,{method:b?"POST":"GET",headers:{"X-Token":T},body:b?JSON.stringify(b):undefined})).json();
async function ld(){S=await api("state");$("L").innerHTML=S.products.map(p=>`<div class=r><span>${p.name_fr} — ${p.price} DH</span><span><a href="/p/${p.slug}/" target=_blank>↗</a> <button class=g onclick="ed('${p.slug}')">Modifier</button> <button onclick="dl('${p.slug}')">×</button></span></div>`).join("")||"Aucun produit.";["site","whatsapp","sheet","goatcounter"].forEach(k=>$("c_"+k).value=S.config[k]||"");$("gtk").placeholder=S.hasToken?"•••••• token enregistré (colle un nouveau pour le remplacer)":"Coller le token";
$("a_s").innerHTML=S.products.map(p=>`<option value="${p.slug}">${p.name_fr}</option>`).join("");
$("AV").innerHTML=S.avis.map((r,i)=>`<div class=r><span dir=auto><b>${h(r.nom)}</b> : ${h(r.text)}</span><button onclick=ad(${i})>×</button></div>`).join("")||"<p>Aucun.</p>"}
const h=s=>String(s).replace(/[&<>"]/g,c=>"&#"+c.charCodeAt(0)+";");
let PA=[];
const ap=()=>$("AP").innerHTML=PA.map((r,i)=>`<div class=gl><b>${h(r.nom)}</b> <small>${h(r.slug)} · ${h(r.date)}</small><p dir=auto>${h(r.avis)}</p><button onclick=am(${i},true)>✅ Autoriser / سماح</button> <button class=g onclick=am(${i},false)>✖ Refuser / رفض</button></div>`).join("");
async function al(){$("as").textContent="...";const r=await api("avis_list",{});PA=r.items||[];ap();$("as").textContent=r.ok?PA.length+" en attente":r.err}
async function am(i,ok){const r=await api("avis_mod",{...PA[i],ok});if(!r.ok){alert(r.err);return ld()}PA.splice(i,1);ap();ld();$("as").textContent=ok?"✅ Ajouté. Clique « Publier le site ».":"Refusé."}
async function ad(i){if(confirm("Retirer cet avis ?")){await api("avis_del",{id:S.avis[i].id});ld()}}
async function aa(){const r=await api("avis_add",{slug:$("a_s").value,nom:$("a_n").value,text:$("a_t").value});if(!r.ok)return alert(r.err);$("a_n").value=$("a_t").value="";ld()}
async function sk(){await api("avis_key",{key:$("ak").value});$("ak").value="";alert("✅ Clé enregistrée sur cet ordinateur.")}
const isg=s=>s.startsWith("data:image/gif")||/[.]gif([?]|$)/i.test(s);
const pt=()=>$("IM").innerHTML=M.map((s,i)=>`<span class=t onclick="M.splice(${i},1);pt()"><img src="${s}">${isg(s)?"<em>GIF</em>":""}</span>`).join("");
const rd=f=>new Promise((r,j)=>{const x=new FileReader();x.onload=()=>r(x.result);x.onerror=j;x.readAsDataURL(f)});
const im=s=>new Promise((r,j)=>{const i=new Image();i.onload=()=>r(i);i.onerror=j;i.src=s});
const cv=(i,m)=>{const k=Math.min(1,m/Math.max(i.width,i.height)),c=document.createElement("canvas");c.width=i.width*k;c.height=i.height*k;c.getContext("2d").drawImage(i,0,0,c.width,c.height);return c};
const sz=async f=>cv(await im(typeof f=="string"?f:URL.createObjectURL(f)),1200).toDataURL("image/jpeg",.82);
$("fi").onchange=async()=>{for(const f of $("fi").files){if(f.type=="image/gif"){if(f.size>8388608){alert("GIF trop lourd (max 8 Mo) : "+f.name);continue}M.push(await rd(f))}else M.push(await sz(f))}$("fi").value="";pt()};
function rs(){E=null;M=[];["nf","na","pr","op","ft","ds"].forEach(i=>$(i).value="");$("ct").value="gadgets";pt()}
function ed(s){const p=S.products.find(x=>x.slug==s);E=s;M=[...p.images];$("nf").value=p.name_fr;$("na").value=p.name_ar;$("pr").value=p.price;$("op").value=p.old_price||"";$("ft").value=p.features.map(f=>f.t+" | "+f.d).join("\\n");$("ds").value=p.desc;$("ct").value=p.category||"gadgets";pt();scrollTo(0,300)}
async function sv(){const f=$("ft").value.split("\\n").filter(x=>x.trim()).map(l=>{const[a,...b]=l.split("|");return{t:a.trim(),d:b.join("|").trim()}});
const r=await api("save",{slug:E,name_fr:$("nf").value,name_ar:$("na").value,price:+$("pr").value,old_price:+$("op").value||0,category:$("ct").value,images:M,features:f,desc:$("ds").value});alert(r.ok?"✅ Enregistré. Clique « Publier le site ».":r.err);if(r.ok){rs();ld()}}
async function dl(s){if(confirm("Supprimer ?")){await api("delete",{slug:s});ld()}}
async function cf(){const r=await api("config",{site:$("c_site").value,whatsapp:$("c_whatsapp").value,sheet:$("c_sheet").value,goatcounter:$("c_goatcounter").value});alert(r.ok?"✅ Enregistré (toutes les pages mises à jour). Clique « Publier le site ».":r.err);if(r.ok)st(0,1)}
async function gt(){await api("gc_token",{token:$("gtk").value});$("gtk").value="";await ld();$("gs2").textContent="✅ Token enregistré sur cet ordinateur.";st(0,1)}
async function gx(){const s=$("gs2");s.textContent="Test…";const r=await api("gc_test",{goatcounter:$("c_goatcounter").value,token:$("gtk").value});s.textContent=r.ok?"✅ Connecté · "+r.visitors+" visiteurs ces 7 derniers jours":"❌ "+r.err}
let SD=7;const fm=n=>Number(n||0).toLocaleString("fr-FR");
async function st(d,force){if(d)SD=d;[1,7,30,90].forEach(x=>$("sd"+x).className=x==SD?"on":"");const b=$("ST");b.innerHTML="<p>Chargement…</p>";const r=await api("gc_stats",{days:SD,refresh:!!force});
 if(!r.ok){b.innerHTML="<p>❌ "+h(r.err||"Erreur")+"</p>";return}
 if(!r.configured){b.innerHTML="<p>"+(r.hasCode?"Presque fini : colle ton token API GoatCounter dans Réglages (en bas).":"Le suivi n'est pas encore activé. C'est gratuit, sans cookies, et ça prend 3 minutes : voir « Réglages » en bas de la page.")+"</p>";return}
 const lab=x=>r.hourly?new Date(x).toLocaleString("fr-FR",{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}):x,mx=Math.max(1,...r.series.map(x=>x.v)),rate=r.visitors?(r.orders/r.visitors*100).toFixed(1).replace(".",",")+" %":"–",
  tile=(n,l,c)=>`<div class="${c||""}"><b>${n}</b><span>${l}</span></div>`,lst=(t,a,f)=>`<div><h4>${t}</h4>${a.length?a.map(f).join(""):"<small>Pas encore de données</small>"}</div>`,lr=(n,c)=>`<div class=lr><span title="${h(n)}">${h(n)}</span><b>${fm(c)}</b></div>`;
 b.innerHTML=`<div class=tl>${tile(fm(r.visitors),"Visiteurs")}${tile(fm(r.orders),"Commandes envoyées","hi")}${tile(fm(r.cta),"Clics « Commander »")}${tile(fm(r.wa),"Clics WhatsApp")}${tile(rate,"Commandes / visiteur")}</div>`
  +`<div class=bs>${r.series.map(x=>`<i title="${lab(x.d)} · ${x.v} visiteurs" style="height:${Math.max(3,Math.round(x.v/mx*100))}%"></i>`).join("")}</div>`+(r.series.length?`<div class=ax><span>${lab(r.series[0].d)}</span><span>${lab(r.series[r.series.length-1].d)}</span></div>`:"")
  +(r.products.length?`<table class=pt2><tr><th>Produit</th><th>Visiteurs</th><th>Clics Commander</th><th>WhatsApp</th><th>Commandes</th></tr>${r.products.map(p=>`<tr><td>${h(p.name)}</td><td>${fm(p.views)}</td><td>${fm(p.cta)}</td><td>${fm(p.wa)}</td><td><b>${fm(p.orders)}</b></td></tr>`).join("")}</table>`:"")
  +`<div class=lc>${lst("D\u2019où viennent les visiteurs",r.refs,x=>lr(x.name,x.count))}${lst("Pays",r.countries,x=>lr(x.name,x.count))}${lst("Pages les plus vues",r.pages,x=>lr(x.title||x.path,x.count))}</div>`
  +`<small>Mis à jour à ${r.fetchedAt} · visiteurs uniques · tes propres visites ne sont pas comptées si tu as utilisé #toggle-goatcounter.</small>`}
async function pb(){$("lg").textContent="...";const r=await api("publish",{});$("lg").textContent=(r.ok?"✅ Publié\\n":"❌ Erreur\\n")+r.log}
let CD=[];
const hs=i=>{const c=document.createElement("canvas");c.width=c.height=8;const x=c.getContext("2d");x.drawImage(i,0,0,8,8);const d=x.getImageData(0,0,8,8).data,g=[];for(let p=0;p<64;p++)g.push(d[p*4]+d[p*4+1]+d[p*4+2]);const a=g.reduce((s,v)=>s+v)/64;return g.map(v=>v>a?1:0)};
const cd=()=>$("CD").innerHTML=CD.filter(x=>!x.used).slice(0,24).map(x=>`<span class=t onclick="pk(${CD.indexOf(x)})"><img src="${x.gif?x.src:(x.t||x.src)}" data-t="${x.t||""}" loading=lazy referrerpolicy="no-referrer" title="${x.host}" onerror="if(this.dataset.t&&this.src!=this.dataset.t)this.src=this.dataset.t">${x.gif?"<em>GIF</em>":""}</span>`).join("");
async function pk(i){const g=await api("grab",{url:CD[i].src,gif:!!CD[i].gif});if(!g.ok)return alert(g.err);M.push(g.gif?g.data:await sz(g.data));CD[i].used=1;pt();cd()}
let MODE="photo";
function sm(m){MODE=m;$("m_p").className=m=="photo"?"on":"";$("m_g").className=m=="gif"?"on":"";CD=[];cd();$("st").textContent="";
 $("sb").textContent=m=="gif"?"🔎 Chercher des GIF":"🔎 Trouver les photos automatiquement";
 $("q").placeholder=m=="gif"?"ex: foldable washing machine (on ajoute « gif » tout seul)":"ex: foldable portable washing machine 12L";
 $("pg").placeholder=m=="gif"?"ou colle le lien d'une page qui contient des GIF (optionnel)":"ou colle le lien d'une page produit (optionnel)"}
async function ag(){const s=$("gs"),u=$("gl").value.trim();if(!u){s.textContent="Colle d'abord le lien du GIF.";return}
 s.textContent="Téléchargement du GIF…";const g=await api("grab",{url:u,gif:true});
 if(!g.ok){s.textContent="❌ "+g.err;return}
 M.push(g.data);pt();$("gl").value="";s.textContent=`✅ GIF ajouté (${(g.size/1048576).toFixed(1)} Mo). Clique « Enregistrer » pour le garder.`}
$("gl").onkeydown=e=>{if(e.key=="Enter")ag()};
async function au(){const st=$("st"),u=$("pg").value.trim();
 if(MODE=="gif"){st.textContent="Recherche de GIF…";const r=await api(u?"pageimgs":"images",{q:$("q").value||$("nf").value,url:u,gif:true});
  if(!r.ok||!r.items.length){CD=[];cd();st.textContent=r.err||"Aucun GIF trouvé. Essaie d'autres mots, ou colle le lien du GIF dans la case du haut.";return}
  CD=r.items.map(x=>({...x,gif:true}));cd();st.textContent=`✅ ${CD.length} GIF trouvés — clique sur celui que tu veux ajouter.`;return}
 const n=Math.max(2,$("ft").value.split("\\n").filter(x=>x.trim()).length+1)-M.length;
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
ld().then(()=>st(7))</script>'''
if __name__=="__main__":
    rebuild();print("Admin: http://127.0.0.1:8766/admin   |   Aperçu du site: http://127.0.0.1:8766/")
    ThreadingHTTPServer(("127.0.0.1",8766),H).serve_forever()
