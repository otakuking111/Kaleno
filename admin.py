#!/usr/bin/env python3
"""Kaleno admin (local). Run: python3 admin.py  ->  http://127.0.0.1:8766"""
import base64,hashlib,html,json,os,re,secrets,shutil,subprocess,sys,threading,time,unicodedata,datetime as dt
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import urllib.request,urllib.parse,urllib.error
from urllib.parse import urljoin,urlparse
import importer as IM
import variants as VR
R=Path(__file__).resolve().parent;PJ=R/"products.json";CF=R/"config.json";TOKEN=secrets.token_urlsafe(16)
def rj(p,d):
    try:return json.loads(p.read_text("utf8"))
    except Exception:return d
def wj(p,d):   # écriture atomique : jamais de fichier à moitié écrit
    t=p.with_name(p.name+".tmp");t.write_text(json.dumps(d,ensure_ascii=False,indent=1),"utf8");os.replace(t,p)
IM.setup(R,sys.modules[__name__])
def slug(s):
    s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+","-",s).strip("-")[:60] or "produit"
WA='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38a9.9 9.9 0 0 0 4.74 1.21h.01c5.46 0 9.91-4.45 9.91-9.91 0-2.65-1.03-5.14-2.9-7.01A9.82 9.82 0 0 0 12.04 2zm0 18.15h-.01a8.2 8.2 0 0 1-4.18-1.15l-.3-.18-3.12.82.83-3.04-.2-.31a8.2 8.2 0 0 1-1.26-4.38c0-4.54 3.7-8.24 8.25-8.24 2.2 0 4.27.86 5.82 2.42a8.18 8.18 0 0 1 2.41 5.83c0 4.55-3.7 8.23-8.24 8.23zm4.52-6.16c-.25-.12-1.47-.72-1.69-.81-.23-.08-.39-.12-.56.12-.17.25-.64.81-.78.97-.14.17-.29.19-.54.06-.25-.12-1.05-.39-2-1.23-.74-.66-1.23-1.47-1.38-1.72-.14-.25-.02-.38.11-.51.11-.11.25-.29.37-.43.12-.14.17-.25.25-.41.08-.17.04-.31-.02-.43-.06-.12-.56-1.34-.76-1.84-.2-.48-.4-.42-.56-.42h-.48c-.17 0-.43.06-.66.31-.22.25-.86.85-.86 2.07 0 1.22.89 2.4 1.01 2.56.12.17 1.75 2.67 4.23 3.74.59.26 1.05.41 1.41.52.59.19 1.13.16 1.56.1.48-.07 1.47-.6 1.67-1.18.21-.58.21-1.07.14-1.18-.06-.1-.23-.16-.48-.29z"/></svg>'
TRUCK='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h11v9H3zM14 10h4l3 3v3h-7z"/><circle cx="7.5" cy="17.5" r="1.6"/><circle cx="17" cy="17.5" r="1.6"/></svg>'
def cat_keys():return [c["key"] for c in IM.cats()]   # source unique : categories.json
TPLS=(1,2,3,4,5,6)   # modèles de page produit : 3 = design d'origine (par défaut) ; 1,2,4,5,6 = tpl.css
def tpl_of(v):
    try:v=int(v)
    except Exception:return 3
    return v if v in TPLS else 3
def tpls_of(p):   # (هاتف، تابلت، حاسوب) — المنتجات القديمة: نفس التصميم للجميع
    m=tpl_of(p.get("tpl",3))
    return m,tpl_of(p.get("tpl_t",m)),tpl_of(p.get("tpl_d",m))
ARROW='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="%s"/></svg>'
CASH='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h18v10H3zM12 9.600a2.400 2.400 0 1 0 0 4.800 2.400 2.400 0 0 0 0-4.800zM6.500 10v.01M17.500 14v.01"/></svg>'
SHIELD='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l8 3v6c0 4.500-3.200 7.800-8 9-4.800-1.200-8-4.500-8-9V6zM8.500 12l2.500 2.500 4.500-5"/></svg>'
CLOCK_S='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>'
MOON='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z"/></svg>'
def sig(c):
    """signature du site (en français, une seule ligne) : © année · Instagram · droits réservés (l'année se met à jour seule via app.js)"""
    ig=re.sub(r"[^\w.]","",str(c.get("instagram") or "kaleno.maroc"))
    return (f'<div class="sig"><p class="sig-l"><span>© <i data-y style="font-style:normal">{dt.date.today().year}</i> Kaleno</span><a href="https://www.instagram.com/{ig}/" target="_blank" rel="noopener">{ig}</a><span>Tous droits réservés</span></p></div>')
def foot(c,u):   # pied des pages produit et « merci » : petit cachet en français
    return (f'<footer class="ft ft-s"><div class="ft-brand"><img class="ft-logo" src="{u}assets/logo.svg" alt="Kaleno" width="88" height="26">'
            f'<p class="ft-tag">L’art de vivre malin</p></div>{sig(c)}</footer>')
def is_gif(s):return bool(re.search(r"\.gif(\?|$)",s,re.I))
def cover(im):return next((i for i in im if not is_gif(i)),im[0] if im else "")
def fmt_phone(wa):
    d=re.sub(r"\D","",wa)
    d="0"+d[3:] if d.startswith("212") else d
    return " ".join(d[i:i+2] for i in range(0,len(d),2))
PLAY='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.500v13l11-6.500z"/></svg>'
WARN='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 8v5M12 16.500v.01M10.300 3.900L2.600 17.200A2 2 0 0 0 4.300 20h15.400a2 2 0 0 0 1.700-2.800L13.700 3.900a2 2 0 0 0-3.400 0z"/></svg>'
def der(rel,n):
    """chemin du dérivé d'une photo JPG : x.jpg -> x-800.jpg (téléphone) ou x-120.jpg (fond flou) ; None si ce n'est pas un JPG"""
    m=re.fullmatch(r"(.+)\.jpe?g",rel or "",re.I)
    return f"{m.group(1)}-{n}.jpg" if m else None
def make_der(rel):
    """crée les dérivés qui manquent : Pillow, sinon « sips » (présent sur tout Mac). Sans aucun des deux on n'en crée pas : la page marche quand même, avec la photo d'origine."""
    src=R/rel if isinstance(rel,str) else None
    if not src or not src.exists() or not der(rel,800):return
    for n in (800,120):
        dst=R/der(rel,n)
        if dst.exists():continue
        q=80 if n>200 else 60
        try:
            from PIL import Image
            im=Image.open(src)
            if max(im.size)<=n:continue
            im=im.convert("RGB");im.thumbnail((n,n),Image.LANCZOS);im.save(dst,"JPEG",quality=q,optimize=True,progressive=n>200);continue
        except ImportError:pass
        except Exception:continue
        if shutil.which("sips"):
            try:subprocess.run(["sips","-Z",str(n),"-s","format","jpeg","-s","formatOptions",str(q),str(src),"--out",str(dst)],capture_output=True,timeout=60)
            except Exception:pass
def jpg_w(p):
    """largeur d'un JPEG lue dans son en-tête (0 si illisible)"""
    try:
        d=p.read_bytes()[:300000];i=2
        while i+9<len(d):
            if d[i]!=0xFF:i+=1;continue
            m=d[i+1]
            if m in(0xC0,0xC1,0xC2):return int.from_bytes(d[i+7:i+9],"big")
            if m==0xFF:i+=1;continue
            if m in(0xD8,0x01) or 0xD0<=m<=0xD7:i+=2;continue
            i+=2+int.from_bytes(d[i+2:i+4],"big")
    except Exception:pass
    return 0
RV=R/"reviews.json";KF=Path.home()/".kaleno-avis-key"   # clé hors du dépôt : jamais publiée
def avis_html(s):
    e=html.escape;L=[r for r in rj(RV,[]) if r.get("slug")==s][::-1]
    items="".join(f'<li><p dir="auto">{e(r["text"])}</p><b dir="auto">{e(r["nom"])}</b></li>' for r in L)
    body=f'<ul class="av-list">{items}</ul>' if L else '<p class="av-none">Soyez le premier à donner votre avis · <span dir="rtl">كن أول من يكتب رأيه</span></p>'
    more=f'<button type="button" class="av-all"{"" if len(L)>3 else " hidden"}>Voir tous les avis ({len(L)}) · <span dir="rtl">عرض كل الآراء</span></button>' if L else ""
    x='<button type="button" class="av-x" aria-label="Masquer les avis / إخفاء الآراء"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>' if L else ""
    return f'''<section class="avis" id="avis"><svg class="av-top" viewBox="0 0 1440 30" preserveAspectRatio="none" aria-hidden="true"><path class="f-cream" d="M0 16C260 -2 560 4 860 18S1260 30 1440 10V30H0Z"/></svg><div class="w"><div class="av-head"><h2>Avis des clients <span class="ar" dir="rtl">آراء الزبائن</span></h2>{x}</div>{body}{more}
<details class="av-w"><summary>Donnez votre avis · <span dir="rtl">اكتب رأيك</span></summary><button type="button" class="av-fx" aria-label="Fermer le formulaire / إغلاق"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button><form id="avf" data-slug="{e(s)}">
<input name="nom" maxlength="40" placeholder="Votre prénom / اسمك" aria-label="Prénom / الاسم" required>
<textarea name="avis" rows="3" maxlength="400" placeholder="Votre avis / اكتب رأيك" aria-label="Votre avis / رأيك" required></textarea>
<input class="av-hp" name="site_web" tabindex="-1" autocomplete="off" aria-hidden="true">
<button class="btn">Envoyer / إرسال</button></form></details><a class="btn av-cta" href="#order">Commander / اطلب الآن</a></div><svg class="wave" viewBox="0 0 1440 64" preserveAspectRatio="none" aria-hidden="true"><path class="f-deep" d="M0 34C260 6 560 14 860 36S1260 52 1440 22V64H0Z"/></svg></section>'''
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
def orders_api(path,b):
    if path=="orders_list":return sheet({"action":"orders"})
    if path=="order_del":return sheet({"action":"order_del","row":int(b["row"]),"tel":str(b["tel"])})
    return sheet({"action":"order_st","row":int(b["row"]),"tel":str(b["tel"]),"st":str(b["st"])})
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
  if(window.KPV)return;   /* aperçu local : aucune statistique */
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
def tplver():
    f=R/"tpl.css";return hashlib.md5(f.read_bytes()).hexdigest()[:8] if f.exists() else "0"
def ver():return hashlib.md5((R/"style.css").read_bytes()+(R/"app.js").read_bytes()).hexdigest()[:8]
def bump_index():
    """index.html est statique : on met à jour ses numéros de version (style.css / app.js) pour vider le cache"""
    f=R/"index.html"
    if not f.exists():return
    t=f.read_text("utf8");n=re.sub(r"((?:style\.css|app\.js)\?v=)[^\"']+",r"\g<1>"+ver(),t)
    wa=re.sub(r"\D","",str(rj(CF,{}).get("whatsapp","")))   # l'accueil est statique : son numéro WhatsApp suit config.json
    if wa:n=re.sub(r"(wa\.me/)\d+",r"\g<1>"+wa,n)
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
SF=Path.home()/".kaleno-stats-since"   # « remise à zéro » des statistiques : local, jamais publié
def stats_since():
    try:return dt.datetime.strptime(SF.read_text("utf8").strip(),"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except Exception:return None
def stats_reset(clear=False):
    if clear:
        if SF.exists():SF.unlink()
        _gc_cache.clear();return {"ok":True,"since":""}
    # GoatCounter compte par heure : on repart de l'heure pleine suivante (les chiffres affichés tombent donc à zéro tout de suite)
    t=(dt.datetime.now(dt.timezone.utc).replace(minute=0,second=0,microsecond=0)+dt.timedelta(hours=1))
    SF.write_text(t.strftime("%Y-%m-%dT%H:%M:%SZ"),"utf8");_gc_cache.clear();return {"ok":True,"since":t.strftime("%Y-%m-%dT%H:%M:%SZ")}
def gc_range(days):
    end=dt.datetime.now(dt.timezone.utc).replace(minute=0,second=0,microsecond=0)+dt.timedelta(hours=1);f="%Y-%m-%dT%H:%M:%SZ"
    a=end-dt.timedelta(days=days);sn=stats_since()
    if sn and sn>a:a=min(sn,end)
    return a.strftime(f),end.strftime(f)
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
            "fetchedAt":dt.datetime.now().strftime("%H:%M"),"since":(stats_since() or dt.datetime(2000,1,1)).strftime("%Y-%m-%dT%H:%M:%SZ") if stats_since() else ""}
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
    if VR.all_out(p):p=dict(p,out=True)   # toutes les options épuisées = produit épuisé
    e=html.escape;S=c["site"].rstrip("/");u="../../";im=p["images"];n=e(p["name_fr"]);a=e(p["name_ar"])
    wa=c["whatsapp"];wad=re.sub(r"\D","",wa);price=p["price"];old=p.get("old_price") or 0
    off=round((1-price/old)*100) if old and old>price else 0
    cv=cover(im);desc=p.get("desc","");tel="+"+re.sub(r"\D","",wa);show=fmt_phone(wa)
    V=ver();tn,tt,td=tpls_of(p);multi=not(tn==tt==td)
    tplcss=f'<link rel="stylesheet" href="{u}tpl.css?v={tplver()}">' if (tn,tt,td)!=(3,3,3) else "";tplcls=f" tpl tpl-{tn}" if tn!=3 else ""
    badge='<span class="badge">PROMO</span>' if off else ""
    # يختار المتصفح التصميم حسب الجهاز قبل رسم الصفحة (اللمس + أصغر ضلع للشاشة، وإلا عرض النافذة)
    devjs=('<script>(function(c,b){function f(){var w=innerWidth,k=window.name.indexOf("kpreview-")===0&&window.name.slice(9),t=matchMedia("(pointer:coarse)").matches,'
           'n=c[k?{s:0,p:0,t:1,d:2}[k]:(t?Math.min(screen.width,screen.height)<600:w<600)?0:(t||w<1024)?1:2];'
           'b.classList.remove("tpl","tpl-1","tpl-2","tpl-4","tpl-5","tpl-6");if(n!=3)b.classList.add("tpl","tpl-"+n)}'
           f'f();addEventListener("resize",f)}})([{tn},{tt},{td}],document.body)</script>') if multi else ""
    GS="(max-width:899px) 100vw,(max-width:1400px) 45vw,640px"   # largeur réelle de la photo : le navigateur choisit 800 px ou l'original
    FS="(max-width:639px) calc(100vw - 48px),380px"
    def ri(x,sizes):
        """(src, srcset) d'une photo : si son dérivé 800 px existe, le téléphone le télécharge (environ 2 fois plus léger) ; l'original reste pour les grands écrans"""
        s=der(x,800)
        if not s or not (R/s).exists():return u+x,""
        w=jpg_w(R/x) or 1200
        return u+s,f' srcset="{u}{s} 800w, {u}{x} {w}w" sizes="{sizes}"'
    def small(x,k=800):
        s=der(x,k);return u+(s if s and (R/s).exists() else x)
    def slide(i,x):
        src,ss=ri(x,GS)
        return (f'<figure class="gal-slide" style="--bg:url({small(x,120)})">'+(badge if i==0 else "")+
          f'<img src="{src}"{ss} data-full="{u}{x}" alt="{n} — photo {i+1}" decoding="async"'+(' fetchpriority="high"' if i==0 else "" if i==1 else ' loading="lazy"')+'></figure>')
    slides="".join(slide(i,x) for i,x in enumerate(im))
    s0,ss0=ri(im[0],GS)
    preload='<link rel="preload" as="image" href="'+s0+'"'+(ss0.replace(" srcset="," imagesrcset=").replace(" sizes="," imagesizes=") if ss0 else "")+' fetchpriority="high">'   # préchargement de la 1re photo (même variante que celle affichée)

    many=len(im)>1
    dots=('<div class="gal-dots">'+"".join(f'<button type="button" aria-label="Photo {i+1}"></button>' for i in range(len(im)))+'</div>') if many else ""
    thumbs=('<div class="gal-thumbs">'+"".join(f'<button type="button" aria-label="Photo {i+1}"><img src="{small(x)}" alt="" loading="lazy"></button>' for i,x in enumerate(im))+'</div>') if many else ""
    nav=('<button type="button" class="gal-nav prev" aria-label="Photo précédente">'+ARROW%"M15 5l-7 7 7 7"+'</button>'
         '<button type="button" class="gal-nav next" aria-label="Photo suivante">'+ARROW%"M9 5l7 7-7 7"+'</button>') if many else ""
    count=f'<span class="gal-count" aria-hidden="true"><b>1</b>/{len(im)}</span>' if many else ""
    gallery=f'<div class="gal" id="gal" dir="ltr" role="region" aria-roledescription="carousel" aria-label="Photos du produit"><div class="gal-track" tabindex="0">{slides}</div>{nav}{count}{dots}{thumbs}</div>'
    chip=lambda ic,ar,fr:f'<li>{ic}<span><b dir="rtl">{ar}</b><small>{fr}</small></span></li>'
    chips='<ul class="tchips">'+chip(CASH,"الدفع عند الاستلام","Paiement à la livraison")+chip(TRUCK,"التوصيل مجاني","Livraison gratuite")+chip(SHIELD,"افحص قبل أن تدفع","Vérifiez avant de payer")+'</ul>'
    wamsg=urllib.parse.quote(f'السلام عليكم، بغيت نستفسر على هاد المنتج: {p["name_fr"]}\n{S}/p/{p["slug"]}/')
    wabtn=(f'<a class="pwa" href="https://wa.me/{wad}?text={wamsg}" target="_blank" rel="noopener" aria-label="WhatsApp — عندك سؤال؟ Une question ?">{WA}'
           '<span><b dir="rtl">عندك سؤال؟ اضغط هنا وتواصل معنا عبر الواتس اب</b><small>Une question ? Cliquez ici et écrivez-nous</small></span></a>')
    oldp=f"<s>{old} DH</s>" if off else ""
    oldpp=f'<span class="pp-o"><s>{old} DH</s><em class="off">-{off}%</em></span>' if off else ""
    fdir=lambda t:"rtl" if re.search(r"[\u0600-\u06ff]",t) else "ltr"
    def fimg(f):
        v=re.sub(r"\.\w+$","",f["img"])+".mp4"   # « x.jpg » + « x.mp4 » côte à côte : la photo sert d'aperçu, la vidéo muette en boucle remplace l'ancien GIF
        alt=e(f["t"])+" — "+n
        if (R/v).exists():return f'<video data-av muted loop playsinline preload="none" poster="{u}{f["img"]}" aria-label="{alt}"><source src="{u}{v}" type="video/mp4"></video>'
        src,ss=ri(f["img"],FS)
        return f'<img loading="lazy" decoding="async" src="{src}"{ss} alt="{alt}">'
    hv=VR.has(p) and not p.get("out")   # options (couleur, taille…) : sans elles, rien ne change dans la page
    vtop=VR.block(p,"top","vars-top") if hv else ""
    vfm=VR.block(p,"opt","vars-fm",required=True) if hv else ""
    vdata=f' data-var="{e(VR.data(p,small))}"' if hv else ""
    vsel='<small id="vsel" hidden></small>' if hv else ""
    sl=p["slug"];vrel=p.get("_v") or f"assets/products/{sl}-video.mp4";vprel=p.get("_vp") or f"assets/products/{sl}-video.jpg";vf=R/vrel   # une vidéo « <slug>-video.mp4 » (+ « <slug>-video.jpg » en aperçu) posée dans assets/products s'affiche seule sous la description
    pvid=""
    if vf.exists():
        po=f' poster="{u}{vprel}"' if (R/vprel).exists() else ""
        pvid=(f'<section class="pvid" aria-label="Vidéo du produit · فيديو المنتج"><div class="sec-h"><span dir="rtl">شاهدها وهي تعمل</span><b aria-hidden="true">{PLAY}</b></div>'
              f'<div class="pvid-fr"><video data-av data-tap muted loop playsinline preload="none"{po} aria-label="{n}"><source src="{u}{vrel}" type="video/mp4"></video>'
              f'<button type="button" class="pvid-b" aria-label="Lire la vidéo / تشغيل الفيديو">{PLAY}</button></div></section>')
    feats="".join(
        (f'<article class="feat"><div class="feat-img">{fimg(f)}</div>' if f.get("img") else '<article class="feat nm">')+
        f'<div dir="{fdir(f["t"])}"><span class="feat-n" aria-hidden="true">{i:02d}</span><h2 dir="auto">{e(f["t"])}</h2><p dir="auto">{e(f["d"])}</p></div></article>' for i,f in enumerate(p.get("features",[]),1))
    nfe=len(p.get("features",[]))
    feats=f'<div class="sec-h"><span dir="rtl">المميزات</span><b>{nfe}</b></div><div class="feats">{feats}</div>' if feats else ""
    ld=json.dumps({"@context":"https://schema.org","@type":"Product","name":p["name_fr"],"brand":{"@type":"Brand","name":"Kaleno"},
        "image":[f"{S}/{i}" for i in im if not is_gif(i)] or [f"{S}/{cv}"],"description":desc,
        "offers":{"@type":"Offer","priceCurrency":"MAD","price":price,"availability":"https://schema.org/InStock","url":f'{S}/p/{p["slug"]}/',"shippingDetails":{"@type":"OfferShippingDetails","shippingRate":{"@type":"MonetaryAmount","value":0,"currency":"MAD"},"shippingDestination":{"@type":"DefinedRegion","addressCountry":"MA"}}}},ensure_ascii=False)
    d155=e(desc[:155])
    wave_top='<svg class="wave" viewBox="0 0 1440 64" preserveAspectRatio="none" aria-hidden="true"><path class="f-deep" d="M0 34C260 6 560 14 860 36S1260 52 1440 22V64H0Z"/></svg>'
    out_html=f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{n} — Kaleno</title><meta name="description" content="{d155}"><meta name="theme-color" content="#172b3d"><link rel="canonical" href="{S}/p/{p["slug"]}/">
<meta property="og:type" content="product"><meta property="og:title" content="{n}"><meta property="og:description" content="{d155}"><meta property="og:url" content="{S}/p/{p["slug"]}/"><meta property="og:image" content="{S}/{cv}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{u}assets/icon.png"><link rel="apple-touch-icon" href="{u}assets/icon.png">{preload}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800&family=Poppins:wght@400;500;600;700;800&display=swap" onload="this.onload=null;this.rel='stylesheet'"><noscript><link href="https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800&family=Poppins:wght@400;500;600;700;800&display=swap" rel="stylesheet"></noscript><link rel="stylesheet" href="{u}style.css?v={V}">
{tplcss}<script type="application/ld+json">{ld}</script></head><body class="has-stk{tplcls}">{devjs}
<header class="top top-p" dir="ltr"><div class="top-in"><a class="top-logo" href="{u}" aria-label="Kaleno — accueil"><img src="{u}assets/logo.svg" alt="Kaleno" width="102" height="30"></a><p class="top-dlv">{TRUCK}<span><b dir="rtl" lang="ar">التوصيل مجاني وسريع بين 24 و 48 ساعة</b><small>Livraison gratuite · 24 h – 48 h</small></span></p></div><span class="ds-road" aria-hidden="true"></span></header>
<main>
<section class="pfold"><div class="pfold-in">{gallery}
<div class="pinfo"><h1>{n}</h1><p class="ar" dir="rtl">{a}</p><div class="pprice"><div class="pp"><b>{price}<small>DH</small></b>{oldpp}</div><a class="btn" id="cta" href="#order"><span>Commander / اطلب الآن</span><i class="btn-go" aria-hidden="true">{ARROW%"M12 5v14M6 13l6 6 6-6"}</i></a></div>{vtop}
{chips}{wabtn}</div></div>
<svg class="pfold-wave" viewBox="0 0 1440 30" preserveAspectRatio="none" aria-hidden="true"><path class="f-cream" d="M0 16C260 -2 560 4 860 18S1260 30 1440 10V30H0Z"/></svg></section>
<section class="pbody"><div class="w"><p class="pdesc" dir="auto">{e(desc)}</p>{pvid}{feats}</div></section>
<section class="order">{wave_top.replace("f-deep","f-deep")}
<form class="fm{' has-var' if hv else ''}" id="of" data-sheet="{e(c.get("sheet",""))}" data-p="{n}" data-price="{price}" data-sku="{e(p.get("sku",""))}" data-wa="{wad}"{vdata}><h2 id="order">Commandez maintenant <span class="ar" dir="rtl">اطلب الآن</span></h2><p class="fm-note"><span>Paiement à la livraison</span><span dir="rtl">الدفع عند الاستلام</span></p>
<div class="fm-sum"><img src="{small(cv)}" alt=""><span>{n}{vsel}<b id="qt">{price} DH</b><small id="qs" hidden></small></span>
{vfm}<div class="qty-row"><span class="qty-l"><span>Quantité ·</span><b dir="rtl">الكمية</b></span><div class="qty" role="group" aria-label="Quantité / الكمية"><button type="button" id="qm" aria-label="Moins / أقل" disabled>{ARROW%"M5 12h14"}</button><output id="qv" aria-live="polite">1</output><button type="button" id="qp" aria-label="Plus / أكثر">{ARROW%"M12 5v14M5 12h14"}</button></div></div></div>
<p class="fm-free dlv-f">{TRUCK}<span><b dir="rtl">توصيل مجاني وسريع بين 24 و 48 ساعة</b><small>Livraison gratuite · 24 h – 48 h</small></span></p>
<input name="nom" autocomplete="name" placeholder="Votre nom complet / اكتب اسمك الكامل" aria-label="Nom complet / الاسم الكامل" required>
<input name="tel" type="tel" inputmode="tel" autocomplete="tel" placeholder="Votre téléphone / اكتب رقم هاتفك" title="Ex : 0612345678 · مثال: 0612345678" aria-label="Téléphone / رقم الهاتف" required>
<input name="ville" autocomplete="address-level2" placeholder="Votre ville / اكتب مدينتك" aria-label="Ville / المدينة" required>
<button class="btn">Commander / اطلب الآن</button>
<div class="fm-warn fm-fail" id="ff" role="alert" hidden>{WARN}<div><p><b>تعذر إرسال طلبك بسبب ضعف الاتصال بالإنترنت.</b> طلبك محفوظ على هاتفك وسنعيد إرساله تلقائياً عند عودة الاتصال، ويمكنك أيضاً إرساله الآن عبر واتساب.</p><small dir="ltr">Connexion instable : votre commande est enregistrée sur votre téléphone et sera renvoyée automatiquement. Vous pouvez aussi l’envoyer par WhatsApp.</small><div class="ff-act"><a class="btn" id="ff-wa" href="https://wa.me/{wad}" target="_blank" rel="noopener">{WA}<span>إرسال الطلب عبر واتساب</span></a><button type="button" class="ff-r" id="ff-r"><span dir="ltr">Réessayer</span> · <span dir="rtl">إعادة المحاولة</span></button></div></div></div>
<p class="fm-help"><span>Une question ?</span> <a href="https://wa.me/{wa}">WhatsApp {show}</a></p></form></section>
{avis_html(p["slug"])}
</main>
{foot(c,u)}
<div class="stk"><div class="stk-p"><b>{price} DH</b>{oldp}</div><a class="btn" href="#order">Commander / اطلب الآن</a></div>
<script src="{u}app.js?v={V}"></script></body></html>'''
    return soldout(out_html,wad) if p.get("out") else out_html
def soldout(h,wad):
    """produit épuisé : le formulaire devient un avis, boutons gris, badge « نافد » (les autres pages ne changent pas)"""
    sh=re.search(r'<form class="fm" id="of" data-sheet="([^"]*)"',h);sh=sh.group(1) if sh else ""
    note=(f'<div class="fm fm-out" data-sheet="{sh}"><h2 id="order">Rupture de stock <span class="ar" dir="rtl">نفد من المخزون</span></h2>'
          f'<p dir="rtl">هذا المنتج غير متوفر حالياً. راسلنا على واتساب لنخبرك عند عودته.</p><p>Produit momentanément indisponible.</p>'
          f'<a class="btn" href="https://wa.me/{wad}">WhatsApp</a></div>')
    h=re.sub(r'<form class="fm" id="of".*?</form>',lambda m:note,h,count=1,flags=re.S)
    h=re.sub(r'(<figure class="gal-slide"[^>]*>)(?:<span class="badge">PROMO</span>)?',lambda m:m.group(1)+'<span class="badge out">نافد</span>',h,count=1)
    h=h.replace('<span>Commander / اطلب الآن</span>','<span>Épuisé / نافد حالياً</span>').replace('>Commander / اطلب الآن</a>','>Épuisé / نافد حالياً</a>')
    h=h.replace('class="btn" id="cta"','class="btn btn-out" id="cta"').replace('class="btn av-cta"','class="btn av-cta btn-out"').replace('<div class="stk">','<div class="stk is-out">')
    return h.replace("https://schema.org/InStock","https://schema.org/OutOfStock")
HRS_AR=f'<br><span class="mx-hrs">{CLOCK_S}<span>التأكيد من 10 صباحاً إلى 7 مساءً</span></span>'
def merci(c):
    e=html.escape;V=ver();wa=c["whatsapp"];show=fmt_phone(wa)
    steps="".join(f'<li><div><h2>{t}</h2><p>{d}</p><small dir="ltr">{fr}</small></div></li>' for t,d,fr in(
      ("سنتصل بك لتأكيد الطلبية","سيتم التواصل معك على الرقم الذي أدخلته، فأبقِ هاتفك قريباً منك."+HRS_AR,"Nous vous contactons pour confirmer votre commande (de 10 h à 19 h)."),
      ("استلم طلبيتك","بعد التأكيد نرسلها إليك بتوصيل مجاني وسريع خلال 24 إلى 48 ساعة. المرجو أن تكون متواجداً لاستلامها.","Après confirmation, livraison gratuite sous 24–48 h : merci de la réceptionner."),
      ("افحصها ثم ادفع","يمكنك فحص المنتج قبل أن تدفع، والدفع يكون عند الاستلام.","Vérifiez le produit avant de payer à la livraison.")))
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex">
<title>Merci — Kaleno</title><meta name="theme-color" content="#172b3d"><link rel="icon" href="../assets/icon.png">
<link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800&family=Poppins:wght@400;500;600;700;800&display=swap" onload="this.onload=null;this.rel='stylesheet'"><noscript><link href="https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800&family=Poppins:wght@400;500;600;700;800&display=swap" rel="stylesheet"></noscript><link rel="stylesheet" href="../style.css?v={V}"></head><body>
<header class="top"><div class="top-in"><a href="../" aria-label="Kaleno"><img src="../assets/logo.svg" alt="Kaleno" width="102" height="30"></a></div></header>
<main><section class="mx-hero"><svg class="mx-ok" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12.5l5 5L20 6.5"/></svg>
<h1 id="mx-h" dir="rtl">شكراً لك! توصلنا بطلبك</h1><p id="mx-s">Merci ! Votre commande est bien reçue.</p>
<p class="mx-sum" id="mx-sum" hidden><span id="mx-p"></span><span dir="rtl">رقم هاتفك: <b dir="ltr" id="mx-tel"></b></span><span dir="rtl" id="mx-idw" hidden>رقم طلبك: <b dir="ltr" id="mx-id"></b></span></p>
<svg class="pfold-wave" viewBox="0 0 1440 30" preserveAspectRatio="none" aria-hidden="true"><path class="f-cream" d="M0 16C260 -2 560 4 860 18S1260 30 1440 10V30H0Z"/></svg></section>
<div class="mx"><div class="mx-late" id="mx-late" role="status" hidden>{MOON}<div><b></b><small></small></div></div><ol dir="rtl">{steps}</ol>
<section class="mx-more" id="mx-more" aria-label="Autres produits" hidden><h2><span>Vous aimerez aussi</span> <span dir="rtl">قد يعجبك أيضاً</span></h2><div class="grid" id="mx-grid"></div></section>
<a class="btn" href="../">Boutique / العودة إلى المتجر</a>
<p class="fm-help mx-help"><span>Une question ?</span><span dir="rtl">عندك استفسار؟</span> <a href="https://wa.me/{wa}">WhatsApp {show}</a></p></div>
<svg class="wave" viewBox="0 0 1440 64" preserveAspectRatio="none" aria-hidden="true"><path class="f-deep" d="M0 34C260 6 560 14 860 36S1260 52 1440 22V64H0Z"/></svg></main>
{foot(c,"../")}
<script src="../app.js?v={V}"></script></body></html>'''
def catlist(P):
    """la liste des catégories de l'accueil suit categories.json (les nouvelles n'apparaissent qu'avec un produit publié)"""
    f=R/"index.html"
    if not f.exists():return
    used={p.get("category") for p in P};q=lambda x:html.escape(str(x),quote=False)
    def li(k):
        ic=(f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{k["icon"]}"/></svg>' if k.get("icon") else
            f'<span aria-hidden="true" style="flex:none;width:38px;height:38px;display:grid;place-items:center;border-radius:13px;background:rgba(255,138,92,.18);font-size:18px">{q(k.get("emoji",""))}</span>')
        return (f'   <li role="presentation"><button class="cat-opt" type="button" role="option" data-c="{k["key"]}" aria-selected="false">{ic}'
                f'<span class="nm">{q(k["fr"])}<small dir="rtl">{q(k["ar"])}</small></span><span class="n"></span></button></li>')
    L="\n".join(li(k) for k in IM.cats() if k.get("always") or k["key"] in used)
    t=f.read_text("utf8")
    n=re.sub(r'(<ul class="cat-list" id="catlist"[^>]*>\n[^\n]*data-c="all"[^\n]*\n).*?(\n[ \t]*</ul>)',lambda m:m.group(1)+L+m.group(2),t,count=1,flags=re.S)
    if n!=t:f.write_text(n,"utf8")
def rebuild():
    c,P=rj(CF,{}),IM.products();apply_tracking(c);catlist(P);bump_index();(R/"p").mkdir(exist_ok=True);keep={p["slug"] for p in P}
    if not (R/"categories.json").exists():wj(R/"categories.json",IM.cats())
    for p in P:
        for i in list(p.get("images",[]))+[f.get("img") for f in p.get("features",[])]:make_der(i)
    for d in (R/"p").iterdir():
        if d.is_dir() and d.name not in keep:shutil.rmtree(d)
    for p in P:
        (R/"p"/p["slug"]).mkdir(exist_ok=True);(R/"p"/p["slug"]/"index.html").write_text(page(p,c),"utf8")
    (R/"merci").mkdir(exist_ok=True);(R/"merci"/"index.html").write_text(merci(c),"utf8")
    S=c["site"].rstrip("/");t=dt.date.today().isoformat()
    urls=[(S+"/",t)]+[(f'{S}/p/{p["slug"]}/',p.get("updated",t)) for p in P]
    (R/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"".join(f"  <url>\n    <loc>{l}</loc>\n    <lastmod>{m}</lastmod>\n  </url>\n" for l,m in urls)+"</urlset>\n","utf8")
    (R/"robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {S}/sitemap.xml\n")
def store(s,i,base="assets/products/"):
    """data-URL -> fichier assets/products/ (chemin relatif) · chemin déjà publié conservé · sinon None"""
    m=re.match(r"data:image/(jpeg|png|webp|gif);base64,(.+)$",i or "",re.S) if isinstance(i,str) else None
    if m:
        raw=base64.b64decode(m.group(2))
        if m.group(1)=="gif" and raw[:3]!=b"GIF":return None
        rel=f"{base}{s}-{hashlib.sha1(raw).hexdigest()[:10]}.{'jpg' if m.group(1)=='jpeg' else m.group(1)}"
        (R/base).mkdir(parents=True,exist_ok=True);(R/rel).write_bytes(raw);make_der(rel);return rel
    return i if isinstance(i,str) and re.fullmatch(r"assets/products/(?:_draft/)?[\w.\-]+",i) and (R/i).exists() else None
def ffbin():
    """ffmpeg : dans le PATH, sinon fourni par le paquet Python « imageio-ffmpeg » (pip install imageio-ffmpeg : marche aussi sur les Mac Intel sans Homebrew), sinon un fichier « ffmpeg » posé à côté de admin.py"""
    f=shutil.which("ffmpeg")
    if f:return f
    try:
        import imageio_ffmpeg;f=imageio_ffmpeg.get_ffmpeg_exe()
        if f and Path(f).exists():return f
    except Exception:pass
    for c in (R/"ffmpeg",R/"ffmpeg.exe"):
        if c.exists():return str(c)
    return None
VID_RE=re.compile(r"data:(?:video/[\w.+\-]+|application/octet-stream);base64,(.+)$",re.S)
def vid_raw(v):
    """data-URL vidéo -> octets (ou None)"""
    m=VID_RE.match(v) if isinstance(v,str) else None
    return base64.b64decode(m.group(1)) if m else None
def transcode(raw,out,maxd=720):
    """réduit n'importe quelle vidéo à un MP4 léger pour le web : H.264, muet (elles tournent en boucle sans son),
    720 px max, 30 i/s, démarrage rapide (faststart), 30 s max. Vise ≤ 1,5 Mo : sinon deuxième passe plus compacte."""
    ff=ffbin();out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    if not ff:
        if raw[4:8]==b"ftyp" and len(raw)<=3_000_000:out.write_bytes(raw);return   # déjà un petit MP4 : gardé tel quel
        raise ValueError("ffmpeg n'est pas installé sur ton ordinateur : il sert à alléger la vidéo. Installe-le : écris dans Terminal  pip3 install imageio-ffmpeg  (ou, sur Mac avec Apple Silicon : brew install ffmpeg), puis relance admin.py et réessaie.")
    tmp=out.with_suffix(".src");tmp.write_bytes(raw)
    try:
        for crf,md in ((28,maxd),(32,min(maxd,540)),(36,min(maxd,432))):
            r=subprocess.run([ff,"-y","-v","error","-i",str(tmp),"-t","30","-an","-vf",f"scale={md}:{md}:force_original_aspect_ratio=decrease:force_divisible_by=2,fps=30",
                "-c:v","libx264","-preset","slow","-crf",str(crf),"-profile:v","main","-pix_fmt","yuv420p","-movflags","+faststart",str(out)],capture_output=True,timeout=600)
            if r.returncode or not out.exists():raise ValueError("Impossible de lire cette vidéo (format non pris en charge). Essaie un MP4 ou MOV.")
            if out.stat().st_size<=1_500_000:break
    finally:
        tmp.unlink(missing_ok=True)
def poster(mp4,jpg):
    """image d'aperçu = une image de la vidéo"""
    ff=ffbin()
    if not ff:return False
    r=subprocess.run([ff,"-y","-v","error","-ss","0.4","-i",str(mp4),"-frames:v","1","-q:v","3",str(jpg)],capture_output=True,timeout=120)
    if r.returncode or not Path(jpg).exists():   # vidéo plus courte que 0,4 s
        r=subprocess.run([ff,"-y","-v","error","-i",str(mp4),"-frames:v","1","-q:v","3",str(jpg)],capture_output=True,timeout=120)
    return Path(jpg).exists()
def vsave(raw,sub=None):
    """vidéo envoyée -> (chemin mp4, chemin jpg d'aperçu) dans assets/products/<sub>, nommés d'après son contenu (même vidéo = même fichier)"""
    h=hashlib.sha1(raw).hexdigest()[:12];d=R/"assets"/"products"/(sub or "");base=f"assets/products/{(sub+'/') if sub else ''}v-{h}"
    if not (R/(base+".mp4")).exists():transcode(raw,R/(base+".mp4"))
    if not (R/(base+".jpg")).exists():poster(R/(base+".mp4"),R/(base+".jpg"))
    return base+".mp4",base+".jpg"
def vdel(*rels):
    for r in rels:
        if r:
            try:(R/r).unlink()
            except Exception:pass

def clean_assets():
    """supprime les fichiers de assets/products/ que plus aucun produit n'utilise (GIF lourds inclus)"""
    try:P=json.loads(PJ.read_text("utf8"))
    except Exception:return   # products.json illisible : on ne supprime rien
    used={i for p in P for i in p.get("images",[])+[f.get("img") for f in p.get("features",[])]}
    keep=set(used)   # + dérivés 800/120 px des photos utilisées + vidéo « même nom en .mp4 » d'une photo de fonctionnalité
    for i in used:
        if isinstance(i,str):keep.update(x for x in (der(i,800),der(i,120),re.sub(r"\.\w+$","",i)+".mp4") if x)
    vids=tuple(f'{p["slug"]}-video.' for p in P)   # vidéo de la fiche produit : « <slug>-video.mp4 » et son aperçu « .jpg »
    for f in (R/"assets"/"products").glob("*"):
        if f.is_file() and f"assets/products/{f.name}" not in keep and not f.name.startswith(vids):f.unlink()
def save(b):
    P,D=IM.products(),IM.drafts();old=next((p for p in P+D if p["slug"]==b.get("slug")),None);s=old["slug"] if old else slug(b["name_fr"])
    while not old and any(p["slug"]==s for p in P+D):s+="-2"
    isd=any(p["slug"]==s for p in D);base=IM.DRAFT if isd else "assets/products/"   # un brouillon reste dans _draft (hors git)
    stored=[store(s,i,base) for i in b["images"]];out=[x for x in stored if x]
    if "options" in b:
        try:opts,vrs=VR.clean(b.get("options"),b.get("variants"),stored,out)
        except ValueError as x:return {"ok":False,"err":str(x)}
    else:opts,vrs=(old or {}).get("options"),(old or {}).get("variants")
    feats=[]
    for f in b.get("features",[]):
        t,d=str(f.get("t","")).strip(),str(f.get("d","")).strip()
        if not t and not d:continue
        g={"t":t,"d":d};im=store(s,f.get("img"),base);vd=f.get("vid")
        if isinstance(vd,str) and vd.startswith("data:"):   # nouvelle vidéo pour cette fonctionnalité
            raw=vid_raw(vd)
            if raw is None:return {"ok":False,"err":"ملف الفيديو غير صالح."}
            try:m,j=vsave(raw,"_preview")
            except ValueError as x:return {"ok":False,"err":str(x)}
            if not im:
                if not (R/j).exists():return {"ok":False,"err":"أضف صورة لهذه الميزة (تعذر استخراج صورة من الفيديو)."}
                im=f"{base}{s}-{Path(j).stem}.jpg";shutil.copyfile(R/j,R/im);make_der(im)
            shutil.copyfile(R/m,R/(re.sub(r"\.\w+$","",im)+".mp4"))
        elif isinstance(vd,str) and im and re.fullmatch(r"assets/products/(?:_draft/)?[\w.\-]+\.mp4",vd) and (R/vd).exists():   # vidéo déjà publiée : elle suit la photo
            tg=re.sub(r"\.\w+$","",im)+".mp4"
            if tg!=vd:shutil.copyfile(R/vd,R/tg)
        elif vd=="" and im:vdel(re.sub(r"\.\w+$","",im)+".mp4")   # vidéo retirée
        if im:g["img"]=im
        feats.append(g)
    p={"slug":s,"name_fr":b["name_fr"].strip(),"name_ar":b["name_ar"].strip(),"price":b["price"],"old_price":b.get("old_price",0),"images":out,"features":feats,"desc":b.get("desc","").strip(),"sku":str(b.get("sku","")).strip()[:40],"category":b.get("category") if b.get("category") in cat_keys() else "gadgets","tpl":tpl_of(b.get("tpl",old.get("tpl",3) if old else 3)),"updated":dt.date.today().isoformat()}
    for k in ("tpl_t","tpl_d"):p[k]=tpl_of(b.get(k,(old or {}).get(k,p["tpl"])))
    if b.get("out",(old or {}).get("out")):p["out"]=True
    if opts and vrs:p["options"],p["variants"]=opts,vrs
    if not p["name_fr"] or (not isd and (not p["price"] or not out)):return {"ok":False,"err":"Nom, prix et au moins 1 photo dans le carrousel sont obligatoires."}
    vd=b.get("video")
    if isinstance(vd,str) and vd.startswith("data:"):   # vidéo du produit : allégée, puis « <slug>-video.mp4 » (+ aperçu .jpg)
        raw=vid_raw(vd)
        if raw is None:return {"ok":False,"err":"ملف الفيديو غير صالح."}
        try:m,j=vsave(raw,"_preview")
        except ValueError as x:return {"ok":False,"err":str(x)}
        shutil.copyfile(R/m,R/f"{base}{s}-video.mp4")
        if (R/j).exists():shutil.copyfile(R/j,R/f"{base}{s}-video.jpg")
    elif vd=="":vdel(f"{base}{s}-video.mp4",f"{base}{s}-video.jpg")
    V=IM.priv();cost=IM.num(b.get("cost"))
    if s in V or cost:
        v=V.setdefault(s,{"sku":p["sku"],"aliases":[x for x in [IM.sku_ok(p["sku"])] if x]})
        if "cost" in b:v["cost"]=IM.nice(cost)
        IM.ensure_ignore();IM.write(IM.PV()/"shipeh.json",V)
    if isd:IM.write(IM.PV()/"drafts.json",[p if x["slug"]==s else x for x in D]);IM.clean_drafts();return {"ok":True,"slug":s,"draft":True}
    wj(PJ,[p if x["slug"]==s else x for x in P] if old else P+[p]);clean_assets();rebuild();return {"ok":True,"slug":s}
DRAFTS={}
def pstore(i):
    """aperçu : data-URL -> assets/products/_preview/ (dossier ignoré par git) · chemin déjà publié conservé · sinon None"""
    m=re.match(r"data:image/(jpeg|png|webp|gif);base64,(.+)$",i or "",re.S) if isinstance(i,str) else None
    if m:
        raw=base64.b64decode(m.group(2));ext="jpg" if m.group(1)=="jpeg" else m.group(1)
        if ext=="gif" and raw[:3]!=b"GIF":return None
        d=R/"assets"/"products"/"_preview";d.mkdir(parents=True,exist_ok=True)
        rel=f"assets/products/_preview/{hashlib.sha1(raw).hexdigest()[:12]}.{ext}";(R/rel).write_bytes(raw);return rel
    return i if isinstance(i,str) and re.fullmatch(r"assets/products/[\w.\-/]+",i) and (R/i).exists() else None
def draft(b):
    """garde en mémoire le produit en cours de saisie (rien n'est enregistré) pour l'aperçu des modèles"""
    stored=[pstore(i) for i in b.get("images",[])];out=[x for x in stored if x] or ["assets/cover.png"]
    feats=[]
    for f in b.get("features",[]):
        t,d=str(f.get("t","")).strip(),str(f.get("d","")).strip()
        if not t and not d:continue
        g={"t":t,"d":d};im=pstore(f.get("img"));vd=f.get("vid");m=j=None
        try:
            raw=vid_raw(vd)
            if raw is not None:m,j=vsave(raw,"_preview")
            elif isinstance(vd,str) and re.fullmatch(r"assets/products/(?:_draft/)?[\w.\-]+\.mp4",vd) and (R/vd).exists():m=vd
        except ValueError as x:return {"ok":False,"err":str(x)}
        if m:   # la vidéo est copiée à côté d'une copie de la photo, dans _preview : rien n'est écrit près des vrais fichiers
            src=im if im and not is_gif(im) else (j if j and (R/j).exists() else None)
            if src:
                nb=f"assets/products/_preview/f-{hashlib.sha1((m+src).encode()).hexdigest()[:12]}";ext=Path(src).suffix
                shutil.copyfile(R/src,R/(nb+ext));shutil.copyfile(R/m,R/(nb+".mp4"));im=nb+ext
        if im:g["img"]=im
        feats.append(g)
    try:price=float(b.get("price") or 0) or 199;price=int(price) if price==int(price) else price
    except Exception:price=199
    try:old=float(b.get("old_price") or 0);old=int(old) if old==int(old) else old
    except Exception:old=0
    pv={};vd=b.get("video")
    try:
        raw=vid_raw(vd)
        if raw is not None:m,j=vsave(raw,"_preview");pv={"_v":m,"_vp":j}
        elif isinstance(vd,str) and re.fullmatch(r"assets/products/(?:_draft/)?[\w.\-]+\.mp4",vd) and (R/vd).exists():pv={"_v":vd,"_vp":vd[:-4]+".jpg"}
    except ValueError as x:return {"ok":False,"err":str(x)}
    p={**pv,"slug":"_pv","sku":"","name_fr":(b.get("name_fr") or "").strip() or "Nom du produit","name_ar":(b.get("name_ar") or "").strip() or "اسم المنتج","price":price,"old_price":old,"images":out,"features":feats,"desc":(b.get("desc") or "").strip() or "وصف المنتج يظهر هنا.","category":"gadgets","tpl":3}
    try:opts,vrs=VR.clean(b.get("options"),b.get("variants"),stored,out)
    except ValueError:opts=vrs=[]   # saisie incomplète : l'aperçu s'affiche sans les options
    if opts:p["options"],p["variants"]=opts,vrs
    did=secrets.token_hex(6);DRAFTS.clear();DRAFTS[did]=p;return {"ok":True,"id":did}
def preview_html(did,t):
    p=DRAFTS.get(did)
    if not p:return None
    c=dict(rj(CF,{}));c["sheet"]=""   # l'aperçu n'envoie jamais de commande
    h=page(dict(p,tpl=tpl_of(t),tpl_t=tpl_of(t),tpl_d=tpl_of(t)),c)
    return h.replace("app.js?v=","app.js?pv=1&v=")

def git(*a):
    r=subprocess.run(["git",*a],cwd=R,capture_output=True,text=True);return r.returncode,(r.stdout+r.stderr).strip()
def publish():
    IM.ensure_ignore();git("add","-A")
    _,names=git("diff","--cached","--name-only","--diff-filter=d")
    if any(n.startswith(IM.IGNORE) for n in names.split("\n")):   # garde-fou : rien de privé ne part en ligne
        git("reset","-q");return {"ok":False,"log":"تحبس النشر: كاين ملف خاص (مسودة أو .private) غادي يتنشر. صيفط هاد الرسالة للمساعد."}
    rc,_=git("diff","--cached","--quiet");log=[]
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
def thumb(p):
    c=cover(p.get("images",[]));t=der(c,120)
    return t if t and (R/t).exists() else c
def pview(p,base="assets/products/"):
    """produit + champs calculés pour l'éditeur : vidéo du produit et vidéo de chaque fonctionnalité (fichiers .mp4 présents)"""
    q=dict(p);q["thumb"]=thumb(p);v=f'{base}{p["slug"]}-video.mp4';q["video"]=v if (R/v).exists() else ""
    fs=[]
    for f in p.get("features",[]):
        m=re.sub(r"\.\w+$","",f["img"])+".mp4" if f.get("img") else "";fs.append(dict(f,vid=m if m and (R/m).exists() else ""))
    q["features"]=fs;return q
def api(path,b):
    try:
        if path=="imp_status":return dict(IM.JOB,ok=True)
        with IM.LOCK:return _api(path,b)
    except IM.StoreError as e:return {"ok":False,"err":str(e)}
    except Exception as e:
        import traceback;traceback.print_exc();return {"ok":False,"err":"وقع خطأ: "+str(e)[:200]}
def _api(path,b):
    if path=="imp_analyze":return IM.analyze()
    if path=="imp_run":return IM.start(b.get("mode"),b.get("mult"))
    if path=="imp_undo":return IM.undo(str(b["id"]))
    if path=="imp_clear":return IM.clear_session()
    if path=="bulk":return IM.bulk(str(b["action"]),b["slugs"],b.get("arg"))
    if path=="cats_save":return IM.save_cats(b["cats"])
    if path=="state":return {"products":[pview(p) for p in IM.products()],"drafts":[pview(p,IM.DRAFT) for p in IM.drafts()],"priv":IM.priv(),"cats":IM.cats(),"imp":IM.settings(),"batches":[x for x in IM.batches() if not x["undone"]][-10:],"config":rj(CF,{}),"avis":rj(RV,[]),"hasToken":bool(gc_token()),"hasKey":KF.exists(),"since":(stats_since().strftime("%Y-%m-%dT%H:%M:%SZ") if stats_since() else "")}
    if path in("gc_stats","gc_test","gc_token"):return gc_api(path if path!="gc_stats" else "gc_stats",b or {})
    if path.startswith("avis_"):return avis_api(path,b)
    if path in("orders_list","order_st","order_del"):return orders_api(path,b or {})
    if path=="stats_reset":return stats_reset(bool((b or {}).get("clear")))
    if path=="save":return save(b)
    if path=="draft":return draft(b or {})
    if path=="delete":return IM.bulk("delete",[b["slug"]])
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
        if any(x.startswith(".") for x in p.split("/")):return s.send(404,"404","text/plain")   # .private et .git ne sont jamais servis
        m=re.fullmatch(r"/p/([\w\-]+)/?(?:index\.html)?",p)
        if m and not (R/"p"/m.group(1)/"index.html").exists():   # brouillon : page rendue à la volée, rien n'est écrit
            d=next((x for x in rj(IM.PV()/"drafts.json",[]) if x["slug"]==m.group(1)),None)
            if d:
                v=f'{IM.DRAFT}{d["slug"]}-video.mp4';extra={"_v":v,"_vp":v[:-3]+"jpg"}
                d=dict(d,images=d.get("images") or ["assets/cover.png"],**extra)
                return s.send(200,page(d,dict(rj(CF,{}),sheet="preview")),"text/html;charset=utf-8")
        if p=="/app.js" and "pv=1" in s.path:   # aperçu : sans Pixel ni statistiques
            js=(R/"app.js").read_text("utf8");k=js.find("/* ───────── Meta Pixel");return s.send(200,js[:k] if k>0 else js,"text/javascript")
        if p=="/p/_pv/" or p=="/p/_pv":
            from urllib.parse import parse_qs,urlparse
            q=parse_qs(urlparse(s.path).query);h=preview_html((q.get("d") or [""])[0],(q.get("t") or ["3"])[0])
            return s.send(200 if h else 404,h or "Aperçu expiré","text/html;charset=utf-8")
        if p=="/admin":return s.send(200,(R/"admin_ui.html").read_text("utf8").replace("@@T@@",TOKEN),"text/html;charset=utf-8")
        if p.startswith("/api/"):
            if s.headers.get("X-Token")!=TOKEN:return s.send(403,"no","text/plain")
            return s.send(200,json.dumps(api(p[5:],None)),"application/json")
        f=(R/(p.lstrip("/") or "index.html"));f=f/"index.html" if f.is_dir() else f
        if f.resolve().is_relative_to(R) and f.suffix in(".html",".css",".js",".json",".png",".jpg",".webp",".gif",".svg",".woff2",".xml",".mp3",".wav",".mp4") and f.exists():
            if f.suffix==".mp4":   # vidéos : requêtes « Range » (nécessaires à Safari et au défilement dans la vidéo)
                d=f.read_bytes();n=len(d);rg=re.match(r"bytes=(\d*)-(\d*)",s.headers.get("Range",""))
                a,z=(int(rg.group(1) or 0),int(rg.group(2)) if rg.group(2) else n-1) if rg else (0,n-1);z=min(z,n-1)
                s.send_response(206 if rg else 200);s.send_header("Content-Type","video/mp4");s.send_header("Accept-Ranges","bytes");s.send_header("Content-Length",str(z-a+1))
                if rg:s.send_header("Content-Range",f"bytes {a}-{z}/{n}")
                s.end_headers();s.wfile.write(d[a:z+1]);return
            return s.send(200,f.read_bytes(),{"html":"text/html;charset=utf-8","css":"text/css","js":"text/javascript","json":"application/json","xml":"text/xml","svg":"image/svg+xml","jpg":"image/jpeg","woff2":"font/woff2","mp3":"audio/mpeg","wav":"audio/wav"}.get(f.suffix[1:],"image/"+f.suffix[1:]))
        s.send(404,"404","text/plain")
    def do_POST(s):
        if not s.ok() or s.headers.get("X-Token")!=TOKEN:return s.send(403,"no","text/plain")
        n=int(s.headers.get("Content-Length",0))
        if s.path.startswith("/api/imp_upload?"):   # fichier brut, écrit sur disque par morceaux
            name=urllib.parse.parse_qs(urllib.parse.urlparse(s.path).query).get("name",["?"])[0]
            try:r=IM.upload(name,s.rfile,n)
            except IM.StoreError as e:r={"ok":False,"err":str(e)}
            except Exception as e:r={"ok":False,"err":f"{name}: {str(e)[:160]}"}
            return s.send(200,json.dumps(r),"application/json")
        b=json.loads(s.rfile.read(n) or "{}");s.send(200,json.dumps(api(s.path[5:],b)),"application/json")
if __name__=="__main__":
    try:IM.ensure_ignore();rebuild()
    except IM.StoreError as e:raise SystemExit(str(e))
    print("Admin: http://127.0.0.1:8766/admin   |   Aperçu du site: http://127.0.0.1:8766/")
    ThreadingHTTPServer(("127.0.0.1",8766),H).serve_forever()
