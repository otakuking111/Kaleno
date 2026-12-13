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

# ───────── pastille de couleur : reconnue d'après le nom (arabe, darija, français, anglais) ─────────
_COLORS={"#1e63d6":"ازرق زرق زرقاء bleu blue","#d93030":"احمر حمر حمراء rouge red","#2e8b57":"اخضر خضر خضراء vert green",
 "#15171a":"اسود كحل سوداء noir black","#ffffff":"ابيض بيض بيضاء blanc white","#f2c230":"اصفر صفر صفراء jaune yellow",
 "#f48fb1":"وردي روز زهري rose pink","#8a8f98":"رمادي gris gray grey","#7b4b2a":"بني قهوي marron brown",
 "#ff8a00":"برتقالي ليموني orange","#7e57c2":"بنفسجي موف violet mauve purple","#d9c3a0":"بيج beige",
 "#c9a227":"ذهبي دهبي dore gold","#c0c4cc":"فضي argent silver","#7ec8f0":"سماوي ciel"}
def _norm(s):
    s="".join(c for c in unicodedata.normalize("NFKD",str(s).lower()) if not unicodedata.combining(c))
    return re.sub(r"^ال","",s.strip())
_DOT={_norm(w):h for h,ws in _COLORS.items() for w in ws.split()}
def dot(group,value):
    if not re.search(r"لون|الوان|ألوان|couleur|colou?r",group,re.I):return ""
    w=_norm(value).split()
    return _DOT.get(w[0],"") if w else ""

def block(p,prefix,cls,required=False):
    """boutons de choix ; dans le formulaire (required) le navigateur refuse l'envoi tant que rien n'est choisi"""
    e=html.escape;req=" required" if required else "";out=f'<div class="vars {cls}">'
    for i,g in enumerate(p["options"]):
        name=e(g["name"]);rtl="rtl" if re.search(r"[\u0600-\u06ff]",g["name"]) else "ltr"   # « اللون  أزرق » se lit de droite à gauche
        out+=f'<fieldset class="vg" data-g="{i}"><legend dir="{rtl}"><b dir="auto">{name}</b><span class="vg-v" dir="auto"></span></legend><div class="vg-l">'
        for x in g["values"]:
            d=dot(g["name"],x["v"]);dh=f'<i class="vo-dot" style="--dot:{d}" aria-hidden="true"></i>' if d else ""
            out+=f'<label class="vo"><input type="radio" name="{prefix}{i}" value="{e(x["v"])}"{req}><span>{dh}<em dir="auto">{e(x["v"])}</em></span></label>'
        out+="</div>"
        if required:out+=f'<p class="vg-err" role="alert"><span dir="rtl">المرجو اختيار: {name}</span><span>Veuillez choisir</span></p>'
        out+="</fieldset>"
    return out+"</div>"

def data(p,url):
    """ce que app.js doit savoir : noms des options, SKU / stock de chaque combinaison, photo liée à une valeur"""
    imgs=p.get("images") or []
    return json.dumps({"n":[g["name"] for g in p["options"]],
        "l":[dict(c=v["c"],s=v.get("sku",""),**({"o":1} if v.get("out") else {})) for v in p["variants"]],
        "i":[{x["v"]:[x["img"],url(imgs[x["img"]])] for x in g["values"] if isinstance(x.get("img"),int) and 0<=x["img"]<len(imgs)} for g in p["options"]]},
        ensure_ascii=False,separators=(",",":"))
