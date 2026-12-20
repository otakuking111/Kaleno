"""Kaleno : options d'un produit (couleur, taille…) avec un SKU par combinaison.
Un produit SANS options n'est pas touché : sa page reste exactement la même.

products.json (champs facultatifs) :
  "options":  [{"name":"اللون","values":[{"v":"أزرق","img":1},{"v":"أحمر"}]}, …]   img = n° de la photo du carrousel
  "variants": [{"c":["أزرق","M"],"sku":"SE3771-BL-M","out":true}, …]               out = épuisé"""
import html,itertools,json,re,unicodedata

MAX_GROUPS,MAX_VALUES,MAX_COMBOS=3,30,100

def _txt(v,n):return re.sub(r"\s+"," ",str(v if v is not None else "")).strip()[:n].strip()

def has(p):return bool(p.get("options") and p.get("variants"))
def all_out(p):return has(p) and all(v.get("out") for v in p["variants"])

def clean(options,variants,stored,out):
    """données de l'admin -> (options, variants) propres ; ([], []) s'il n'y a pas d'options.
    stored : photos envoyées après enregistrement (None si refusée) · out : la liste finale des photos"""
    G=[]
    for o in options or []:
        vals=[];seen=set()
        for x in o.get("values") or []:
            v=_txt(x.get("v"),40)
            if not v or v in seen:continue
            seen.add(v);d={"v":v};i=x.get("img")
            if isinstance(i,int) and 0<=i<len(stored) and stored[i] in out:d["img"]=out.index(stored[i])
            vals.append(d)
        if not vals:continue
        name=_txt(o.get("name"),30)
        if not name:raise ValueError("كل خيار خاصو سمية (مثلاً: اللون، المقاس).")
        if len(vals)>MAX_VALUES:raise ValueError(f"«{name}»: الحد الأقصى {MAX_VALUES} قيمة.")
        G.append({"name":name,"values":vals})
    if not G:return [],[]
    if len(G)>MAX_GROUPS:raise ValueError(f"الحد الأقصى {MAX_GROUPS} ديال الخيارات.")
    n=1
    for g in G:n*=len(g["values"])
    if n>MAX_COMBOS:raise ValueError(f"بزاف ديال التركيبات ({n}). الحد الأقصى {MAX_COMBOS}.")
    given={tuple(_txt(s,40) for s in v.get("c") or []):v for v in variants or [] if isinstance(v,dict)}
    V=[]
    for c in itertools.product(*[[x["v"] for x in g["values"]] for g in G]):
        s=given.get(c,{});d={"c":list(c),"sku":_txt(s.get("sku"),40)}
        if s.get("out"):d["out"]=True
        V.append(d)
    return G,V

# ───────── couleurs : reconnues d'après le nom (arabe, darija, français, anglais) → pastille + nom français ─────────
# hex : (nom français, mots reconnus)
_COLORS={"#1e63d6":("Bleu","ازرق زرق زرقاء bleu blue"),"#d93030":("Rouge","احمر حمر حمراء rouge red"),
 "#2e8b57":("Vert","اخضر خضر خضراء vert green"),"#15171a":("Noir","اسود كحل سوداء noir black"),
 "#ffffff":("Blanc","ابيض بيض بيضاء blanc white"),"#f2c230":("Jaune","اصفر صفر صفراء jaune yellow"),
 "#f48fb1":("Rose","وردي روز زهري rose pink"),"#8a8f98":("Gris","رمادي gris gray grey"),
 "#7b4b2a":("Marron","بني قهوي marron brown"),"#ff8a00":("Orange","برتقالي ليموني orange"),
 "#7e57c2":("Violet","بنفسجي موف violet mauve purple"),"#d9c3a0":("Beige","بيج beige"),
 "#c9a227":("Doré","ذهبي دهبي dore gold"),"#c0c4cc":("Argenté","فضي argent silver"),
 "#7ec8f0":("Bleu ciel","سماوي ciel"),"#1f2f5a":("Bleu marine","كحلي marine navy"),
 "#2bb7b0":("Turquoise","تركوازي تركواز turquoise"),"#8b1e3f":("Bordeaux","بوردو عنابي bordeaux"),
 "#6b7d2c":("Olive","زيتي زيتوني olive"),"#efe4d2":("Crème","كريمي كريم creme cream"),
 "#ff7f6e":("Corail","مرجاني corail coral"),"#b87333":("Cuivre","نحاسي cuivre copper")}
_WHOLE={"bleu ciel":"#7ec8f0","bleu marine":"#1f2f5a","ازرق سماوي":"#7ec8f0","ازرق كحلي":"#1f2f5a","ازرق غامق":"#1f2f5a"}
_MOD={"فاتح":"clair","غامق":"foncé","داكن":"foncé","clair":"clair","fonce":"foncé"}
def _norm(s):
    s=_nfkd(s)
    return re.sub(r"^ال","",s.strip())
def _nfkd(s):return "".join(c for c in unicodedata.normalize("NFKD",str(s).lower()) if not unicodedata.combining(c))
_DOT={_norm(w):h for h,(f,ws) in _COLORS.items() for w in ws.split()}
_NORM_WHOLE={_norm(k):v for k,v in _WHOLE.items()}
_COLOR_G=re.compile(r"لون|الوان|ألوان|couleur|colou?r",re.I)
_SIZE_G=re.compile(r"مقاس|حجم|قياس|taille|size|pointure|talla",re.I)
_AR=re.compile(r"[\u0600-\u06ff]")
def is_color(group):return bool(_COLOR_G.search(group))
def is_size(group):return bool(_SIZE_G.search(group))

def _mix(h,t,k):
    a=[int(h[i:i+2],16) for i in (1,3,5)];b=[int(t[i:i+2],16) for i in (1,3,5)]
    return "#%02x%02x%02x"%tuple(round(x*k+y*(1-k)) for x,y in zip(a,b))
def _hex(value):
    """(hex, modificateurs) ; modificateurs=None si le nom a des mots inconnus (la pastille reste, le nom reste tel quel)"""
    w=_norm(value)
    if w in _NORM_WHOLE:return _NORM_WHOLE[w],()
    if w in _DOT:return _DOT[w],()
    p=w.split()
    if p and p[0] in _DOT:
        return _DOT[p[0]],(tuple(_MOD[x] for x in p[1:]) if all(x in _MOD for x in p[1:]) else None)
    return "",()
def dot(group,value):
    if not is_color(group):return ""
    h,m=_hex(value)
    if not h:return ""
    if m and "clair" in m:h=_mix(h,"#ffffff",.55)
    elif m and "foncé" in m:h=_mix(h,"#000000",.62)
    return h
def fr(group,value):
    """nom d'une couleur en français (« أزرق » -> « Bleu », « احمر فاتح » -> « Rouge clair ») ; autres valeurs : inchangées"""
    if not is_color(group):return value
    h,m=_hex(value)
    if not h or m is None:return value
    w=_norm(value)
    base=next((f for hh,(f,ws) in _COLORS.items() if hh==h),value)
    return base+(" "+" ".join(dict.fromkeys(m)) if m else "")
def _light(h):
    r,g,b=[int(h[i:i+2],16) for i in (1,3,5)]
    return (0.299*r+0.587*g+0.114*b)>186

def shown(p):
    """pour chaque option : {valeur enregistrée -> valeur affichée} ; les couleurs s'affichent en français (si deux valeurs donneraient le même nom, on garde les originales)"""
    out=[]
    for g in p["options"]:
        m={x["v"]:fr(g["name"],x["v"]) for x in g["values"]}
        out.append(m if len(set(m.values()))==len(m) else {k:k for k in m})
    return out

def gname(name):
    """(nom français, nom arabe) d'une option : le français à gauche, l'arabe à droite ; None si on ne le connaît pas"""
    if is_color(name):return "Couleur","اللون"
    if re.search(r"pointure",name,re.I):return "Pointure","المقاس"
    if is_size(name):return "Taille","المقاس"
    return (None,name) if _AR.search(name) else (name,None)

def block(p,prefix,cls,required=False,err=False):
    """boutons de choix ; dans le formulaire (required) le navigateur refuse l'envoi tant que rien n'est choisi.
    Couleurs : pastilles rondes avec leur nom en français · autres options (taille…) : cases. Une option qui n'a qu'une seule valeur n'est pas affichée."""
    e=html.escape;req=" required" if required else "";S=shown(p)
    vis=[len(g["values"])>1 for g in p["options"]]
    out=f'<div class="vars {cls}"{"" if any(vis) else " hidden"}>'
    for i,g in enumerate(p["options"]):
        fn,an=gname(g["name"]);col=is_color(g["name"]) and any(dot(g["name"],x["v"]) for x in g["values"])
        leg='<legend><span class="vg-t">'+(f'<b dir="ltr">{e(fn)}</b>' if fn else "")+'<span class="vg-v" dir="auto"></span></span>'+(f'<b class="vg-ar" dir="rtl">{e(an)}</b>' if an else "")+'</legend>'
        out+=f'<fieldset class="vg {"vg-c" if col else "vg-s"}" data-g="{i}"{"" if vis[i] else " hidden"}>{leg}<div class="vg-l">'
        for x in g["values"]:
            v=S[i][x["v"]];d=dot(g["name"],x["v"]) if col else ""
            if d:
                ck="#0f1e2e" if _light(d) else "#ffffff"
                out+=(f'<label class="vo vo-c" title="{e(v)}"><input type="radio" name="{prefix}{i}" value="{e(v)}"{req}>'
                      f'<span><i class="vo-dot" style="--dot:{d};--ck:{ck}" aria-hidden="true"></i><em dir="auto">{e(v)}</em></span></label>')
            else:
                out+=f'<label class="vo"><input type="radio" name="{prefix}{i}" value="{e(v)}"{req}><span><em dir="auto">{e(v)}</em></span></label>'
        out+="</div>"
        if required or err:
            if is_color(g["name"]):f_,a_="Veuillez choisir une couleur","المرجو اختيار اللون"
            elif is_size(g["name"]):f_,a_="Veuillez choisir une taille","المرجو اختيار المقاس"
            else:f_,a_=("Veuillez choisir : "+fn if fn else "Veuillez choisir"),f"المرجو اختيار: {an or g['name']}"
            out+=f'<p class="vg-err" role="alert"><span dir="ltr">{e(f_)}</span><span dir="rtl">{e(a_)}</span></p>'
        out+="</fieldset>"
    return out+"</div>"

def data(p,url):
    """ce que app.js doit savoir : noms des options, SKU / stock de chaque combinaison, photo liée à une valeur (valeurs telles qu'affichées)"""
    imgs=p.get("images") or [];S=shown(p);G=p["options"]
    show=lambda gi,v:S[gi].get(v,v)
    return json.dumps({"n":[g["name"] for g in G],
        "l":[dict(c=[show(gi,x) for gi,x in enumerate(v["c"])],r=list(v["c"]),s=v.get("sku",""),**({"o":1} if v.get("out") else {})) for v in p["variants"]],
        "i":[{show(gi,x["v"]):[x["img"],url(imgs[x["img"]])] for x in g["values"] if isinstance(x.get("img"),int) and 0<=x["img"]<len(imgs)} for gi,g in enumerate(G)]},
        ensure_ascii=False,separators=(",",":"))
