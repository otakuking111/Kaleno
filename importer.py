"""Kaleno : import en masse Shipeh, brouillons, données privées, catégories, actions groupées.
Tout ce qui est privé vit dans .private/ (ignoré par git). Aucun appel réseau, aucune IA."""
import csv,datetime as dt,hashlib,html,io,json,math,os,re,shutil,subprocess,threading,time,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import variants as VR

LOCK=threading.RLock()
FEE=51                       # prélèvement de la société
PROD="assets/products/";DRAFT=PROD+"_draft/"
IGNORE=(".private/","assets/products/_draft/","assets/products/_preview/")
IMG_EXT=(".jpg",".jpeg",".png",".webp")
R=A=None                     # dossier du site, module admin (injectés par setup)

class StoreError(Exception):pass

def setup(root,admin):
    global R,A
    R=Path(root);A=admin

def PV():return R/".private"
def SES():return PV()/"session"

def ensure_ignore():
    """à faire AVANT tout écrit privé : publish() fait « git add -A »"""
    f=R/".gitignore";t=f.read_text("utf8") if f.exists() else ""
    miss=[x for x in IGNORE if x not in t.split("\n")]
    if miss:f.write_text(t.rstrip("\n")+"\n"+"\n".join(miss)+"\n","utf8")
    PV().mkdir(exist_ok=True)

def strict(p,default):
    """lecture sûre : un fichier abîmé arrête tout au lieu d'être écrasé par une liste vide"""
    if not p.exists():return default
    try:d=json.loads(p.read_text("utf8"))
    except Exception:raise StoreError(f"الملف {p.name} تالف — ما غاديش نبدلو والو. استرجعو من .private/backups ثم عاود.")
    if type(d)!=type(default):raise StoreError(f"الملف {p.name} ماشي بالشكل المنتظر.")
    return d

def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+".tmp")
    tmp.write_text(json.dumps(d,ensure_ascii=False,indent=1),"utf8")
    json.loads(tmp.read_text("utf8"));os.replace(tmp,p)

def products():return strict(R/"products.json",[])
def drafts():return strict(PV()/"drafts.json",[])
def priv():return strict(PV()/"shipeh.json",{})
def batches():return strict(PV()/"batches.json",[])
def settings():return {"mult":2.5,"mode":"skip",**strict(PV()/"settings.json",{})}

def backup(label):
    d=PV()/"backups"/(dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")+"-"+label);d.mkdir(parents=True,exist_ok=True)
    for f in(R/"products.json",R/"categories.json",PV()/"drafts.json",PV()/"shipeh.json",PV()/"batches.json"):
        if f.exists():shutil.copy2(f,d/f.name)
    old=sorted((PV()/"backups").iterdir())[:-40]
    for x in old:shutil.rmtree(x,ignore_errors=True)

# ───────── catégories (source unique : categories.json) ─────────
BASE=[{"key":"gadgets","fr":"Gadgets","ar":"أدوات ذكية","emoji":"🔌","icon":"M13 3L5 14h6l-1 7 8-11h-6z","always":True},
 {"key":"cosmetique","fr":"Cosmétique","ar":"مستحضرات التجميل","emoji":"💄","icon":"M9 11V5l6-2v8M8 11h8v10H8z","always":True},
 {"key":"complements","fr":"Compléments alimentaires","ar":"مكملات غذائية","emoji":"💊","icon":"M5 13l8-8a4.2 4.2 0 016 6l-8 8a4.2 4.2 0 01-6-6zM9 9l6 6","always":True},
 {"key":"bien-etre","fr":"Bien-être","ar":"الصحة والراحة","emoji":"🧘","icon":"M5 19C4 9 11 4 20 4c0 10-6 16-15 15zM5 19l8-8","always":True}]
NEWCATS={"maison":("Maison & Cuisine","المنزل والمطبخ","🏠"),"bricolage":("Bricolage & Outils","أدوات وإصلاح","🛠️"),
 "sport":("Sport & Fitness","الرياضة","🏋️"),"bebe":("Bébé & Enfants","الأطفال والرضّع","🧸"),"auto":("Auto","السيارة","🚗"),
 "loisirs":("Loisirs & Accessoires","هوايات وإكسسوارات","🎯"),"divers":("Divers","غير مصنف","📦")}
CATMAP={"healthwellness":"bien-etre","beautypersonalcare":"cosmetique","electronicsgadgets":"gadgets","homekitchen":"maison",
 "gardenoutdoor":"maison","toolsdiy":"bricolage","sportsfitness":"sport","babykids":"bebe","automotive":"auto","pets":"loisirs",
 "entertainment":"loisirs","officeproductivity":"loisirs","fashionaccessories":"loisirs","":"divers"}

def cats():
    L=strict(R/"categories.json",[])
    return L or [dict(c) for c in BASE]

def save_cats(L):
    out=[];seen=set()
    old={c["key"]:c for c in cats()}
    for c in L:
        fr,ar=str(c.get("fr","")).strip()[:40],str(c.get("ar","")).strip()[:40]
        if not fr or not ar:raise StoreError("كل تصنيف خاصو سمية بالعربية وبالفرنسية.")
        k=c.get("key") if c.get("key") in old else A.slug(fr)
        while k in seen or k=="all":k+="-2"
        seen.add(k);o=dict(old.get(k,{}),key=k,fr=fr,ar=ar,emoji=str(c.get("emoji") or "🏷️").strip()[:8]);out.append(o)
    used={p.get("category") for p in products()+drafts()}
    if used-seen:raise StoreError("ما يمكنش تمسح تصنيف فيه منتجات.")
    backup("categories");write(R/"categories.json",out);A.rebuild();return {"ok":True,"cats":out}

def cat_for(name):
    n=re.sub(r"[^a-z]","",str(name or "").lower().replace(" and ",""))
    if not str(name or "").strip():return "divers"
    if n in CATMAP and n:return CATMAP[n]
    for c in cats():
        if name.strip().lower() in(c["key"],c["fr"].lower(),c["ar"]):return c["key"]
    return A.slug(name) if A.slug(name)!="produit" else "divers"

def add_cat(L,key,name):
    if any(c["key"]==key for c in L):return False
    fr,ar,em=NEWCATS.get(key,(name,name,"🏷️"));L.append({"key":key,"fr":fr,"ar":ar,"emoji":em});return True

# ───────── lecture tolérante des sources ─────────
def first(d,*keys):
    for k in keys:
        v=d.get(k)
        if v not in(None,"",[],{}):return v
    return None
def text(v):
    if isinstance(v,dict):v=first(v,"ar","name","title","fr","en","value","label")
    if isinstance(v,list):v="\n".join(filter(None,(text(x) for x in v)))
    return str(v or "").strip()
def num(v):
    if isinstance(v,bool) or v is None:return None
    if isinstance(v,(int,float)):return float(v) if v>0 else None
    m=re.search(r"\d+(?:\.\d+)?",str(v).replace("\u00a0","").replace(" ","").replace(",","."))
    return float(m.group()) if m and float(m.group())>0 else None
def nice(v):return int(v) if v is not None and v==int(v) else v
def isout(v):
    """True = épuisé, False = disponible, None = inconnu"""
    if v is None:return None
    if isinstance(v,bool):return not v
    if isinstance(v,(int,float)):return v<=0
    s=str(v).strip().lower()
    if not s:return None
    if s in("out","0","false","no") or re.search(r"out.?of.?stock|rupture|épuisé|sold.?out|نفد|نافد|غير متوفر|سالا",s):return True
    if re.search(r"low|moderate|high|in.?stock|متوفر|disponible|موجود|^\d+$|^true$|^yes$|قليل|متوسط|كثير",s):return False
    return None
def sku_ok(s):
    s=str(s or "").strip()
    return s.upper() if len(s)>=3 and s.lower() not in("n/a","none","null","---","unknown") and len(s)<=40 else ""

def offer1(offers):
    L=[(str(o.get("label","")),num(o.get("price"))) for o in offers or [] if isinstance(o,dict)]
    L=[(l,p) for l,p in L if p]
    if not L:return None
    one=[p for l,p in L if re.search(r"offer\s*1\b",l,re.I)]
    return min(one) if one else min(p for _,p in L)

def se_skus(*vals):
    """SKU personnels (SE + chiffres) : ce sont EUX qui identifient le produit dans la boutique, jamais le SKU du catalogue Shipeh (CA1234…)"""
    out=[]
    for v in vals:
        for x in re.findall(r"(?<![A-Za-z0-9])SE\d+(?!\d)",str(v or ""),re.I):out.append(x.upper())
    return list(dict.fromkeys(out))

OPT_AR={"color":"اللون","colour":"اللون","size":"المقاس","model":"الموديل","type":"النوع","material":"المادة","capacity":"السعة","pack":"العدد"}
def variants_of(V):
    """lignes « My products » (une par SKU à moi) -> (options, variants) au format de la boutique (variants.py).
    Un seul SKU -> ([],[]) : la page du produit ne change pas."""
    V=[v for v in V or [] if isinstance(v,dict)]
    if len(V)<2:return [],[]
    def attrs(v):
        a={str(k).lower():str(x).strip() for k,x in (v.get("attributes") or {}).items() if str(x).strip()}
        if not a:
            t=str(v.get("option_type") or "").lower();x=str(v.get("option_value") or v.get("raw_variant_text") or "").strip()
            if x:a={(t if t not in("","none") else "unknown"):x}
        return a
    A_=[attrs(v) for v in V]
    if any(not a for a in A_):return [],[]            # une ligne sans option : on ne devine pas
    types=list(dict.fromkeys(k for a in A_ for k in a))
    known=[t for t in types if t not in("unknown","other")]
    if "unknown" in types and len(known)==1 and all(len(a)==1 for a in A_):   # « MOUVE » non classé à côté de couleurs -> même option
        A_=[{known[0]:next(iter(a.values()))} for a in A_];types=known
    elif any(set(a)!=set(types) for a in A_):         # options mélangées : une seule option « النوع » avec le texte brut de chaque SKU
        A_=[{"type":str(v.get("raw_variant_text") or " / ".join(a.values()))} for v,a in zip(V,A_)];types=["type"]
    if len(types)>VR.MAX_GROUPS:
        A_=[{"type":" / ".join(a.values())} for a in A_];types=["type"]
    vals=[[a[t] for a in A_] for t in types]
    for i,col in enumerate(vals):                      # deux SKU avec la même valeur : on les distingue par le SKU
        if len(types)==1 and len(set(col))<len(col):
            for j,v in enumerate(V):
                if col.count(col[j])>1:A_[j][types[0]]=f"{col[j]} · {v.get('sku')}"
    opts=[{"name":OPT_AR.get(t,"النوع"),"values":[{"v":v} for v in dict.fromkeys(a[t] for a in A_)]} for t in types]
    vrs=[{"c":[a[t] for t in types],"sku":sku_ok(v.get("sku")),"out":isout(first(v,"stock_level","in_stock","stock")) is True} for v,a in zip(V,A_)]
    try:o,L=VR.clean(opts,vrs,[],[])
    except ValueError:return [],[]
    have={tuple(x["c"]) for x in vrs}
    for x in L:                                        # combinaison sans SKU à moi (ex. taille × couleur absente) : non commandable
        if tuple(x["c"]) not in have:x["out"]=True
    return o,L

def entry(src,d):
    """une ligne d'une source (catalog / mine / report) sous une forme commune"""
    if src=="report":
        g=lambda k:str(d.get(k) or "").strip()
        return {"src":src,"skus":[x for x in(sku_ok(g("SKU ديالي")),sku_ok(g("SKU الكتالوج"))) if x],"mine":sku_ok(g("SKU ديالي")),"id":"",
          "name":g("الاسم"),"latin":"","desc":"","features":[],"usage":"","cat":g("الصنف"),"cost":num(g("الثمن")),"offer":None,"variants":[],
          "out":isout(g("السطوك")) if isout(g("السطوك")) is not None else isout(g("الحالة")),"url":g("الرابط"),"imgs":[],"selected_images":[],"gif":""}
    V=[v for v in (d.get("variants") or d.get("my_variants") or []) if isinstance(v,dict)]   # export Shipeh : my_variants = mes SKU (un par couleur / taille)
    mine=se_skus(*[v.get("sku") for v in V],d.get("my_sku")) or (se_skus(d.get("id")) if src=="mine" else [])
    skus=mine+[first(d,"sku","code","reference","ref","catalog_sku")]+list(d.get("all_skus") or [])+[v.get("sku") for v in V]
    skus=list(dict.fromkeys(x for x in map(sku_ok,skus) if x))
    name=text(first(d,"name_ar","title_ar","arabic_name","name","title","product_name"))
    latin=text(first(d,"name_fr","title_fr","name_en","title_en"))
    if not latin and name and not re.search(r"[\u0600-\u06ff]",name):latin=name
    c=first(d,"category","category_name","categories")
    if isinstance(c,list):c=c[0] if c else ""
    if isinstance(c,dict):c=first(c,"name_en","name","title","label")
    outs=[x for x in(isout(first(v,"stock_level","in_stock","stock")) for v in V) if x is not None]
    st=all(outs) if outs else isout(first(d,"stock_level","in_stock","stock","quantity","available","stock_label"))
    cost=num(first(d,"unit_price","cost","cost_price","wholesale_price"))
    if cost is None:
        vc=[x for x in(num(first(v,"unit_price","price")) for v in V) if x]
        cost=min(vc) if vc else num(d.get("price"))
    off=offer1(d.get("offers")) or offer1([o for v in V for o in v.get("offers") or []]) or num(d.get("offer_price"))
    pid=first(d,"product_id","id");pid="" if pid is None else str(pid).strip()
    imgs=[x for x in(d.get("images") or []) if isinstance(x,str)]
    return {"src":src,"skus":skus,"mine":mine[0] if mine else next((s for s in skus if src=="mine" and re.fullmatch(r"SE\d+",s)),""),"id":pid,"name":name,"latin":latin,
      "desc":text(first(d,"description_ar","desc_raw","description","desc","body_html","details","content","long_description","short_description")),
      "features":[{"t":text(first(f,"t","title","name")),"d":text(first(f,"d","description","text")),"img":text(first(f,"img","image","image_path"))} for f in (d.get("features_ar") or d.get("features") or []) if isinstance(f,dict)],
      "usage":text(first(d,"usage_ar","usage","how_to_use","instructions_ar")),
      "cat":text(c),"cost":cost,"offer":off,"variants":V,"out":st,"url":text(first(d,"href","url","link")),"imgs":imgs,
      "selected_images":[x for x in (d.get("selected_images") or []) if isinstance(x,str)],"gif":text(d.get("gif"))}

# ───────── envoi des fichiers (flux brut) ─────────
def state():
    return strict(SES()/"state.json",{}) or {"catalog":{},"mine":{},"report":{},"files":[]}

def safe(s):return re.sub(r"[^\w\-.]+","_",str(s)).strip("._")[:80] or "x"

def upload(name,stream,length):
    ensure_ignore();name=safe(Path(str(name).replace("\\","/")).name)
    if not name.lower().endswith((".zip",".json",".csv")):
        while length>0:
            c=stream.read(min(length,1<<20))
            if not c:break
            length-=len(c)
        raise StoreError(f"{name}: مقبول غير zip و json و csv.")
    SES().mkdir(parents=True,exist_ok=True);tmp=SES()/("up-"+hashlib.sha1(f"{name}{time.time()}".encode()).hexdigest()[:10])
    try:
        with open(tmp,"wb") as f:
            while length>0:
                c=stream.read(min(length,1<<20))
                if not c:raise StoreError(f"{name}: الرفع تقطع، عاود.")
                f.write(c);length-=len(c)
        with LOCK:return ingest(tmp,name)
    finally:tmp.unlink(missing_ok=True)

def add_json(S,data,name):
    L=data.get("products") if isinstance(data,dict) else data
    if not isinstance(L,list):raise StoreError(f"{name}: ما لقيتش لائحة المنتجات (products).")
    L=[p for p in L if isinstance(p,dict)]
    is_cat="catalog" in name.lower() or any("image_sources" in p or "images" in p for p in L)
    for i,p in enumerate(L):
        key=str(first(p,"id","product_id","sku") or f"{name}:{i}")
        S["catalog" if is_cat else "mine"][key]=p
    return len(L)

def ingest(path,name):
    S=state();info={"ok":True,"name":name,"products":0,"images":0}
    low=name.lower()
    if low.endswith(".json"):
        try:data=json.loads(path.read_text("utf-8-sig"))
        except Exception:raise StoreError(f"{name}: ملف JSON تالف.")
        info["products"]=add_json(S,data,name)
    elif low.endswith(".csv"):
        t=path.read_text("utf-8-sig",errors="replace");head=t.split("\n",1)[0]
        rows=list(csv.DictReader(io.StringIO(t),delimiter=max(",;\t",key=head.count)))
        if not rows or not any(k in rows[0] for k in("SKU ديالي","SKU الكتالوج","الاسم")):raise StoreError(f"{name}: الأعمدة ماشي ديال report.csv.")
        for r in rows:S["report"]["|".join(str(r.get(k) or "") for k in("SKU ديالي","SKU الكتالوج","الاسم"))]=r
        info["products"]=len(rows)
    else:
        try:z=zipfile.ZipFile(path)
        except Exception:raise StoreError(f"{name}: هاد الـ zip تالف أو ما كملش التحميل ديالو.")
        with z:
            for m in z.infolist():
                parts=[x for x in m.filename.replace("\\","/").split("/") if x]
                if m.is_dir() or not parts or "__MACOSX" in parts or ".." in parts or parts[-1].startswith("."):continue
                if parts[-1]=="catalog.json" and m.file_size<80_000_000:
                    try:info["products"]+=add_json(S,json.loads(z.read(m).decode("utf-8-sig")),"catalog.json")
                    except (ValueError,UnicodeError):raise StoreError(f"{name}: catalog.json تالف.")
                elif len(parts)>=3 and parts[-3] in ("images","media") and parts[-1].lower().endswith(IMG_EXT) and m.file_size<40_000_000:
                    # Accepte les deux structures : images/<SKU>/... et media/<SKU>/...
                    # Le chemin ZIP n'est jamais utilisé directement (protection zip-slip).
                    d=SES()/"img"/safe(parts[-2]);d.mkdir(parents=True,exist_ok=True)
                    with z.open(m) as a,open(d/safe(parts[-1]),"wb") as b:shutil.copyfileobj(a,b,1<<20)
                    info["images"]+=1
                elif len(parts)>=2 and parts[-2]=="gifs" and parts[-1].lower().endswith(".gif") and m.file_size<40_000_000:
                    # On conserve le GIF animé à part, sans conversion en JPEG.
                    d=SES()/"gif";d.mkdir(parents=True,exist_ok=True)
                    with z.open(m) as a,open(d/safe(parts[-1]),"wb") as b:shutil.copyfileobj(a,b,1<<20)
                    info["gifs"]=info.get("gifs",0)+1
        if not info["products"] and not info["images"] and not info.get("gifs"):raise StoreError(f"{name}: ما فيه لا catalog.json لا images/ ولا media/.")
    if name not in S["files"]:S["files"].append(name)
    write(SES()/"state.json",S);return info

def clear_session():
    shutil.rmtree(SES(),ignore_errors=True);return {"ok":True}

# ───────── fusion par SKU / identifiant ─────────
def merge(S):
    E=[entry(s,d) for s in("catalog","mine","report") for d in S[s].values()]
    par=list(range(len(E)))
    def find(i):
        while par[i]!=i:par[i]=par[par[i]];i=par[i]
        return i
    seen={}
    for i,e in enumerate(E):
        for k in["s:"+s for s in e["skus"]]+(["i:"+e["id"]] if e["id"] else []):
            if k in seen:par[find(i)]=find(seen[k])
            else:seen[k]=i
    norm=lambda s:re.sub(r"\W+","",s.lower())
    byname={}
    for i,e in enumerate(E):
        if e["src"]=="catalog" and e["name"]:byname.setdefault(norm(e["name"]),set()).add(find(i))
    cat_roots={find(i) for i,e in enumerate(E) if e["src"]=="catalog"}
    for i,e in enumerate(E):
        hit=byname.get(norm(e["name"])) if e["name"] else None
        if find(i) not in cat_roots and hit and len(hit)==1:par[find(i)]=find(next(iter(hit)))
    G={}
    for i,e in enumerate(E):G.setdefault(find(i),[]).append(e)
    out=[]
    for g in G.values():
        by=lambda k,order=("catalog","mine","report"):next((e[k] for s in order for e in g if e["src"]==s and e[k] not in(None,"",[])),None)
        pref=("mine","catalog","report")
        skus=list(dict.fromkeys(s for e in g for s in e["skus"]))
        ids=list(dict.fromkeys(e["id"] for e in g if e["id"]))
        se=next((e["mine"] for e in g if e["mine"]),None) or next((s for s in skus if re.fullmatch(r"SE\d+",s)),None)
        sku=se or (skus[0] if skus else ("SHP"+ids[0] if ids else "X"+hashlib.sha1(str(by("name")).encode()).hexdigest()[:6].upper()))
        imgs=[]
        dirs=[safe(i) for i in ids]+[safe(Path(x).parent.name) for e in g for x in e["imgs"] if Path(x).parts and Path(x).parts[0] in ("images","media")]
        for d in dict.fromkeys(dirs):
            p=SES()/"img"/d
            if p.is_dir():imgs+=sorted(p.iterdir(),key=lambda f:(len(f.stem),f.name))
        out.append({"sku":sku,"skus":list(dict.fromkeys([sku]+skus)),"ids":ids,"name":by("name") or sku,"latin":by("latin") or "",
          "desc":by("desc") or "","features":by("features") or [],"usage":by("usage") or "",
          "cat":by("cat") or "","cost":by("cost",pref),"offer":by("offer",pref),"variants":by("variants",pref) or [],
          "out":by("out",("mine","report","catalog")),"fresh":any(e["src"]!="catalog" for e in g),"urls":list(dict.fromkeys(e["url"] for e in g if e["url"])),"imgs":imgs,
          "selected_images":by("selected_images") or [],"gif":by("gif") or ""})
    return out

def find_existing(r,P,D,V):
    skus=set(r["skus"]);ids=set(r["ids"])
    for slug,v in V.items():
        if skus&set(v.get("aliases",[])) or ids&set(v.get("ids",[])):
            if any(p["slug"]==slug for p in P+D):return slug
    own=lambda p:[sku_ok(p.get("sku"))]+[sku_ok(v.get("sku")) for v in p.get("variants") or []]   # SKU du produit et de ses options
    return next((p["slug"] for p in P+D if skus&set(filter(None,own(p)))),None)

# ───────── images ─────────
def dims(path):
    d=path.read_bytes()[:400000]
    if d[:8]==b"\x89PNG\r\n\x1a\n":return int.from_bytes(d[16:20],"big"),int.from_bytes(d[20:24],"big")
    if d[:4]==b"RIFF" and d[8:12]==b"WEBP":
        if d[12:16]==b"VP8X":return 1+int.from_bytes(d[24:27],"little"),1+int.from_bytes(d[27:30],"little")
        if d[12:16]==b"VP8 ":return int.from_bytes(d[26:28],"little")&0x3fff,int.from_bytes(d[28:30],"little")&0x3fff
        b=int.from_bytes(d[21:25],"little");return (b&0x3fff)+1,((b>>14)&0x3fff)+1
    if d[:2]==b"\xff\xd8":
        i=2
        while i+9<len(d):
            if d[i]!=0xFF:i+=1;continue
            m=d[i+1]
            if m in(0xC0,0xC1,0xC2):return int.from_bytes(d[i+7:i+9],"big"),int.from_bytes(d[i+5:i+7],"big")
            if m==0xFF:i+=1;continue
            if m in(0xD8,0x01) or 0xD0<=m<=0xD7:i+=2;continue
            i+=2+int.from_bytes(d[i+2:i+4],"big")
    return 0,0
def big_enough(w,h):return min(w,h)>=400 and max(w,h)/max(1,min(w,h))<=2.2

def has_pillow():
    try:
        import PIL;return True
    except ImportError:return False

def analyse_img(path):
    from PIL import Image,ImageFilter,ImageOps,ImageStat
    im=ImageOps.exif_transpose(Image.open(path))
    if im.mode in("RGBA","LA","P"):
        im=im.convert("RGBA");bg=Image.new("RGB",im.size,"white");bg.paste(im,mask=im.split()[-1]);im=bg
    im=im.convert("RGB");w,h=im.size
    if not big_enough(w,h):return None
    g=im.convert("L");s=g.resize((9,8));px=s.tobytes()
    dh=sum(1<<(y*8+x) for y in range(8) for x in range(8) if px[y*9+x]>px[y*9+x+1])
    col=im.resize((8,8)).tobytes()
    m=g.copy();m.thumbnail((300,300))
    lap=m.filter(ImageFilter.Kernel((3,3),(0,1,0,1,-4,1,0,1,0),1,128)).crop((1,1,m.width-1,m.height-1))
    sharp=ImageStat.Stat(lap).var[0]
    W,H=m.size;e=max(2,min(W,H)//20)
    border=sum(ImageStat.Stat(m.crop(b)).mean[0] for b in((0,0,W,e),(0,H-e,W,H),(0,0,e,H),(W-e,0,W,H)))/4
    score=border/255*2+min(w,h)/max(w,h)*1.5+min(min(w,h),1200)/1200+min(sharp,400)/400
    return {"path":path,"im":im,"h":dh,"col":col,"sharp":sharp,"score":score,"area":w*h}

def pick_images(files,slug):
    """≤10 JPEG dans _draft : ni minuscules, ni doublons, ni très floues ; la meilleure en premier"""
    dest=R/DRAFT;dest.mkdir(parents=True,exist_ok=True);out=[]
    if has_pillow():
        C=[]
        for f in files[:40]:
            try:c=analyse_img(f)
            except Exception:c=None
            if c:C.append(c)
        sharp=[c for c in C if c["sharp"]>=12]
        if sharp:C=sharp
        kept=[]
        for c in sorted(C,key=lambda c:(-c["area"],-c["sharp"])):
            same=lambda k:bin(c["h"]^k["h"]).count("1")<=5 and sum(abs(a-b) for a,b in zip(c["col"],k["col"]))/len(c["col"])<10
            if not any(same(k) for k in kept):kept.append(c)
        for c in sorted(kept,key=lambda c:-c["score"])[:10]:
            im=c["im"];im.thumbnail((1200,1200));b=io.BytesIO();im.save(b,"JPEG",quality=84,optimize=True,progressive=True)
            out.append(save_jpg(slug,b.getvalue()))
    else:   # sans Pillow : tailles + doublons exacts ; conversion par sips (Mac)
        seen=set()
        for f in files:
            if len(out)>=10:break
            if not big_enough(*dims(f)):continue
            raw=f.read_bytes();hh=hashlib.sha1(raw).hexdigest()
            if hh in seen:continue
            seen.add(hh)
            if raw[:2]!=b"\xff\xd8" or max(dims(f))>1200:
                if not shutil.which("sips"):
                    if raw[:2]!=b"\xff\xd8":continue
                else:
                    tmp=dest/("tmp-"+hh[:10]+".jpg")
                    subprocess.run(["sips","-Z","1200","-s","format","jpeg",str(f),"--out",str(tmp)],capture_output=True,timeout=60)
                    if not tmp.exists():continue
                    raw=tmp.read_bytes();tmp.unlink()
            out.append(save_jpg(slug,raw))
    return list(dict.fromkeys(out))

def save_jpg_to(slug,raw,dest):
    rel=f"{dest}{slug}-{hashlib.sha1(raw).hexdigest()[:10]}.jpg"
    (R/rel).parent.mkdir(parents=True,exist_ok=True)
    if not (R/rel).exists():(R/rel).write_bytes(raw)
    A.make_der(rel);return rel

def save_jpg(slug,raw):
    return save_jpg_to(slug,raw,DRAFT)

def save_gif(slug,source,dest=DRAFT):
    """Copie un GIF animé validé sans le convertir."""
    if not source or not source.is_file():return ""
    raw=source.read_bytes()
    if not raw.startswith((b"GIF87a",b"GIF89a")):return ""
    rel=f"{dest}{slug}.gif"
    target=R/rel;target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(raw)
    return rel

def pick_images_curated(files,slug,selected,dest=DRAFT):
    """Utilise uniquement les images explicitement choisies pour ce produit, dans l'ordre validé."""
    byname={}
    for f in files:
        byname.setdefault(f.name,f)
    out=[];mapping={}
    seen={}
    for source in selected or []:
        f=byname.get(Path(str(source)).name)
        if not f:continue
        try:
            if has_pillow():
                c=analyse_img(f)
                if not c:continue
                im=c["im"];im.thumbnail((1200,1200))
                b=io.BytesIO();im.save(b,"JPEG",quality=88,optimize=True,progressive=True);raw=b.getvalue()
            else:
                if not big_enough(*dims(f)):continue
                raw=f.read_bytes()
                if raw[:2]!=b"\\xff\\xd8":
                    if not shutil.which("sips"):continue
                    tmp=R/DRAFT/("tmp-"+hashlib.sha1(raw).hexdigest()[:10]+".jpg")
                    tmp.parent.mkdir(parents=True,exist_ok=True)
                    subprocess.run(["sips","-Z","1200","-s","format","jpeg",str(f),"--out",str(tmp)],capture_output=True,timeout=60)
                    if not tmp.exists():continue
                    raw=tmp.read_bytes();tmp.unlink()
            h=hashlib.sha1(raw).hexdigest()
            if h in seen:
                rel=seen[h]
            else:
                rel=save_jpg_to(slug,raw,dest);out.append(rel);seen[h]=rel
            mapping[str(source)]=rel;mapping[Path(str(source)).name]=rel
        except Exception:
            continue
        if len(out)>=10:break
    return out,mapping

# ───────── règles produit ─────────
def x9(v):
    n=math.ceil(v-1e-9);return n+(9-n%10)
def clean_old(v):
    n=math.ceil(v-1e-9);return n if n%10==0 else x9(n)
def price_of(r):
    if r["offer"]:return nice(r["offer"])
    return x9(r["cost"]+FEE+60+40) if r["cost"] else 0

def sentences(desc):
    t=re.sub(r"(?i)<\s*(br|/p|/li|/h\d|/div)[^>]*>","\n",desc);t=html.unescape(re.sub(r"<[^>]+>"," ",t))
    parts=re.split(r"\n+|[•▪●✓✔✅🔹🔸*]+|(?<=[.!؟?؛])\s+|\s[-–]\s",t)
    S=[re.sub(r"\s+"," ",x).strip(" -–:،.") for x in parts]
    return t.strip(),list(dict.fromkeys(x for x in S if 12<=len(x)<=400))

def fr_name(r):
    if r["latin"] and re.search(r"[A-Za-z]{2}",r["latin"]):return r["latin"][:90],False
    tok=" ".join(re.findall(r"[A-Za-z0-9][A-Za-z0-9+\-./]*",r["name"]))
    return (tok[:80],True) if len(re.findall("[A-Za-z]",tok))>=4 else (f"Produit {r['sku']}",True)

def unique_slug(base,taken):
    s=base;i=2
    while s in taken:s=f"{base}-{i}";i+=1
    taken.add(s);return s

def private_of(r,auto_fr,batch):
    return {"sku":r["sku"],"aliases":r["skus"],"ids":r["ids"],"urls":r["urls"],"cost":nice(r["cost"]),"offer":nice(r["offer"]),
            "variants":r["variants"],"stock_out":r["out"],"auto_fr":auto_fr,"batch":batch,"name_source":r["name"]}

def build(r,slug,mult):
    fr,_=fr_name(r);price=price_of(r)
    body,S=sentences(r["desc"])
    curated=bool(r.get("selected_images"))
    if curated:imgs,image_map=pick_images_curated(r["imgs"],slug,r["selected_images"],DRAFT)
    else:imgs=pick_images(r["imgs"],slug);image_map={}
    feats=[]
    source_feats=r.get("features") or []
    if source_feats:
        for i,x in enumerate(source_feats[:8]):
            f={"t":(x.get("t") or "ميزة المنتج")[:80],"d":(x.get("d") or "")[:700]}
            source_img=x.get("img")
            if source_img and image_map:
                selected=image_map.get(source_img) or image_map.get(Path(source_img).name)
                if selected:f["img"]=selected
            elif not curated and imgs[6+i:7+i]:
                f["img"]=imgs[6+i]
            # Keep image-backed features even when the source has no description.
            if f["t"] or f.get("img") or f["d"]:
                feats.append(f)
    else:
        for i,s in enumerate(S[:5]):
            f={"t":" ".join(s.split()[:5]),"d":s}
            if not curated and imgs[6+i:7+i]:f["img"]=imgs[6+i]
            feats.append(f)
    p={"slug":slug,"sku":r["sku"],"name_fr":fr,"name_ar":r["name"][:140],"price":price,"old_price":clean_old(price*mult) if price else 0,
       "images":imgs,"features":feats,"desc":body or r["name"],"usage":(r.get("usage") or "")[:3000],"category":cat_for(r["cat"]),"tpl":3,"updated":dt.date.today().isoformat()}
    if r.get("gif"):
        gif_source=SES()/"gif"/safe(Path(r["gif"]).name)
        gif_path=save_gif(slug,gif_source,DRAFT)
        if gif_path:p["gif"]=gif_path
    if r["out"]:p["out"]=True
    o,L=variants_of(r["variants"])
    if o:p["options"],p["variants"]=o,L
    return p

def analyze():
    S=state();M=merge(S);P,D,V=products(),drafts(),priv();C=cats();known={c["key"] for c in C}
    c={"total":len(M),"in":0,"out":0,"nostock":0,"variants":0,"noimg":0,"new":0,"exist":0,"noprice":0,"calc":0,"divers":0};bycat={}
    for r in M:
        c["out" if r["out"] else "in" if r["out"] is False else "nostock"]+=1
        c["variants"]+=len(r["variants"])>1
        old=bool(find_existing(r,P,D,V));c["exist" if old else "new"]+=1
        if not old:   # ces compteurs concernent ce qui va être créé
            c["noimg"]+=not any(big_enough(*dims(f)) for f in r["imgs"])
            c["noprice"]+=price_of(r)==0;c["calc"]+=bool(not r["offer"] and r["cost"])
        k=cat_for(r["cat"]);c["divers"]+=k=="divers"
        x=bycat.setdefault(k,{"key":k,"n":0,"from":set(),"new":k not in known,"label":next((q["ar"] for q in C if q["key"]==k),NEWCATS.get(k,(0,r["cat"]))[1])})
        x["n"]+=1;x["from"].add(r["cat"] or "فارغ")
    return {"ok":True,"counts":c,"cats":[dict(x,**{"from":sorted(x["from"])}) for x in bycat.values()],"files":S["files"],"pillow":has_pillow()}

# ───────── import (en tâche de fond) ─────────
JOB={"running":False,"done":0,"total":0,"report":None,"err":""}

def start(mode,mult):
    with LOCK:
        if JOB["running"]:raise StoreError("الاستيراد خدام دابا.")
        mult=float(mult or 2.5)
        if not 1.05<=mult<=20:raise StoreError("المضاعف خاصو يكون بين 1.05 و 20.")
        mode="content" if mode=="content" else ("update" if mode=="update" else "skip")
        ensure_ignore();products();drafts();priv();cats()   # refuse un magasin abîmé
        M=merge(state())
        if not M:raise StoreError("ما كاين حتى ملف مرفوع.")
        write(PV()/"settings.json",{"mult":mult,"mode":mode})
        JOB.update(running=True,done=0,total=len(M),report=None,err="")
    threading.Thread(target=run_import,args=(M,mode,mult),daemon=True).start()
    return {"ok":True}

def run_import(M,mode,mult):
    try:
        bid=dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        with LOCK:P,D,V=products(),drafts(),priv();backup("import-"+bid)
        taken={p["slug"] for p in P+D};new=[];upd=[]
        for r in M:
            s=find_existing(r,P,D,V)
            if s:upd.append((s,r))
            else:new.append((unique_slug(A.slug(r["latin"] or r["sku"]),taken),r))
        def one(x):
            slug,r=x
            try:return slug,r,build(r,slug,mult),""
            except Exception as e:return slug,r,None,f"{r['sku']}: {e}"
            finally:JOB["done"]+=1
        with ThreadPoolExecutor(4) as ex:built=list(ex.map(one,new))
        with LOCK:
            P,D,V=products(),drafts(),priv();C=cats()
            B={"id":bid,"date":dt.datetime.now().strftime("%Y-%m-%d %H:%M"),"created":[],"updated":[],"cats":[],"undone":False}
            errors=[];skipped=0;changed=False
            for slug,r,p,err in built:
                if err:errors.append(err);continue
                if add_cat(C,p["category"],r["cat"]):B["cats"].append(p["category"])
                D.append(p);V[slug]=private_of(r,p["name_fr"] if fr_name(r)[1] else None,bid);B["created"].append(slug)
            for slug,r in upd:
                JOB["done"]+=1
                if mode=="skip":skipped+=1;continue
                p=next((p for p in P+D if p["slug"]==slug),None)
                if not p:continue
                before={"slug":slug,"priv":V.get(slug),"out":bool(p.get("out")),"added":[],"was":{}}
                old=V.get(slug) or {};nv=private_of(r,old.get("auto_fr"),old.get("batch"))
                for k in("cost","offer","variants","stock_out"):   # le catalogue seul n'écrase pas les chiffres du scanner
                    if nv[k] in(None,[]) or (not r["fresh"] and old.get(k) not in(None,[])):nv[k]=old.get(k,nv[k])
                def fill(k,v):   # complète les champs absents sans écraser les textes déjà renseignés
                    if v and p.get(k)!=v:before["was"][k]=p.get(k);p[k]=v
                if mode=="content":
                    body,_=sentences(r["desc"])
                    if body and (not p.get("desc") or p.get("desc")==p.get("name_ar")):fill("desc",body)
                    if r.get("usage") and not p.get("usage"):fill("usage",r["usage"])
                    if r.get("gif"):
                        gif_source=SES()/"gif"/safe(Path(r["gif"]).name)
                        target=PROD if any(q["slug"]==slug for q in P) else DRAFT
                        new_gif=save_gif(slug,gif_source,target)
                        if new_gif and p.get("gif")!=new_gif:
                            before["was"]["gif"]=p.get("gif")
                            p["gif"]=new_gif
                    # Images validées par produit : galerie ordonnée + image précise pour chaque caractéristique.
                    if r.get("selected_images"):
                        target=PROD if any(q["slug"]==slug for q in P) else DRAFT
                        new_images,image_map=pick_images_curated(r["imgs"],slug,r["selected_images"],target)
                        if new_images and new_images!=p.get("images",[]):
                            before["was"]["images"]=p.get("images")
                            before["added"]=new_images
                            p["images"]=new_images
                        current_features=[dict(x) for x in (p.get("features") or [])]
                        if not current_features and r.get("features"):
                            current_features=[{"t":(x.get("t") or "ميزة المنتج")[:80],"d":(x.get("d") or "")[:700]} for x in r["features"][:8] if x.get("t") or x.get("img") or x.get("d")]
                        for i,x in enumerate(r.get("features") or []):
                            if i>=len(current_features):break
                            if x.get("t"):
                                current_features[i]["t"]=(x.get("t") or "ميزة المنتج")[:80]
                            if x.get("d"):
                                current_features[i]["d"]=(x.get("d") or "")[:700]
                            source_img=x.get("img")
                            selected=image_map.get(source_img) or image_map.get(Path(source_img).name) if source_img else None
                            if selected and current_features[i].get("img")!=selected:
                                current_features[i]["img"]=selected
                        if current_features and current_features!=p.get("features",[]):
                            before["was"]["features"]=p.get("features")
                            p["features"]=current_features
                    elif not p.get("features") and r.get("features"):
                        before["was"]["features"]=p.get("features")
                        p["features"]=[{"t":(x.get("t") or "ميزة المنتج")[:80],"d":(x.get("d") or "")[:700]} for x in r["features"][:8] if x.get("t") or x.get("img") or x.get("d")]
                    # Complète aussi le nom français s'il manque ou s'il avait été généré automatiquement.
                    if r.get("latin") and (not p.get("name_fr") or old.get("auto_fr")):
                        before["was"]["name_fr"]=p.get("name_fr")
                        p["name_fr"]=r["latin"][:90]
                        nv["auto_fr"]=False
                        V[slug]=nv
                    changed|=any(q["slug"]==slug for q in P) and bool(before["was"])
                    B["updated"].append(before)
                    continue
                se=lambda x:bool(re.fullmatch(r"SE\d+",str(x or "")))
                if se(r["sku"]) and not se(p.get("sku")):fill("sku",r["sku"])
                if se(old.get("sku")) and not se(nv["sku"]):nv["sku"]=old["sku"]
                if not p.get("options") and not p.get("variants"):
                    o,L=variants_of(r["variants"])
                    if o:
                        before["was"]["options"]=None;before["was"]["variants"]=None;p["options"],p["variants"]=o,L;changed|=any(q["slug"]==slug for q in P)
                if not p.get("price") and price_of(r):fill("price",price_of(r));fill("old_price",clean_old(price_of(r)*mult))
                if p.get("category")=="divers" and r["cat"] and cat_for(r["cat"])!="divers":
                    k=cat_for(r["cat"])
                    if add_cat(C,k,r["cat"]):B["cats"].append(k)
                    fill("category",k)
                if before["was"]:changed|=any(q["slug"]==slug for q in P)
                for k in("aliases","ids","urls"):nv[k]=list(dict.fromkeys(old.get(k,[])+nv[k]))
                V[slug]=nv
                if r["out"] is not None and (r["fresh"] or old.get("stock_out") is None) and bool(p.get("out"))!=r["out"]:
                    if r["out"]:p["out"]=True
                    else:p.pop("out",None)
                    changed|=any(q["slug"]==slug for q in P)
                if any(q is p for q in D) and not p["images"] and r["imgs"]:
                    p["images"]=pick_images(r["imgs"],slug);before["added"]=p["images"]
                B["updated"].append(before)
            write(R/"categories.json",C);write(PV()/"drafts.json",D);write(PV()/"shipeh.json",V);write(R/"products.json",P)
            write(PV()/"batches.json",batches()+[B])
            if changed:A.rebuild()
            clear_session()
        JOB["report"]={"batch":bid,"created":len(B["created"]),"updated":len(B["updated"]),"skipped":skipped,"errors":errors[:20],
          "noimg":sum(1 for p in D if p["slug"] in B["created"] and not p["images"]),"changed":changed}
    except Exception as e:JOB["err"]=str(e)
    finally:JOB["running"]=False

# ───────── fichiers des produits ─────────
def names_of(p):
    """tous les chemins possibles d'un produit (sans toucher au disque)"""
    base=[i for i in p.get("images",[])+[f.get("img") for f in p.get("features",[])] if i]
    out=[]
    for i in base:
        stem=re.sub(r"\.\w+$","",i);out+=[i,A.der(i,800),A.der(i,120),stem+".mp4"]
    if p.get("gif"):out.append(p["gif"])
    for d in(PROD,DRAFT):out+=[f"{d}{p['slug']}-video.mp4",f"{d}{p['slug']}-video.jpg"]
    return [x for x in dict.fromkeys(out) if x and x.startswith(PROD)]
def files_of(p):return [x for x in names_of(p) if (R/x).is_file()]

def move(p,to,others):
    """déplace les fichiers d'un produit entre assets/products/ et _draft/ (copie s'ils servent ailleurs)"""
    used={x for q in others for x in names_of(q)};(R/to).mkdir(parents=True,exist_ok=True)
    for x in files_of(p):
        y=to+Path(x).name
        if x==y:continue
        if not (R/y).exists():shutil.copy2(R/x,R/y)
        if x not in used:(R/x).unlink()
    fix=lambda i:to+Path(i).name if isinstance(i,str) and i.startswith(PROD) else i
    p["images"]=[fix(i) for i in p.get("images",[])]
    for f in p.get("features",[]):
        if f.get("img"):f["img"]=fix(f["img"])
    if p.get("gif"):p["gif"]=fix(p["gif"])

def clean_drafts():
    if JOB["running"]:return
    used={x for p in drafts() for x in files_of(p)}
    for f in (R/DRAFT).glob("*"):
        if f.is_file() and DRAFT+f.name not in used:f.unlink()

def remove(slugs,P,D):
    gone=[p for p in P+D if p["slug"] in slugs];keep=[p for p in P+D if p["slug"] not in slugs]
    used={x for p in keep for x in names_of(p)}
    for p in gone:
        for x in files_of(p):
            if x not in used:(R/x).unlink(missing_ok=True)
    return [p for p in P if p["slug"] not in slugs],[p for p in D if p["slug"] not in slugs]

def undo(bid):
    with LOCK:
        if JOB["running"]:raise StoreError("تسنى حتى يسالي الاستيراد.")
        P,D,V,L=products(),drafts(),priv(),batches()
        B=next((b for b in L if b["id"]==bid and not b["undone"]),None)
        if not B:raise StoreError("هاد الدفعة ما كايناش أو تلغات من قبل.")
        backup("undo");n=len(P);made=set(B["created"])
        P,D=remove(made,P,D)
        for s in made:V.pop(s,None)
        changed=len(P)!=n;orphan_gifs=[]
        for u in B["updated"]:
            p=next((p for p in P+D if p["slug"]==u["slug"]),None)
            if u["priv"] is None:V.pop(u["slug"],None)
            else:V[u["slug"]]=u["priv"]
            if not p:continue
            current_gif=p.get("gif")
            for k,v in u.get("was",{}).items():
                if v is None:p.pop(k,None)
                else:p[k]=v
                changed|=p in P
            if current_gif and current_gif!=p.get("gif"):orphan_gifs.append(current_gif)
            if bool(p.get("out"))!=u["out"]:
                if u["out"]:p["out"]=True
                else:p.pop("out",None)
                changed|=p in P
            if u["added"]:p["images"]=[i for i in p["images"] if Path(i).name not in {Path(a).name for a in u["added"]}]
        used_files={x for p in P+D for x in names_of(p)}
        for rel in orphan_gifs:
            if rel not in used_files and (R/rel).is_file():(R/rel).unlink()
        used={p.get("category") for p in P+D}
        C=[c for c in cats() if c["key"] not in B["cats"] or c["key"] in used]
        B["undone"]=True
        write(R/"products.json",P);write(PV()/"drafts.json",D);write(PV()/"shipeh.json",V);write(R/"categories.json",C);write(PV()/"batches.json",L)
        clean_drafts()
        if changed:A.clean_assets();A.rebuild()
        else:A.rebuild()
        return {"ok":True,"removed":len(made),"changed":changed}

# ───────── actions groupées ─────────
def bulk(action,slugs,arg=None):
    with LOCK:
        if JOB["running"]:raise StoreError("تسنى حتى يسالي الاستيراد.")
        P,D=products(),drafts();slugs=set(slugs);sel=[p for p in P+D if p["slug"] in slugs]
        if not sel:raise StoreError("اختار منتج واحد على الأقل.")
        backup("bulk-"+re.sub(r"\W","",action));skipped=[];done=0
        pub={p["slug"] for p in P};touched=bool(slugs&pub);moved=False
        if action=="publish":
            for p in [p for p in D if p["slug"] in slugs]:
                why="بلا ثمن" if not p.get("price") else "بلا صور" if not [i for i in p["images"] if (R/i).is_file()] else "بلا سمية" if not p.get("name_fr") else ""
                if why:skipped.append(f"{p.get('sku') or p['slug']}: {why}");continue
                D.remove(p);move(p,PROD,D);p["updated"]=dt.date.today().isoformat();P.append(p);done+=1;touched=moved=True
        elif action=="unpublish":
            for p in [p for p in P if p["slug"] in slugs]:
                P.remove(p);move(p,DRAFT,P);D.append(p);done+=1;moved=True
        elif action=="delete":
            P,D=remove(slugs,P,D);V=priv()
            for s in slugs:V.pop(s,None)
            write(PV()/"shipeh.json",V);done=len(sel)
        else:
            if action=="category" and arg not in {c["key"] for c in cats()}:raise StoreError("تصنيف غير معروف.")
            if action in("raise","oldmult"):
                arg=float(arg)
                if not (-90<=arg<=500 if action=="raise" else 1.05<=arg<=20):raise StoreError("رقم غير معقول.")
            for p in sel:
                if action=="category":p["category"]=arg
                elif action=="out":
                    if arg:p["out"]=True
                    else:p.pop("out",None)
                elif action=="raise":
                    if not p.get("price"):skipped.append(f"{p.get('sku')}: بلا ثمن");continue
                    p["price"]=x9(p["price"]*(1+arg/100))
                elif action=="oldmult":p["old_price"]=clean_old(p.get("price",0)*arg)
                elif action=="price":
                    price,old=num(arg.get("price")),num(arg.get("old_price")) or 0
                    if not price:raise StoreError("الثمن خاصو يكون أكبر من 0.")
                    p["price"],p["old_price"]=nice(price),nice(old)
                else:raise StoreError("عملية غير معروفة.")
                p["updated"]=dt.date.today().isoformat();done+=1
        write(R/"products.json",P);write(PV()/"drafts.json",D)
        if moved:clean_drafts()
        if touched:A.clean_assets();A.rebuild()
        warn=sum(1 for p in P+D if p["slug"] in slugs and p.get("old_price") and p.get("price",0)>=p["old_price"])
        return {"ok":True,"done":done,"skipped":skipped[:20],"nskip":len(skipped),"changed":touched,"warn":warn}
