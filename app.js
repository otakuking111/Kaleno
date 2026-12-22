/* ───── APERÇU (admin) : sur cet ordinateur (127.0.0.1) ou dans le cadre « kpreview » de l'admin,
   rien n'est envoyé : ni commande, ni avis, ni Meta Pixel, ni GoatCounter. Pour un vrai visiteur : aucun changement. */
window.KPV=/^(127\.0\.0\.1|localhost)$/.test(location.hostname)||window.name.indexOf("kpreview")===0;
(()=>{
const $=(s,r=document)=>r.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
$$("[data-y]").forEach(e=>e.textContent=new Date().getFullYear());

/* ───────── Navigateur intégré (Instagram, Facebook, TikTok…) · petit écran · texte agrandi ─────────
   Dans ces cas la zone visible est plus basse que dans un vrai navigateur (la barre de l'application prend la place du haut)
   et Android agrandit souvent le texte. On marque <html> : .iab (navigateur d'application) · .tz (texte agrandi) · .cmp (mode compact).
   Le CSS compacte alors la page et la barre « prix + Commander » reste visible dès la première vue. */
const root=document.documentElement;
/* adresse de la racine du site (pour /panier/, products.json, les photos…) : déduite de l'adresse de app.js, donc valable sur toutes les pages et en aperçu local */
const BASE=(()=>{try{const s=document.currentScript;if(s&&s.src)return new URL(".",s.src).href}catch(x){}
 return new URL(/\/p\/[^\/]+\//.test(location.pathname)?"../../":/\/(merci|panier)\//.test(location.pathname)?"../":"./",location.href).href})();
const IAB=/Instagram|FBAN|FBAV|FB_IAB|FBIOS|Messenger|musical_ly|TikTok|BytedanceWebview|Snapchat|Pinterest|Line\/|; wv\)/i.test(navigator.userAgent||"");
const typing=()=>{const a=document.activeElement;return!!(a&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName))};   // clavier ouvert : la hauteur réduite est normale, on ne change rien
const textZoom=()=>{try{const p=document.createElement("div");p.style.cssText="position:absolute;left:-9999px;top:0;visibility:hidden;font:100px/1 sans-serif;white-space:nowrap";p.textContent="Hg";document.body.appendChild(p);const z=p.offsetHeight/100;p.remove();return z>.5&&z<4?z:1}catch(x){return 1}};
let envW=-1;
const env=()=>{
 if(typing()&&envW===innerWidth)return;
 envW=innerWidth;const tz=textZoom(),H0=innerHeight;
 root.style.setProperty("--tz",tz.toFixed(2));
 root.classList.toggle("iab",IAB);root.classList.toggle("tz",tz>1.08);
 root.classList.toggle("cmp",envW<=639&&(IAB||tz>1.08||H0<=560))};
env();
addEventListener("resize",()=>{if(innerWidth!==envW)env()});
addEventListener("orientationchange",()=>setTimeout(env,250));
const isGif=u=>/\.gif(\?|$)/i.test(u);
const cover=p=>p.images.find(i=>!isGif(i))||p.images[0];   // la grille garde une image fixe (pas de GIF)

/* ───────── Packs (باكات) : plusieurs produits du magasin vendus ensemble, un seul SKU et un seul prix ─────────
   products.json : p.pack={items:[{s,q,c}],total} · p.old_price = total des produits achetés séparément (calculé par admin.py) */
const ptn=n=>n===1?"منتج واحد":n===2?"منتجان":n<=10?n+" منتجات":n+" منتجاً";
const packItems=(p,by)=>((p.pack&&p.pack.items)||[]).map(i=>by[i.s]).filter(Boolean);
const packCard=(p,by,base)=>{
 const L=packItems(p,by),n=((p.pack&&p.pack.items)||[]).reduce((a,i)=>a+(+i.q||1),0),sv=p.old_price>p.price?Math.round((p.old_price-p.price)*100)/100:0,pc=sv?Math.round(sv/p.old_price*100):0;
 const ims=(L.length?L.map(g=>cover(g)):p.images).filter(Boolean).slice(0,3),more=Math.max(0,L.length-3);
 const dv=u=>/\.jpe?g$/i.test(u)?u.replace(/\.jpe?g$/i,"-800.jpg"):u;
 const tiles=ims.map((x,i)=>`<span class="pkc-t pkc-t${i}"><img src="${esc(base+dv(x))}" data-o="${esc(base+x)}" alt="" loading="lazy" decoding="async" onerror="if(this.dataset.o&&this.src!==this.dataset.o)this.src=this.dataset.o"></span>`).join("")+(more?`<span class="pkc-more">+${more}</span>`:"");
 return `<a class="pkc${p.out?" is-out":""}" href="${base}p/${esc(p.slug)}/"><span class="pkc-img pkc-n${ims.length}">${tiles}${sv?`<span class="pkc-off">-${pc}%</span>`:""}</span>`+
  `<span class="pkc-b"><em class="pkc-k"><b>PACK</b><span dir="rtl">${ptn(n)}</span></em><h3>${esc(p.name_fr)}</h3><p class="ar" dir="rtl">${esc(p.name_ar)}</p>`+
  (L.length?`<span class="pkc-l" dir="auto">${L.slice(0,3).map(g=>esc(g.name_ar||g.name_fr)).join(" + ")}${more?" …":""}</span>`:"")+
  `<span class="pkc-p"><b>${esc(p.price)} DH</b>${sv?`<s>${esc(p.old_price)} DH</s>`:""}</span>`+
  (sv?`<span class="pkc-s"><i aria-hidden="true">🎉</i><b dir="rtl">وفّر <bdi dir="ltr">${sv} DH</bdi></b><small>Économisez ${sv} DH</small></span>`:"")+`</span></a>`};

/* ───────── Accueil : catégories + recherche (français et arabe) ───────── */
const grid=$("#grid");
if(grid)(async()=>{
 const CATS=Object.fromEntries($$("#catlist .cat-opt").filter(o=>o.dataset.c!=="all").map(o=>[o.dataset.c,o.querySelector(".nm").firstChild.textContent]));   // liste générée depuis categories.json
 // normalise : minuscules, sans accents français, sans tashkeel arabe, أ/إ/آ→ا، ى→ي، ة→ه
 const norm=s=>String(s??"").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f\u0640\u064b-\u065f\u0670]/g,"").replace(/ى/g,"ي").replace(/ة/g,"ه").replace(/\s+/g," ").trim();
 const opts=$$("#catlist .cat-opt"),cat=$("#cat"),cbtn=$("#catbtn"),clist=$("#catlist"),clb=$("#catlb"),cn=$("#catn"),ca=$("#catar"),q=$("#q"),panel=$("#srch"),sbtn=$("#sbtn"),S={cat:"all",q:""};
 let P=[],PS=[];
 const dv=u=>/\.jpe?g$/i.test(u)?u.replace(/\.jpe?g$/i,"-800.jpg"):u;   // miniature 800 px (≈2,5× plus légère que l'original) ; l'original sert de secours
 const card=(p,i)=>{
  const off=p.old_price>p.price?Math.round((1-p.price/p.old_price)*100):0;
  return `<a class="card${p.out?" is-out":""}" style="--i:${Math.min(i,9)}" href="p/${esc(p.slug)}/"><div class="card-img"><img src="${esc(dv(cover(p)))}" alt="${esc(p.name_fr)}" ${i<2?'fetchpriority="high"':'loading="lazy"'} decoding="async" onerror="this.onerror=null;this.src='${esc(cover(p))}'">${p.out?`<span class="badge out">نافد</span>`:p.pack?`<span class="badge">PACK</span>`:off?`<span class="badge">PROMO</span>`:""}</div>`+
   `<div class="card-b"><h3>${esc(p.name_fr)}</h3><p class="ar" dir="rtl">${esc(p.name_ar)}</p>`+
   `<div class="price"><b>${esc(p.price)} DH</b>${off?`<s>${esc(p.old_price)} DH</s>`:""}</div></div></a>`};
 const render=()=>{
  // mots de la recherche ; on retire « ال » (article arabe) : الكريم → كريم
  const t=norm(S.q).split(" ").filter(Boolean).map(w=>w.length>3&&w.startsWith("ال")?w.slice(2):w);
  const hit=(p,k)=>t.every(w=>p[k].includes(w));
  const L=t.length?P.filter(p=>hit(p,"_h")).sort((a,b)=>hit(b,"_n")-hit(a,"_n")):S.cat==="all"?PS:PS.filter(p=>p.category===S.cat);   // les packs ont leur propre rubrique (#packs) ; ils restent trouvables par la recherche
  opts.forEach(o=>o.setAttribute("aria-selected",String(!t.length&&o.dataset.c===S.cat)));
  const cur=opts.find(o=>o.dataset.c===S.cat);clb.textContent=t.length?"Résultats":cur.querySelector(".nm").firstChild.textContent;ca.textContent=t.length?"نتائج":cur.querySelector("small").textContent;cn.textContent=t.length?L.length:cur.querySelector(".n").textContent;
  grid.innerHTML=L.length?L.map(card).join(""):`<p class="empty">${t.length?"Aucun résultat · لا توجد نتائج":"Bientôt · قريباً"}</p>`};
 const closeSearch=()=>{panel.hidden=true;sbtn.setAttribute("aria-expanded","false");q.value="";S.q="";render()};
 try{
  P=await(await(window.__P||fetch("products.json",{cache:"no-cache"}))).json();
  P=P.filter(p=>!(p.gift&&p.gift.hide));   // un cadeau « caché » n'apparaît pas dans la boutique
  P.sort((a,b)=>!!a.out-!!b.out);
  PS=P.filter(p=>!p.pack);   // produits seuls (sans les packs)
  (()=>{const box=$("#packs"),row=$("#pks-row");if(!box||!row)return;const by=Object.fromEntries(P.map(p=>[p.slug,p])),L=P.filter(p=>p.pack&&!p.out&&p.images&&p.images.length).sort((a,b)=>(b.old_price-b.price)-(a.old_price-a.price));
   if(!L.length)return;row.innerHTML=L.map(p=>packCard(p,by,BASE)).join("");const n=$("#pks-n");if(n)n.textContent=L.length;row.classList.toggle("pks-few",L.length<3);box.hidden=false})();   // rubrique « باكات » de l'accueil : seulement les packs en stock   // produit vedette (héros des modèles d'accueil)
  const hv=$("#heroimg");if(hv){const dc=p=>p.old_price>p.price?p.old_price/p.price:0,f=PS.filter(p=>!p.out).sort((a,b)=>dc(b)-dc(a))[0];if(f){const o=dc(f)?Math.round((1-f.price/f.old_price)*100):0;hv.href="p/"+f.slug+"/";hv.innerHTML=`<img src="${esc(cover(f))}" alt="${esc(f.name_fr)}" decoding="async">${o?`<span class="hero-off">-${o}%</span>`:""}<span class="hero-nm"><b>${esc(f.name_fr)}</b><small>${esc(f.price)} DH</small></span>`}else hv.hidden=true}
     // les produits épuisés passent à la fin
  P.forEach(p=>{p._n=norm([p.name_fr,p.name_ar,CATS[p.category]].join(" "));   // noms + catégorie
   p._h=norm([p._n,p.desc,...(p.features||[]).map(f=>f.t)].join(" "))});     // + description (résultats moins prioritaires)
  const menu=o=>{clist.hidden=!o;cbtn.setAttribute("aria-expanded",String(o))};
  opts.forEach(c=>{c.querySelector(".n").textContent=c.dataset.c==="all"?PS.length:PS.filter(p=>p.category===c.dataset.c).length;
   c.onclick=()=>{S.cat=c.dataset.c;S.q="";q.value="";menu(false);cbtn.focus();render();history.replaceState(null,"",S.cat==="all"?location.pathname+location.search:"#"+S.cat)}});
  cbtn.onclick=()=>{const o=clist.hidden;menu(o);if(o)(opts.find(x=>x.getAttribute("aria-selected")==="true")||opts[0]).focus()};
  clist.addEventListener("keydown",e=>{const k=e.key,n=opts.length,i=opts.indexOf(document.activeElement);
   if(k==="ArrowDown"||k==="ArrowUp"||k==="Home"||k==="End"){e.preventDefault();opts[k==="Home"?0:k==="End"?n-1:(i+(k==="ArrowDown"?1:-1)+n)%n].focus()}else if(k==="Tab")menu(false)});
  document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!clist.hidden){menu(false);cbtn.focus()}});
  document.addEventListener("click",e=>{if(!cat.contains(e.target))menu(false)});
  const h=decodeURIComponent(location.hash.slice(1));if(CATS[h])S.cat=h;
  sbtn.onclick=()=>{if(panel.hidden){panel.hidden=false;sbtn.setAttribute("aria-expanded","true");q.focus()}else closeSearch()};
  $("#sx").onclick=closeSearch;
  $("#sf").onsubmit=e=>{e.preventDefault();q.blur()};
  q.addEventListener("input",()=>{S.q=q.value;render()});
  q.addEventListener("keydown",e=>{if(e.key==="Escape")closeSearch()});
  render();
  if(h==="search"){panel.hidden=false;sbtn.setAttribute("aria-expanded","true");q.focus();history.replaceState(null,"",location.pathname+location.search)}   // venu de la loupe d'une autre page
 }catch(e){const wa=($(".ic-btn.wa")||{}).href||"#";grid.innerHTML=`<p class="empty">Chargement impossible. Écrivez-nous sur <a href="${esc(wa)}"><u>WhatsApp</u></a>.</p>`}
})();

/* ───────── Page produit : galerie à faire défiler ───────── */
const gal=$("#gal");
if(gal){
 const tr=$(".gal-track",gal), sl=[...tr.children], imgs0=sl.map(s=>$("img",s)), dots=$$(".gal-dots button"), th=$$(".gal-thumbs button"),
       prev=$(".gal-nav.prev",gal), next=$(".gal-nav.next",gal), cnt=$(".gal-count b",gal),
       RM=matchMedia("(prefers-reduced-motion:reduce)");
 let cur=0,anim=0;
 const padL=()=>parseFloat(getComputedStyle(tr).paddingLeft)||0;
 const posOf=i=>sl[i].offsetLeft-padL();
 const mark=i=>{cur=i;
  [dots,th].forEach(g=>g.forEach((b,k)=>b.setAttribute("aria-current",k===i)));
  if(prev)prev.disabled=i===0; if(next)next.disabled=i===sl.length-1; if(cnt)cnt.textContent=i+1; arm();
  const t=th[i]; if(t&&t.offsetParent&&t.parentElement.scrollWidth>t.parentElement.clientWidth)t.parentElement.scrollTo({left:t.offsetLeft-t.parentElement.clientWidth/2+t.clientWidth/2,behavior:"smooth"})};
 /* glissement doux (courbe ease-in-out) : le défilement natif reste intact quand le visiteur glisse lui-même */
 const stopGlide=()=>{if(anim){cancelAnimationFrame(anim);anim=0}tr.classList.remove("gl")};
 const go=(i,ms)=>{i=Math.max(0,Math.min(sl.length-1,i));const from=tr.scrollLeft,to=posOf(i),d=to-from;
  if(Math.abs(d)<2)return;
  if(RM.matches||!window.requestAnimationFrame){tr.scrollTo({left:to});return}
  stopGlide();tr.classList.add("gl");
  const dur=ms||Math.min(1000,520+Math.abs(d)/Math.max(1,tr.clientWidth)*110),t0=performance.now();
  const step=t=>{const k=Math.min(1,(t-t0)/dur),e=k<.5?4*k*k*k:1-Math.pow(-2*k+2,3)/2;
   tr.scrollLeft=from+d*e;
   if(k<1)anim=requestAnimationFrame(step);else{anim=0;tr.classList.remove("gl")}};
  anim=requestAnimationFrame(step)};
 ["pointerdown","touchstart","wheel"].forEach(ev=>tr.addEventListener(ev,stopGlide,{passive:true}));
 /* léger effet de profondeur : la photo glisse un peu moins vite que son cadre et s'efface en douceur */
 const fx=()=>{const w=tr.clientWidth||1,x=tr.scrollLeft,p0=padL();
  sl.forEach((s,i)=>{const im=imgs0[i];if(!im)return;const p=(s.offsetLeft-p0-x)/w,a=Math.abs(p);
   if(a>=1.01){if(im.style.transform)im.style.transform=im.style.opacity="";return}
   im.style.transform=a<.002?"":`translate3d(${(-p*12).toFixed(2)}%,0,0) scale(${(1-a*.07).toFixed(4)})`;
   im.style.opacity=a<.002?"":(1-a*.35).toFixed(3)})};
 let raf;
 tr.addEventListener("scroll",()=>{cancelAnimationFrame(raf);raf=requestAnimationFrame(()=>{
  const x=tr.scrollLeft,p=padL();let best=0,d=1e9;
  sl.forEach((s,i)=>{const k=Math.abs(s.offsetLeft-p-x);if(k<d){d=k;best=i}});
  if(x>=tr.scrollWidth-tr.clientWidth-2)best=sl.length-1;
  if(!RM.matches)fx();
  if(best!==cur)mark(best)})},{passive:true});
 dots.forEach((b,i)=>b.onclick=()=>go(i)); th.forEach((b,i)=>b.onclick=()=>go(i));
 if(prev)prev.onclick=()=>go(cur-1); if(next)next.onclick=()=>go(cur+1);
 tr.addEventListener("keydown",e=>{if(e.key==="ArrowRight"){e.preventDefault();go(cur+1)}if(e.key==="ArrowLeft"){e.preventDefault();go(cur-1)}});
 /* défilement automatique très doux (téléphone/tablette) : s'arrête dès que le visiteur touche la galerie,
    se met en pause hors écran / onglet masqué, et reste coupé si « réduire les animations » est activé */
 const AP=3800,small=matchMedia("(max-width:899px)");
 let tm=0,seen=true,stopped=sl.length<2||RM.matches;
 function arm(){clearTimeout(tm);if(stopped||!seen||document.hidden||!small.matches)return;tm=setTimeout(()=>go(cur>=sl.length-1?0:cur+1),AP)}
 const stop=()=>{stopped=true;clearTimeout(tm);gal.classList.remove("auto","paused")};
 if(!stopped){
  gal.style.setProperty("--ap",AP+"ms");gal.classList.add("auto");
  ["pointerdown","keydown","wheel"].forEach(ev=>gal.addEventListener(ev,stop,{passive:true,once:true}));
  document.addEventListener("visibilitychange",()=>{gal.classList.toggle("paused",document.hidden||!seen);arm()});
  if("IntersectionObserver" in window)new IntersectionObserver(es=>{seen=es[0].isIntersecting;gal.classList.toggle("paused",!seen||document.hidden);arm()},{threshold:.55}).observe(gal);
 }
 /* toutes les photos se chargent en arrière-plan dès que la page est prête : pas de case vide pendant le défilement */
 addEventListener("load",()=>imgs0.forEach(i=>{if(i&&i.loading==="lazy")i.loading="eager"}));
 /* première vue complète sur téléphone : la photo prend exactement la hauteur qui reste
    entre l'en-tête et le bouton « Commander » (jamais plus haute que large) */
 const fitBox=matchMedia("(max-width:639px)");
 const svh=()=>{try{if(window.CSS&&CSS.supports("height","100svh")){const e=document.createElement("div");e.style.cssText="position:fixed;top:0;left:0;width:0;height:100svh;visibility:hidden;pointer-events:none";document.body.appendChild(e);const h=e.offsetHeight;e.remove();if(h)return h}}catch(x){}return innerHeight};
 const offIn=(el,root)=>{let y=0;while(el&&el!==root){y+=el.offsetTop;el=el.offsetParent}return y};   // offsetTop cumulé (un parent animé devient offsetParent)
 /* hauteur réellement visible : on prend la plus petite des deux mesures (dans le navigateur d'Instagram « svh » peut être trop grand) */
 const visH=()=>Math.min(svh(),innerHeight||1e9);
 const fit=()=>{const pi=$(".pinfo"),cta=$("#cta");
  if(!fitBox.matches||!pi||!cta){gal.style.removeProperty("--gh");return}
  if(typing())return;   // clavier ouvert : on ne bouge pas la page pendant la saisie
  const above=($(".top")||{offsetHeight:0}).offsetHeight,
        ov=-(parseFloat(getComputedStyle(pi).marginTop)||0),
        sb=$(".stk"),pp=$(".pp"),
        /* mode compact : la barre fixe porte le bouton « Commander » ; la photo laisse seulement la place du prix + de cette barre */
        ca=$(".cart-row",pi)||$(".cart-add",pi)||cta,   // le dernier bouton d'action du haut de page
        need=root.classList.contains("cmp")&&sb&&pp?offIn(pp,pi)+pp.offsetHeight+sb.offsetHeight+8-ov:offIn(ca,pi)+ca.offsetHeight+14-ov,
        h=Math.round(Math.max(root.classList.contains("cmp")?150:220,Math.min(document.documentElement.clientWidth,visH()-above-need)));
  gal.style.setProperty("--gh",h+"px")};
 fit();addEventListener("resize",fit);addEventListener("orientationchange",fit);addEventListener("load",fit);
 if(document.fonts&&document.fonts.ready)document.fonts.ready.then(fit);
 gal._go=i=>{stop();go(i)};   // choix d'une couleur : la galerie montre sa photo
 mark(0);fx();
}

/* ───────── Photos du haut : visionneuse (zoom, glisser, pincer) ───────── */
if(gal){
 const imgs=[...gal.querySelectorAll(".gal-slide img")],n=imgs.length,ic=d=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
 const lb=document.createElement("div");lb.className="lb";lb.hidden=true;lb.setAttribute("role","dialog");lb.setAttribute("aria-modal","true");lb.setAttribute("aria-label","Photo");
 lb.innerHTML=`<div class="lb-st"><img class="lb-img" alt="" draggable="false"></div><span class="lb-n"></span><button type="button" class="lb-x" aria-label="Fermer / إغلاق">${ic("M6 6l12 12M18 6L6 18")}</button>`+
  (n>1?`<button type="button" class="lb-nav prev" aria-label="Photo précédente">${ic("M15 5l-7 7 7 7")}</button><button type="button" class="lb-nav next" aria-label="Photo suivante">${ic("M9 5l7 7-7 7")}</button>`:"")+
  `<div class="lb-z"><button type="button" data-z="-1" aria-label="Zoom −">${ic("M5 12h14")}</button><button type="button" data-z="1" aria-label="Zoom +">${ic("M12 5v14M5 12h14")}</button></div>`;
 document.body.appendChild(lb);
 const q1=x=>lb.querySelector(x),st=q1(".lb-st"),im=q1(".lb-img"),cnt=q1(".lb-n"),P=new Map();
 let idx=0,s=1,tx=0,ty=0,opener=null,pd=0,last=0,moved=0,t0=0,sx=0,sy=0;
 const rel=(x,y)=>{const r=st.getBoundingClientRect();return[x-r.left-r.width/2,y-r.top-r.height/2]};
 const apply=()=>{const mx=Math.max(0,(im.offsetWidth*s-st.clientWidth)/2),my=Math.max(0,(im.offsetHeight*s-st.clientHeight)/2);
  tx=Math.max(-mx,Math.min(mx,tx));ty=Math.max(-my,Math.min(my,ty));im.style.transform=`translate(${tx}px,${ty}px) scale(${s})`;lb.classList.toggle("zoomed",s>1.01)};
 const zoom=(ns,cx=0,cy=0)=>{ns=Math.max(1,Math.min(5,ns));const k=ns/s;tx=cx-(cx-tx)*k;ty=cy-(cy-ty)*k;s=ns;if(s===1)tx=ty=0;apply()};
 const show=i=>{idx=(i+n)%n;im.src=imgs[idx].dataset.full||imgs[idx].currentSrc||imgs[idx].src;im.alt=imgs[idx].alt;cnt.textContent=n>1?`${idx+1} / ${n}`:"";s=1;tx=ty=0;apply()};
 const open=i=>{opener=document.activeElement;show(i);lb.hidden=false;document.documentElement.style.overflow="hidden";q1(".lb-x").focus()};
 const close=()=>{lb.hidden=true;P.clear();document.documentElement.style.overflow="";if(opener&&opener.focus)opener.focus()};
 st.addEventListener("pointerdown",e=>{st.setPointerCapture(e.pointerId);P.set(e.pointerId,[e.clientX,e.clientY]);
  if(P.size===1){sx=e.clientX;sy=e.clientY;t0=Date.now();moved=0}
  else if(P.size===2){const[a,b]=[...P.values()];pd=Math.hypot(a[0]-b[0],a[1]-b[1]);moved=99}});
 st.addEventListener("pointermove",e=>{const o=P.get(e.pointerId);if(!o)return;P.set(e.pointerId,[e.clientX,e.clientY]);
  if(P.size===2){const[a,b]=[...P.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]),[cx,cy]=rel((a[0]+b[0])/2,(a[1]+b[1])/2);if(pd)zoom(s*d/pd,cx,cy);pd=d}
  else if(P.size===1){moved=Math.max(moved,Math.hypot(e.clientX-sx,e.clientY-sy));if(s>1){tx+=e.clientX-o[0];ty+=e.clientY-o[1];apply()}}});
 const up=e=>{if(!P.delete(e.pointerId)||P.size||e.type==="pointercancel")return;
  const dx=e.clientX-sx,dy=e.clientY-sy,r=im.getBoundingClientRect(),inside=e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom;
  if(moved>=50&&moved<99&&s===1&&n>1&&Math.abs(dx)>Math.abs(dy)*1.5)show(idx+(dx<0?1:-1));
  else if(moved<8&&Date.now()-t0<400){const now=Date.now();
   if(!inside&&s===1)close();
   else if(now-last<320){const[cx,cy]=rel(e.clientX,e.clientY);zoom(s>1?1:2.5,cx,cy);last=0}else last=now}};
 st.addEventListener("pointerup",up);st.addEventListener("pointercancel",up);
 st.addEventListener("wheel",e=>{e.preventDefault();const[cx,cy]=rel(e.clientX,e.clientY);zoom(s*Math.exp(-e.deltaY*.002),cx,cy)},{passive:false});
 lb.querySelectorAll(".lb-z button").forEach(b=>b.onclick=()=>zoom(s*(b.dataset.z>0?1.5:1/1.5)));
 q1(".lb-x").onclick=close;
 if(n>1){q1(".lb-nav.prev").onclick=()=>show(idx-1);q1(".lb-nav.next").onclick=()=>show(idx+1)}
 document.addEventListener("keydown",e=>{if(lb.hidden)return;const k=e.key;
  if(k==="Escape")close();else if(k==="ArrowLeft"&&n>1)show(idx-1);else if(k==="ArrowRight"&&n>1)show(idx+1);else if(k==="+"||k==="=")zoom(s*1.5);else if(k==="-")zoom(s/1.5)});
 window.addEventListener("resize",apply);
 imgs.forEach((i,k)=>i.addEventListener("click",()=>open(k)));
}

/* ───────── Barre de commande fixe ───────── */
const stk=$(".stk"),cta=$("#cta"),ord=$("#order");
if(stk&&"IntersectionObserver" in window){
 const vus=new Set();   // la barre se cache sur le formulaire et le pied de page
 let past=false,full=false;
 /* navigateur normal : la barre n'apparaît qu'une fois le bouton dépassé (la première vue reste dégagée).
    mode compact (Instagram, petit écran, texte agrandi) : la barre « prix + Commander » est là dès l'ouverture, sans défiler. */
 const upd=()=>{stk.classList.toggle("show",past||(root.classList.contains("cmp")&&!full));stk.classList.toggle("away",vus.size>0)};
 const io=new IntersectionObserver(es=>{es.forEach(e=>{
  if(e.target===cta){past=!e.isIntersecting&&e.boundingClientRect.top<0;full=e.isIntersecting&&e.intersectionRatio>=.99}
  else vus[e.isIntersecting?"add":"delete"](e.target)});
  upd()},{rootMargin:"0px 0px -12% 0px",threshold:[0,.5,.99,1]});
 [cta,$(".order"),$(".ft")].forEach(x=>x&&io.observe(x));
 new MutationObserver(upd).observe(root,{attributes:true,attributeFilter:["class"]});
 upd();
}else if(stk)stk.classList.add("show");

/* ───────── Un clic sur une photo mène au formulaire ───────── */
/* « اطلب الآن » : on descend au formulaire, le champ « nom » monte en haut de l'écran (téléphone) et reçoit le curseur.
   Un clic sur une photo (hors galerie) : on descend simplement au formulaire, sans clavier. */
const reduce=matchMedia("(prefers-reduced-motion:reduce)").matches;
/* Position de défilement du formulaire (sans clavier) :
   · formulaire plus court que l'écran : il est centré ;
   · téléphone : le bloc des offres « اختر عرضك » (ou, s'il y en a, les choix couleur / taille) se place juste sous l'en-tête
     et le bouton « Commander » reste visible tout en bas : offres, livraison, 3 champs et bouton d'un seul coup d'œil ;
   · sinon : on part du titre du formulaire.
   L'en-tête (.kh) est compté seulement s'il reste fixé en haut de l'écran. */
const orderY=()=>{const fm=$("#of");if(!fm)return null;
 const H=window.visualViewport?visualViewport.height:innerHeight,sy=scrollY,r=fm.getBoundingClientRect(),top=sy+r.top,
       hb=$(".kh"),hp=hb?getComputedStyle(hb).position:"",hh=hb&&(hp==="fixed"||hp==="sticky")?Math.round(hb.getBoundingClientRect().height):0,
       av=H-hh,pad=root.classList.contains("cmp")?6:24;
 if(r.height+pad<=av)return top-hh-(av-r.height)/2;
 if(matchMedia("(max-width:639px)").matches){
  const btn=$("button.btn",fm),bb=btn?sy+btn.getBoundingClientRect().bottom:top+r.height,
        A=[$(".vars-fm",fm),$(".fm-sum .of",fm),$(".qty-row",fm)].filter(x=>x&&x.offsetParent),pos=x=>sy+x.getBoundingClientRect().top;
  if(A.length){const a=A.find(x=>bb-pos(x)+6<=av);
   if(!a)return Math.max(0,Math.round(bb-H+10));   // écran très bas : les offres dépassent un peu en haut, mais les 3 champs et le bouton restent visibles
   const slack=av-(bb-pos(a));
   return pos(a)-hh-Math.max(0,Math.min(6,slack/2))}}
 return top-hh-(pad>6?12:4)};
let gTok=0;["touchstart","wheel","keydown","pointerdown"].forEach(ev=>addEventListener(ev,()=>{gTok++},{passive:true}));   // le visiteur reprend la main : on ne corrige plus la position
const goOrder=()=>{const y=orderY();if(y==null)return false;const t=++gTok,to=v=>scrollTo({top:Math.max(0,Math.round(v)),behavior:reduce?"auto":"smooth"});
 to(y);
 /* des photos chargées pendant la descente peuvent décaler la page : on revérifie la position d'arrivée (deux fois) */
 [800,1600].forEach(ms=>setTimeout(()=>{if(t!==gTok)return;const v=orderY();if(v!=null&&Math.abs(v-scrollY)>6)to(v)},ms));
 return true};
document.addEventListener("click",e=>{if(e.defaultPrevented)return;const a=e.target.closest&&e.target.closest('a[href="#order"]');if(a&&goOrder())e.preventDefault()});
$$(".feat-img img,.feat-img video").forEach(i=>i.addEventListener("click",()=>goOrder()));
/* lien direct vers le formulaire (ex. publicité Instagram …/#order) : même arrivée qu'un clic sur « اطلب الآن », une fois la page posée */
{const arrive=()=>{if(location.hash==="#order")setTimeout(goOrder,350)};
 document.readyState==="complete"?arrive():addEventListener("load",arrive,{once:true});
 addEventListener("hashchange",arrive)}

/* ───────── Apparition douce au défilement ───────── */
if("IntersectionObserver" in window&&!matchMedia("(prefers-reduced-motion:reduce)").matches){
 const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target)}}),{rootMargin:"0px 0px -8% 0px",threshold:.06});
 $$(".pdesc,.feat,.fm").forEach(el=>{if(el.getBoundingClientRect().top>innerHeight*.95){el.classList.add("rv");io.observe(el)}});
}

/* ───────── Vidéos muettes en boucle ─────────
   rien n'est téléchargé avant qu'elles approchent de l'écran, et elles ne tournent que lorsqu'elles sont visibles.
   Avec « économiser les données » ou « réduire les animations », pas de lecture automatique : l'aperçu reste et le bouton ▶ la lance. */
const vids=$$("video[data-av]");
if(vids.length){
 const still=!!(navigator.connection&&navigator.connection.saveData)||matchMedia("(prefers-reduced-motion:reduce)").matches;
 vids.forEach(v=>{
  const box=v.parentElement,btn=$(".pvid-b",box);
  const play=()=>{const r=v.play();if(r&&r.catch)r.catch(()=>box.classList.add("is-paused"))};   // lecture refusée : le bouton ▶ apparaît
  v.addEventListener("play",()=>box.classList.remove("is-paused"));
  v.addEventListener("pause",()=>box.classList.add("is-paused"));
  v._go=()=>{if(!still&&!v.dataset.off)play()};
  if(still)box.classList.add("is-paused");
  if(v.hasAttribute("data-tap")){   // vidéo du produit : un toucher la met en pause / la relance
   const tog=()=>{if(v.paused){delete v.dataset.off;play()}else{v.dataset.off="1";v.pause()}};
   v.addEventListener("click",tog);if(btn)btn.addEventListener("click",tog)}
 });
 if("IntersectionObserver" in window){
  const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)e.target._go();else e.target.pause()}),{threshold:.4,rootMargin:"120px 0px"});
  vids.forEach(v=>io.observe(v))}
 else vids.forEach(v=>v._go());
}

/* ───────── Avis clients ───────── */
const av=$("#avis");
if(av){
 const tout=$(".av-all",av),x=$(".av-x",av),liste=$(".av-list",av),fx=$(".av-fx",av);
 if(x){   // ✕ masque la liste, le bouton la réaffiche en entier
  x.onclick=()=>{liste.hidden=x.hidden=true;tout.hidden=false;tout.focus()};
  tout.onclick=()=>{av.classList.add("all");liste.hidden=x.hidden=false;tout.hidden=true};
 }
 fx.onclick=()=>{const w=fx.closest("details");w.open=false;$("summary",w).focus()};
 const a=$("#avf"),o=$("#of")||$(".fm-out");
 a.onsubmit=async e=>{e.preventDefault();
  const d=new FormData(a),b=a.querySelector("button"),nom=d.get("nom").trim(),txt=d.get("avis").trim();
  if(!nom||!txt||d.get("site_web"))return;
  if(window.KPV){a.innerHTML='<p class="av-ok" role="status">Aperçu : avis non envoyé · معاينة، لم يُرسل شيء</p>';return}
  if(!o||!o.dataset.sheet){alert("Erreur, réessayez / حاول مرة أخرى");return}   // pas de Google Sheet configuré : rien n'est envoyé
  b.disabled=true;b.classList.add("ld");d.append("type","avis");d.append("slug",a.dataset.slug);
  try{await fetch(o.dataset.sheet,{method:"POST",mode:"no-cors",body:new URLSearchParams(d)})}
  catch(x){b.disabled=false;b.classList.remove("ld");alert("Erreur, réessayez / حاول مرة أخرى");return}
  a.innerHTML='<p class="av-ok" role="status"><span dir="rtl">شكراً لك! سيتم معالجة تعليقك، وبعد 24 ساعة سيظهر.</span><br>Merci ! Votre avis sera traité puis affiché sous 24 h.</p>'};
}

/* ───────── Commande ───────── */
const f=$("#of");
/* ───────── Offres de quantité (غرفة «العروض» de l'admin) : « 1 pièce = 100 DH · 2 pièces = 150 DH » ─────────
   products.json : p.offers={on,tiers:[{q,price,…}]} ; la page produit reçoit les mêmes paliers dans data-offers.
   Total d'une quantité :
   · quantité écrite dans les offres → son prix EXACT (c'est celui que voit le centre d'appel dans Shipeh) ; 1 pièce → prix normal ;
   · le visiteur ne peut commander que 1 + les quantités dont le prix est écrit (lignes de la carte + « أسعار كل الكميات » de l'admin, jusqu'à 10 : voir offQtys) ;
     si une autre quantité subsiste (ancien panier) → combinaison la moins chère d'offres + pièces à l'unité. */
const offTiers=o=>o&&o.on&&Array.isArray(o.tiers)?o.tiers.map(t=>({q:t.q|0,price:+t.price})).filter(t=>t.q>1&&t.q<=10&&t.price>0).sort((a,b)=>a.q-b.q):[];
const offTotal=(o,unit,q)=>{const T=offTiers(o),r2=n=>Math.round(n*100)/100;if(!T.length||q<2)return r2(unit*q);
 const w=T.find(t=>t.q===q);if(w)return r2(w.price);
 const b=[0];for(let n=1;n<=q;n++){let m=b[n-1]+unit;T.forEach(t=>{if(t.q<=n)m=Math.min(m,b[n-t.q]+t.price)});b.push(m)}return r2(b[q])};
/* quantités autorisées : avec des offres → 1 + les offres écrites (null = libre) ; snapQ : la plus grande autorisée ≤ q ; stepQ : la suivante / la précédente */
const offQtys=o=>{const T=offTiers(o);return T.length?[1,...T.map(t=>t.q)]:null};
const snapQ=(o,q,max)=>{const A=offQtys(o);return A?[...A].reverse().find(n=>n<=q)||1:Math.max(1,Math.min(max,q|0))};
const stepQ=(o,q,d,max)=>{const A=offQtys(o);if(!A)return Math.max(1,Math.min(max,q+d));return d>0?A.find(n=>n>q)||A[A.length-1]:[...A].reverse().find(n=>n<q)||1};
const OFF=f?(()=>{try{const o=JSON.parse(f.dataset.offers||"null");return o&&o.on?o:null}catch(x){return null}})():null;
const GF=f?(()=>{try{const a=JSON.parse(f.dataset.gifts||"[]");return Array.isArray(a)?a.filter(g=>g&&g.sku):[]}catch(x){return[]}})():[];   // cadeaux offerts avec ce produit (écrits dans la page par admin.py)
/* quantité : 1 à 10 ; le total et « 2 × 329 DH » se mettent à jour */
let qte=1,qSet=()=>{},qOnChange=()=>{},pcSync=()=>{},cartSubmit=null,viaCart=false;   // qSet : fixe la quantité du formulaire · qOnChange : la répercute sur la ligne du panier · pcSync : repeint les boutons « panier » · cartSubmit : commande « tout le panier » depuis la page produit
if(f){const unit=+f.dataset.price,qm=$("#qm"),qp=$("#qp"),qv=$("#qv"),qt=$("#qt"),qs=$("#qs"),MAX=10,ob=$$(".of-o",f),PRE=Math.max(1,Math.min(MAX,+f.dataset.offerPre||1)),rd=n=>String(Math.round(n*100)/100),
  orows=$$(".offb-r"),QX=$$("[data-qx]"),rowQ=[...ob.map(b=>+b.dataset.oq),...orows.map(b=>+b.dataset.offGo)].filter(n=>n>0),ost=$(".offb-s"),sp=$(".stk-p b"),ss=$(".stk-p s"),esc=x=>String(x).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));let touched=false;   // touched : le client a choisi lui-même (alors « ✓ تم اختيارك »)
 const openX=x=>{const o=$("[data-qx-o]",x),z=$(".qx-s",x);if(o)o.hidden=true;if(z)z.hidden=false};   // « تريد كمية أخرى؟ » : le lien laisse la place au sélecteur
 const upd=()=>{const tot=offTotal(OFF,unit,qte),sv=Math.round((unit*qte-tot)*100)/100;
  qv.textContent=qte;qt.textContent=rd(tot)+" DH";qs.hidden=qte<2;if(sv>0)qs.innerHTML='<span dir="rtl">وفّرت <bdi dir="ltr">'+rd(sv)+' DH</bdi></span> · Économie '+rd(sv)+" DH";else qs.textContent=qte+" × "+unit+" DH";qm.disabled=qte<=1;qp.disabled=qte>=MAX;
  ob.forEach(b=>b.setAttribute("aria-checked",String(+b.dataset.oq===qte)));   // l'offre qui correspond à la quantité est cochée (formulaire + carte sous le prix)
  orows.forEach(b=>b.setAttribute("aria-checked",String(+b.dataset.offGo===qte)));
  if(ost){const a=$("b",ost),fr=$("small",ost);   // « اضغط على العرض… » puis « ✓ تم اختيارك : … »
   if(touched){const r=orows.find(b=>+b.dataset.offGo===qte),lb=r?$(".offb-l",r).textContent:qte+" قطع";
    a.innerHTML="✓ تم اختيارك: "+esc(lb)+' · <bdi dir="ltr">'+rd(tot)+" DH</bdi>";if(ost.dataset.f)fr.textContent="Votre choix : "+qte+(qte>1?" pièces":" pièce")+" · "+rd(tot)+" DH";ost.classList.add("picked")}
   else{a.textContent=ost.dataset.a;fr.textContent=ost.dataset.f||"";ost.classList.remove("picked")}}
  if(OFF&&sp){if(sp.dataset.o==null){sp.dataset.o=sp.textContent;if(ss)ss.dataset.o=ss.textContent}   // barre fixe du bas : le total de l'offre choisie (et non plus le prix d'une pièce)
   if(qte>1){sp.textContent=rd(tot)+" DH";if(ss){ss.style.display=sv>0?"":"none";ss.textContent=rd(unit*qte)+" DH"}}else{sp.textContent=sp.dataset.o;if(ss){ss.style.display="";ss.textContent=ss.dataset.o}}};
  QX.forEach(x=>{const v=$("[data-qx-v]",x),m=$("[data-qx-m]",x),p=$("[data-qx-p]",x);if(v)v.textContent=qte;if(m)m.disabled=qte<=1;if(p)p.disabled=stepQ(OFF,qte,1,MAX)===qte;
   if(qte>1&&!rowQ.includes(qte))openX(x)})};   // quantité qui n'est pas une ligne affichée (ex. 6 pièces choisies depuis le panier) : le sélecteur s'ouvre tout seul
 qm.onclick=()=>{if(qte>1){qte--;touched=true;upd();qOnChange()}};qp.onclick=()=>{if(qte<MAX){qte++;touched=true;upd();qOnChange()}};
 ob.forEach(b=>b.onclick=()=>{const n=+b.dataset.oq;if(n>=1&&n<=MAX&&n!==qte){qte=n;touched=true;upd();qOnChange()}});
 orows.forEach(b=>b.onclick=()=>{const n=+b.dataset.offGo;if(n<1||n>MAX)return;const ch=n!==qte;qte=n;touched=true;upd();if(ch)qOnChange();   // la carte « عرض » sous le prix : choisit l'offre (les boutons « اطلبها الآن » juste au-dessus la prennent en compte)
  if(ost){ost.classList.remove("offb-bump");void ost.offsetWidth;ost.classList.add("offb-bump")}});   // boutons « اطلبه الآن / أضفه إلى السلة » (révélés sous « Votre choix ») : amenés à l'écran seulement s'ils sont cachés
 /* « تريد كمية أخرى؟ » : les quantités dont le prix est écrit dans l'admin (« أسعار كل الكميات », jusqu'à 10) mais qui ne sont pas des lignes de la carte.
    Le sélecteur − 6 + passe de quantité écrite en quantité écrite (stepQ) et le prix affiché est EXACTEMENT celui de l'admin. S'il n'y a rien de plus à proposer, le lien n'apparaît pas. */
 QX.forEach(x=>{const A=offQtys(OFF)||[];
  if(!A.some(n=>n>1&&!rowQ.includes(n))){x.hidden=true;return}
  $("[data-qx-o]",x).onclick=()=>{if(qte===1||rowQ.includes(qte)){qte=stepQ(OFF,Math.max(1,...rowQ),1,MAX);touched=true;upd();qOnChange()}openX(x)};   // 1re ouverture : la quantité écrite qui suit la dernière ligne affichée
  $("[data-qx-m]",x).onclick=()=>{const n=stepQ(OFF,qte,-1,MAX);if(n!==qte){qte=n;touched=true;upd();qOnChange()}};
  $("[data-qx-p]",x).onclick=()=>{const n=stepQ(OFF,qte,1,MAX);if(n!==qte){qte=n;touched=true;upd();qOnChange()}}});
 qSet=n=>{n=snapQ(OFF,n,MAX);if(n!==qte){qte=n;upd()}};   // avec des offres : seulement 1 + les quantités écrites
 addEventListener("pageshow",()=>{qte=PRE;touched=false;upd()})}
/* bandeau livraison (haut de la page produit) : le message alterne arabe / français */
{const d=$$("[data-dlv]");if(d.length)setInterval(()=>{if(!document.hidden)d.forEach(e=>e.classList.toggle("fr"))},3800)}
/* « Retour à la boutique » : devient transparent après quelques secondes sans activité, redevient net au toucher / défilement */
{const b=$(".gal-back");if(b){let t;const wake=()=>{b.classList.remove("idle");clearTimeout(t);t=setTimeout(()=>b.classList.add("idle"),2600)};
 ["touchstart","pointerdown","scroll","mousemove","keydown"].forEach(e=>addEventListener(e,wake,{passive:true}));wake()}}
/* ───────── Promo : bandeau défilant + compte à rebours (fin de l'offre = data-end, heure du Maroc) ───────── */
{const els=$$("[data-end]"),end=els.length?Date.parse(els[0].dataset.end):NaN;
 const fit=()=>$$("[data-tick]").forEach(t=>{const w=t.firstElementChild&&t.firstElementChild.getBoundingClientRect().width;if(w)t.style.setProperty("--tk-dur",Math.max(20,Math.round(w/55))+"s")});
 fit();addEventListener("load",fit);if(document.fonts&&document.fonts.ready)document.fonts.ready.then(fit);
 if(!isNaN(end)){const cd=$("[data-cd]"),two=n=>String(n).padStart(2,"0"),u=cd?{d:$("[data-u=d]",cd),h:$("[data-u=h]",cd),m:$("[data-u=m]",cd),s:$("[data-u=s]",cd)}:null;
  const tick=()=>{let s=Math.floor((end-Date.now())/1000);if(s<=0){els.forEach(e=>e.hidden=true);return false}
   if(u){const d=Math.floor(s/86400);s-=d*86400;const h=Math.floor(s/3600);s-=h*3600;const m=Math.floor(s/60);u.d.textContent=two(d);u.h.textContent=two(h);u.m.textContent=two(m);u.s.textContent=two(s-m*60)}return true};
  if(tick()){const t=setInterval(()=>{if(!tick())clearInterval(t)},1000)}}}
/* ───────── Accueil : menu (deux traits) ───────── */
{const m=$("#menu"),b=$("#mbtn");if(m&&b){let tm;
 const set=o=>{clearTimeout(tm);b.setAttribute("aria-expanded",String(o));root.classList.toggle("menu-open",o);
  if(o){m.hidden=false;requestAnimationFrame(()=>requestAnimationFrame(()=>m.classList.add("on")));const x=$(".mp-x",m);if(x)x.focus()}
  else{m.classList.remove("on");tm=setTimeout(()=>{m.hidden=true},280);b.focus()}};
 b.onclick=()=>set(m.hidden);
 m.addEventListener("click",e=>{if(e.target.closest("[data-mclose]"))set(false);else if(e.target.closest("a"))set(false)});
 document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!m.hidden)set(false)})}}
/* ───────── Options (couleur, taille…) : chaque combinaison a son SKU ─────────
   Rien ne se passe pour un produit sans options. Les boutons du haut et ceux du formulaire restent synchronisés. */
let VAR=null;if(f&&f.dataset.var){try{VAR=JSON.parse(f.dataset.var)}catch(x){}}
let pick=[];
const vcur=()=>VAR&&VAR.n.every((_,i)=>pick[i]!=null)?VAR.l.find(v=>!v.o&&v.c.every((x,i)=>x===pick[i]))||null:null;
const vlabel=()=>{const v=vcur();return v?v.c.join(" / "):""};   // ex : « أزرق / L »
let vpaint=()=>{},vreset=()=>{};
if(VAR){
 const radios=$$(".vars input"),thumb=$(".fm-sum img"),first=thumb.getAttribute("src"),vsel=$("#vsel"),grp=e=>+e.closest(".vg").dataset.g;
 const stock=want=>VAR.l.some(v=>!v.o&&want.every((x,i)=>x==null||v.c[i]===x));   // au moins une combinaison disponible ?
 vpaint=()=>{
  radios.forEach(r=>{const i=grp(r),x=r.value,alone=VAR.n.map((_,j)=>j===i?x:null),with_=VAR.n.map((_,j)=>j===i?x:pick[j]);
   r.disabled=!stock(alone);r.parentElement.classList.toggle("no",!r.disabled&&!stock(with_));r.checked=pick[i]===x});
  $$(".vg").forEach(g=>{const i=+g.dataset.g;$(".vg-v",g).textContent=pick[i]||"";if(pick[i]!=null)g.classList.remove("miss")});
  if(vsel){vsel.textContent=vlabel();vsel.hidden=!vsel.textContent}
  let src=first;VAR.i.forEach((m,i)=>{if(pick[i]!=null&&Object.prototype.hasOwnProperty.call(m,pick[i]))src=m[pick[i]][1]});
  if(thumb.getAttribute("src")!==src)thumb.setAttribute("src",src)};
 /* une valeur qui n'a qu'une seule possibilité en stock est choisie d'office ; sinon le client choisit lui-même */
 vreset=()=>{pick=VAR.n.map((_,i)=>{const s=[...new Set(VAR.l.filter(v=>!v.o).map(v=>v.c[i]))];return s.length===1?s[0]:null});vpaint()};
 document.addEventListener("change",e=>{const r=e.target;if(!r.matches||!r.matches(".vars input"))return;
  const i=grp(r);pick[i]=r.value;
  if(!stock(pick))pick.forEach((y,j)=>{if(j!==i&&y!=null&&!stock(VAR.n.map((_,k)=>k===i?pick[i]:k===j?y:null)))pick[j]=null});   // combinaison épuisée : on libère l'autre choix
  if(!stock(pick))pick=pick.map((y,j)=>j===i?y:null);
  vpaint();pcSync();
  const m=VAR.i[i]&&Object.prototype.hasOwnProperty.call(VAR.i[i],r.value)?VAR.i[i][r.value]:null;if(m&&gal&&gal._go)gal._go(m[0])});
 /* envoi sans choix : le navigateur bloque, on montre quoi choisir */
 let told=false;
 f.addEventListener("invalid",e=>{const g=e.target.closest(".vg");if(!g)return;e.preventDefault();g.classList.add("miss");
  if(told)return;told=true;const r=e.target;setTimeout(()=>{told=false;r.focus({preventScroll:true});g.scrollIntoView({block:"center",behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"})})},true);
 vreset();
 addEventListener("pageshow",e=>{if(e.persisted)return;   // retour arrière : le navigateur a pu recocher des boutons
  $$(".vars-fm input:checked").forEach(r=>{pick[grp(r)]=r.value});vpaint();pcSync()});
}
/* Téléphone marocain : on accepte « 06 12 34 56 78 », « +212 6 12… », « 00212… », « 0612-34-56-78 » et les chiffres arabes.
   Le numéro est nettoyé en « 0612345678 » avant la vérification et l'envoi, au lieu d'un message d'erreur obscur. */
const normTel=v=>{let d=String(v??"").replace(/[\u0660-\u0669]/g,c=>c.charCodeAt(0)-1632).replace(/[\u06f0-\u06f9]/g,c=>c.charCodeAt(0)-1776).replace(/\D/g,"");
 if(d.startsWith("00212"))d=d.slice(5);else if(d.startsWith("212"))d=d.slice(3);   // « +212 (0)6… » devient « 06… » grâce au 0 déjà présent
 if(/^[5-7]\d{8}$/.test(d))d="0"+d;   // « 612345678 » (sans le 0)
 return d};
const telOk=v=>/^0[5-7]\d{8}$/.test(v);
const telIn=f&&f.elements.tel;
if(telIn){
 const chk=()=>telIn.setCustomValidity(telOk(normTel(telIn.value))?"":"Numéro invalide, ex : 0612345678 · رقم الهاتف غير صحيح، مثال: 0612345678");
 const clean=()=>{const n=normTel(telIn.value);if(telOk(n)&&n!==telIn.value)telIn.value=n;chk()};
 telIn.addEventListener("input",chk);telIn.addEventListener("change",clean);telIn.addEventListener("blur",clean);
 telIn.addEventListener("paste",()=>setTimeout(clean));
 chk()}

/* Envoi fiable. Le formulaire part vers Google Sheet en mode « no-cors » : le navigateur ne peut pas lire la réponse,
   mais il sait détecter une coupure réseau, un blocage (anti-pub) ou un délai dépassé. Dans ces cas on ne montre PAS « merci » :
   la commande reste gardée sur le téléphone du client, il peut l'envoyer par WhatsApp ou réessayer, et un renvoi automatique
   a lieu à son retour (24 h max). Chaque commande a un identifiant : le script Google ignore un renvoi déjà reçu (aucun doublon). */
const KQ="kq",MAXAGE=864e5;
const qget=()=>{try{const a=JSON.parse(localStorage.getItem(KQ));return Array.isArray(a)?a:[]}catch(x){return[]}};
const qset=a=>{try{localStorage.setItem(KQ,JSON.stringify(a))}catch(x){}};
const qdel=id=>qset(qget().filter(o=>o&&o.id!==id));
const qadd=o=>qset(qget().filter(x=>x&&x.id!==o.id).concat(o));
const post=(url,data)=>{const ac=window.AbortController?new AbortController():null,t=ac?setTimeout(()=>ac.abort(),25000):0;
 return fetch(url,{method:"POST",mode:"no-cors",body:new URLSearchParams(data),signal:ac?ac.signal:undefined}).then(r=>{clearTimeout(t);return r},e=>{clearTimeout(t);throw e})};
const attempt=async o=>{if(window.KPV){qdel(o.id);return true}try{await post(o.url,o.data);qdel(o.id);return true}catch(x){return false}};
const mkId=()=>{const n=new Date(),p=x=>String(x).padStart(2,"0"),r=()=>Math.random().toString(36).slice(2);
 return"K"+String(n.getFullYear()).slice(2)+p(n.getMonth()+1)+p(n.getDate())+(r()+r()).toUpperCase().replace(/[^A-Z0-9]/g,"").slice(0,6).padEnd(6,"0")};
let cur=null,busy=false;   // commande en cours : si le client réessaie la même, elle garde son identifiant
const build=()=>{
 const d=new FormData(f),nom=String(d.get("nom")||"").trim(),tel=normTel(d.get("tel")),ville=String(d.get("ville")||"").trim(),
       v=vcur(),vl=vlabel(),sku=(v&&v.s)||f.dataset.sku||"",   // SKU de la couleur / taille choisie
       sig=[nom,tel,ville,qte,vl,sku].join("|");
 if(cur&&cur.sig===sig)return cur;
 if(cur)qdel(cur.id);   // le client a modifié ses informations : la nouvelle commande remplace l'ancienne
 const tot=offTotal(OFF,+f.dataset.price,qte),base=vl?f.dataset.p+" ("+vl+")":f.dataset.p,name=qte>1?base+" ×"+qte:base,id=mkId(),data={};
 d.forEach((v,k)=>{data[k]=v});   // compatible avec l'ancien script Google : « Produit » = nom ×N, « Prix » = total
 Object.assign(data,{nom,tel,ville,produit:name,prix:tot,qte,sku,prix_unitaire:Math.round(tot/qte*100)/100,date:new Date().toLocaleString("fr-MA"),oid:id});
 if(GF.length){   // une ligne par produit dans le Google Sheet : le produit + chaque cadeau (0 DH, SKU du cadeau)
  data.items=JSON.stringify([{n:base,sku,q:qte,t:tot}].concat(GF.map(g=>({n:"🎁 "+g.n,sku:g.sku,q:1,t:0}))));
  data.sku=[sku||"-"].concat(GF.map(g=>g.sku)).join(" + ");data.produit=name+GF.map(g=>" + 🎁 "+g.n).join("")}
 return cur={id,sig,url:f.dataset.sheet,data,t:Date.now(),name,tot,gifts:GF}};
const ff=$("#ff"),ffwa=$("#ff-wa"),ffr=$("#ff-r");
const waText=o=>["طلب جديد (تعذر إرساله من الموقع)","المنتج: "+o.name,...(o.data.sku?["SKU: "+o.data.sku]:[]),...(o.gifts||[]).map(g=>"🎁 هدية مجانية: "+g.n+" — SKU: "+g.sku),"المجموع: "+o.tot+" DH","الاسم: "+o.data.nom,"الهاتف: "+o.data.tel,"المدينة: "+o.data.ville,"المرجع: "+o.id].join("\n");
const failShow=o=>{ffwa.href="https://wa.me/"+(f.dataset.wa||"")+"?text="+encodeURIComponent(waText(o));ffr.disabled=false;ff.hidden=false;
 ff.scrollIntoView({block:"center",behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"})};
const run=async o=>{
 if(busy)return;busy=true;const b=f.querySelector("button.btn");
 b.disabled=true;b.classList.add("ld");if(ff)ff.hidden=true;
 const ok=await attempt(o);busy=false;
 if(ok){cur=null;
  try{sessionStorage.setItem("kcmd",JSON.stringify({tel:o.data.tel,p:o.name,prix:o.tot,id:o.id,s:(location.pathname.match(/\/p\/([^\/]+)/)||[])[1]||""}))}catch(x){}
  location.href="../../merci/";return}
 b.disabled=false;b.classList.remove("ld");
 if(ff&&ffwa&&ffr)failShow(o);else alert("Erreur, réessayez / حاول مرة أخرى")};
if(f){
 f.onsubmit=e=>{e.preventDefault();
  if(!f.dataset.sheet){alert("Erreur, réessayez / حاول مرة أخرى");return}   // pas de Google Sheet configuré : on n'affiche pas « merci » à tort
  if(VAR&&!vcur()){$$(".vars-fm .vg").forEach((g,i)=>g.classList.toggle("miss",pick[i]==null));return}   // sécurité : jamais de commande sans choix
  if(cartSubmit&&cartMode()){cartSubmit();return}   // le visiteur a un panier : le formulaire commande tout le panier (voir plus bas)
  const o=build();if(!telOk(o.data.tel)){telIn.focus();return}
  telIn.value=o.data.tel;qadd(o);run(o)};   // gardée sur le téléphone AVANT l'envoi
 if(ffr)ffr.onclick=()=>{if(viaCart&&ccur)runCart(ccur,pui());else if(cur)run(cur)};
 addEventListener("online",()=>{if(ff&&!ff.hidden){if(viaCart&&ccur)runCart(ccur,pui());else if(cur)run(cur)}});   // la connexion revient : on réessaie tout de suite
 addEventListener("pageshow",e=>{if(e.persisted){cur=null;ccur=null;cbusy=false;viaCart=false;f.reset();vreset();if(ff)ff.hidden=true;const b=f.querySelector("button.btn");b.disabled=false;b.classList.remove("ld")}});
}
/* petit formulaire dans la carte « عرض » (sous « تريد كمية أخرى؟ ») : mêmes champs que le formulaire du bas, qu'il remplit puis soumet
   (le formulaire du bas reste tel quel : panier, variantes, envoi, page « merci » : tout passe par lui) */
{const boxes=$$("[data-offb-f]");
 if(f&&boxes.length){const K=["nom","tel","ville"],main=f.querySelector("button.btn");
  boxes.forEach(box=>{const ins=K.map(k=>$('[data-mf="'+k+'"]',box)),go=$("[data-mf-go]",box);
   ins.forEach((el,i)=>{const t=f.elements[K[i]];if(!t)return;
    el.addEventListener("input",()=>{el.classList.remove("bad");t.value=el.value});
    t.addEventListener("input",()=>{if(el.value!==t.value)el.value=t.value})});
   f.addEventListener("reset",()=>setTimeout(()=>ins.forEach(el=>{el.value="";el.classList.remove("bad")}),0));
   if(main&&window.MutationObserver)new MutationObserver(()=>{go.disabled=main.disabled;go.classList.toggle("ld",main.classList.contains("ld"))}).observe(main,{attributes:true,attributeFilter:["disabled","class"]});   // le bouton d'ici montre aussi « envoi en cours »
   go.onclick=()=>{
    ins.forEach((el,i)=>{const t=f.elements[K[i]];if(t)t.value=el.value});
    const bad=ins.filter((el,i)=>K[i]==="tel"?!telOk(normTel(el.value)):!el.value.trim());
    ins.forEach(el=>el.classList.toggle("bad",bad.includes(el)));
    if(bad.length){bad[0].focus();return}
    const t=f.elements.tel;if(t){t.value=normTel(ins[1].value);t.dispatchEvent(new Event("input"))}   // le champ du bas revalide son numéro (setCustomValidity)
    if(VAR&&!vcur()){f.dispatchEvent(new Event("submit",{cancelable:true}));const v=$(".vars-fm");if(v)v.scrollIntoView({block:"center",behavior:"smooth"});return}   // couleur / taille à choisir d'abord
    f.requestSubmit?f.requestSubmit():f.dispatchEvent(new Event("submit",{cancelable:true}))}})}}
/* commandes restées en attente (réseau coupé lors d'une visite précédente) : renvoi silencieux, sur toutes les pages */
const flush=()=>window.KPV||qget().forEach(o=>{
 if(!o||!o.id||!o.url||!o.data||Date.now()-o.t>MAXAGE){if(o&&o.id)qdel(o.id);return}
 if((cur&&cur.id===o.id)||(ccur&&ccur.id===o.id))return;attempt(o)});
addEventListener("load",()=>setTimeout(flush,1500));
addEventListener("online",flush);

/* ───────── Panier ─────────
   Le panier reste sur le téléphone du visiteur (localStorage) : pour chaque ligne seulement le produit, l'option choisie et la quantité.
   Les PRIX ne sont jamais pris dans le panier : la page /panier/ relit products.json au moment d'afficher et de commander,
   donc le client voit et paie toujours le prix actuel (et si le prix a changé depuis l'ajout, on le lui dit). */
const CK=window.name.indexOf("kpreview")===0?"kcart-pv":"kcart",QMAX=10,LMAX=30,mxQ=o=>{const A=offQtys(o);return A?A[A.length-1]:QMAX};   // aperçu admin : panier d'essai à part
let ccur=null,cbusy=false;   // commande du panier en cours (voir la page Panier plus bas ; « flush » doit la connaître)
const cget=()=>{try{const o=JSON.parse(localStorage.getItem(CK));if(o&&Array.isArray(o.l))return o.l.filter(x=>x&&typeof x.s==="string"&&x.s&&x.q>0).map(x=>Object.assign({},x,{q:Math.min(QMAX,x.q|0)}))}catch(x){}return[]};
const ckey=l=>l.s+"|"+(l.r||[]).join("\u241f");
const cnum=()=>cget().reduce((a,x)=>a+x.q,0);
const cbadge=()=>{const n=cnum();
 $$("[data-cart-n]").forEach(e=>{e.textContent=n>99?"99+":String(n);e.hidden=!n});
 $$("[data-cart-link]").forEach(a=>a.setAttribute("aria-label",n?`Panier (${n}) / السلة (${n})`:"Panier / السلة"));
 const cb=$("[data-cart-bar]");if(cb){cb.hidden=!n;root.classList.toggle("has-cb",!!n)}};
const cset=l=>{let ok=false;try{const j=JSON.stringify({v:1,l});localStorage.setItem(CK,j);ok=localStorage.getItem(CK)===j}catch(x){}cbadge();return ok};
cbadge();addEventListener("storage",e=>{if(e.key===CK)cbadge()});addEventListener("pageshow",cbadge);
const fmt=n=>String(Math.round(n*100)/100);
const small800=x=>/\.jpe?g$/i.test(x)?x.replace(/\.jpe?g$/i,"-800.jpg"):x;   // miniature légère ; si elle n'existe pas, l'original prend le relais (voir « error » plus bas)
document.addEventListener("error",e=>{const t=e.target;if(t&&t.tagName==="IMG"&&t.dataset.o&&t.getAttribute("src")!==t.dataset.o)t.src=t.dataset.o},true);
let _cat=null,CATMAP=null,CATL=[];   // CATMAP : le catalogue par « slug », une fois chargé
const catalog=()=>_cat||(_cat=fetch(BASE+"products.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw 0;return r.json()}).then(a=>{if(!Array.isArray(a))throw 0;CATMAP=Object.fromEntries(a.map(p=>[p.slug,p]));CATL=a;return a}).catch(e=>{_cat=null;throw e}));
const outAll=p=>!!(p.options&&p.variants&&p.variants.length&&p.variants.every(v=>v.out));
const IC_GIFT='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 11h16v9H4zM3 7h18v4H3zM12 7v13M12 7C9.5 7 7.5 6 7.5 4.3S9.6 2 11 3.4C11.7 4.1 12 5.6 12 7zM12 7c2.5 0 4.5-1 4.5-2.7S14.4 2 13 3.4C12.3 4.1 12 5.6 12 7z"/></svg>';
/* Cadeaux : un produit marqué « كادو » dans l'admin est offert à 0 DH (-100 %) avec les produits choisis. Son SKU (Shipeh, ex. P-SE4415) est celui réglé dans l'admin pour CE produit acheté. */
const gSku=(g,slug)=>{const f=g.gift&&g.gift.for;return String((f&&typeof f==="object"&&f[slug])||(g.gift&&g.gift.sku)||"").trim()};
const giftsFor=(L,slug)=>(L||[]).map(g=>g.gift&&g.slug!==slug&&!g.out&&!outAll(g)&&g.images&&g.images.length&&(g.gift.for===undefined||g.gift.for==="all"||(typeof g.gift.for==="object"&&g.gift.for[slug]!==undefined))?{g,sku:gSku(g,slug)}:null).filter(x=>x&&x.sku);
const IC_OK='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12.5l5 5L20 6.5"/></svg>',IC_GO='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';

/* petite fenêtre de confirmation (bas de l'écran) */
let sh=null,shFrom=null;
const shClose=()=>{if(!sh||sh.hidden)return;sh.hidden=true;root.style.overflow="";if(shFrom&&document.contains(shFrom)&&shFrom.focus)try{shFrom.focus({preventScroll:true})}catch(x){}};
const shOpen=h=>{
 if(!sh){sh=document.createElement("div");sh.className="cs";sh.hidden=true;sh.setAttribute("role","dialog");sh.setAttribute("aria-modal","true");sh.setAttribute("aria-labelledby","cs-t");
  sh.innerHTML='<div class="cs-bd" data-x></div><div class="cs-box"><button type="button" class="cs-x" data-x aria-label="Fermer / إغلاق"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button><div class="cs-in"></div></div>';
  document.body.appendChild(sh);sh.addEventListener("click",e=>{if(e.target.closest("[data-x]"))shClose()});
  document.addEventListener("keydown",e=>{if(e.key==="Escape")shClose()})}
 $(".cs-in",sh).innerHTML=h;shFrom=document.activeElement;sh.hidden=false;root.style.overflow="hidden";
 const g=$("[data-focus]",sh)||$(".cs-go",sh)||$(".cs-x",sh);if(g)g.focus({preventScroll:true})};

/* ───────── Panier : fonctions communes (page produit + page panier) ───────── */
const normS=s=>String(s??"").toLowerCase().normalize("NFD").replace(/[̀-ͯـً-ٰٟ]/g,"").replace(/ى/g,"ي").replace(/ة/g,"ه").replace(/\s+/g," ").trim();
const IC_TR='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12M10 11v5M14 11v5"/></svg>';
const cartMode=()=>cget().length>0;   // le visiteur a déjà des produits dans son panier : tout passe par le panier
const thumbOf=x=>/\.jpe?g$/i.test(x)?x.replace(/(-800)?\.jpe?g$/i,"-120.jpg"):x;   // miniature 120 px (l'original sert de secours, voir « error » plus haut)
/* image d'une ligne du panier : « i » est enregistré à l'ajout ; pour les anciennes lignes on la retrouve dans le catalogue */
const lineImg=l=>{let x=l.i;
 if(!x&&CATMAP&&CATMAP[l.s]){const p=CATMAP[l.s],i=l.im;x=Number.isInteger(i)&&i>=0&&p.images&&p.images[i]&&!isGif(p.images[i])?p.images[i]:(p.images&&p.images.length?cover(p):"")}
 return x?[BASE+thumbOf(x),BASE+x]:[BASE+"assets/icon.png",BASE+"assets/icon.png"]};
const giftBlock=slug=>giftsFor(CATL,slug).map(({g})=>{const x=cover(g),pr=+g.price>0?`<s>${fmt(+g.price)} DH</s>`:"";
 return `<div class="cp-gift"><span class="cg-th"><img src="${esc(BASE+thumbOf(x))}" data-o="${esc(BASE+x)}" alt="" loading="lazy"></span><span class="cg-t"><em><i aria-hidden="true">${IC_GIFT}</i><b dir="rtl">هدية مجانية</b><small>Cadeau offert</small></em><strong dir="auto">${esc(g.name_ar||g.name_fr)}</strong></span><span class="cg-p">${pr}<b>0 DH</b></span></div>`}).join("");
const imgTag=(l,cls)=>{const[s,o]=lineImg(l);return `<img${cls?` class="${cls}"`:""} src="${esc(s)}" data-o="${esc(o)}" alt="">`};
const unitOf=l=>CATMAP&&CATMAP[l.s]&&+CATMAP[l.s].price>0?+CATMAP[l.s].price:+l.p||0;   // prix du jour si le catalogue est chargé, sinon celui de l'ajout (affichage seulement : la commande relit toujours le catalogue)
const nProd=n=>n===1?"منتج واحد":n===2?"منتجان":n<=10?n+" منتجات":n+" منتجاً";
const BAD={gone:["لم يعد هذا المنتج متوفراً في المتجر.","Ce produit n’est plus disponible."],out:["نفد هذا المنتج من المخزون حالياً.","Épuisé pour le moment."],chg:["تغيّرت خيارات هذا المنتج، أضفه من جديد من صفحته.","Ce produit a changé : ajoutez-le à nouveau depuis sa page."]};
/* chaque ligne du panier est comparée au catalogue actuel : prix du jour, produit toujours en vente, option toujours en stock */
const mkRow=(byS,l)=>{const p=byS[l.s];if(p){const n=snapQ(p.offers,l.q,QMAX);if(n!==l.q)l=Object.assign({},l,{q:n})}const r={l,p,st:"ok",v:null};
 if(!p||!p.images||!p.images.length||!(+p.price>0)){r.st="gone";return r}
 if(p.out||outAll(p)){r.st="out";return r}
 const rr=l.r||[];
 if(p.options&&p.variants&&p.variants.length){
  r.v=rr.length===p.options.length?p.variants.find(v=>v.c.length===rr.length&&v.c.every((x,i)=>x===rr[i])):null;
  if(!r.v){r.st="chg";return r}if(r.v.out){r.st="out";return r}
 }else if(rr.length){r.st="chg";return r}
 r.u=+p.price;r.lt=offTotal(p.offers,r.u,l.q);r.sv=Math.round((r.u*l.q-r.lt)*100)/100;r.sku=(r.v&&r.v.sku)||p.sku||l.k||"";return r};
/* commande du panier : une ligne par produit dans le Google Sheet (Shipeh : un même numéro de commande, une ligne par produit) */
const buildCart=(sheet,d,rows)=>{
 const ok=rows.filter(r=>r.st==="ok"),nom=d.nom,tel=d.tel,ville=d.ville,
       items=ok.map(r=>({s:r.l.s,n:r.p.name_fr,lb:r.l.lb||"",q:r.l.q,u:r.u,t:r.lt,sku:r.sku})),
       gl=[];   // cadeaux : chaque produit du panier apporte les siens (0 DH) ; le même cadeau offert deux fois est regroupé
 ok.forEach(r=>giftsFor(CATL,r.l.s).forEach(({g,sku})=>{const x=gl.find(y=>y.s===g.slug&&y.sku===sku);if(x)x.q++;else gl.push({s:g.slug,n:g.name_fr,sku,q:1})}));
 const sig=[nom,tel,ville,JSON.stringify(items.map(i=>[i.s,i.lb,i.q,i.u,i.t])),JSON.stringify(gl.map(x=>[x.s,x.sku,x.q]))].join("|");
 if(ccur&&ccur.sig===sig)return ccur;
 if(ccur)qdel(ccur.id);
 const units=items.reduce((a,i)=>a+i.q,0),tot=Math.round(items.reduce((a,i)=>a+i.t,0)*100)/100,
       nm=i=>(i.lb?i.n+" ("+i.lb+")":i.n)+(i.q>1?" ×"+i.q:""),name=items.map(nm).join(" + "),
       sku0=items.length===1?items[0].sku:items.map(i=>(i.sku||"-")+(i.q>1?"×"+i.q:"")).join(" + "),
       sku=[sku0].concat(gl.map(x=>x.sku+(x.q>1?"×"+x.q:""))).join(" + "),id=mkId(),
       data={nom,tel,ville,produit:name+gl.map(x=>" + 🎁 "+x.n+(x.q>1?" ×"+x.q:"")).join(""),prix:tot,qte:units,sku,prix_unitaire:items.length===1?Math.round(items[0].t/items[0].q*100)/100:"",date:new Date().toLocaleString("fr-MA"),oid:id,lignes:items.length,items:JSON.stringify(items.map(i=>({n:i.lb?i.n+" ("+i.lb+")":i.n,sku:i.sku,q:i.q,t:i.t})).concat(gl.map(x=>({n:"🎁 "+x.n,sku:x.sku,q:x.q,t:0}))))};   // « items » : une ligne par produit dans le Google Sheet (Shipeh) ; les champs ci-dessus restent pour l'ancien script
 return ccur={id,sig,url:sheet,data,t:Date.now(),name,tot,items,units,gifts:gl,
  sum:items.length===1?name:items.length+" produits · "+units+" articles",slugs:[...new Set(items.map(i=>i.s))]}};
const waTextCart=o=>["طلب جديد (تعذر إرساله من الموقع)",...o.items.map(i=>"المنتج: "+(i.lb?i.n+" ("+i.lb+")":i.n)+" ×"+i.q+(i.sku?" — SKU: "+i.sku:"")),...(o.gifts||[]).map(x=>"🎁 هدية مجانية: "+x.n+(x.q>1?" ×"+x.q:"")+" — SKU: "+x.sku),"المجموع: "+o.tot+" DH","الاسم: "+o.data.nom,"الهاتف: "+o.data.tel,"المدينة: "+o.data.ville,"المرجع: "+o.id].join("\n");
const failCart=(o,ui)=>{ui.ffwa.href="https://wa.me/"+ui.wa+"?text="+encodeURIComponent(waTextCart(o));ui.ffr.disabled=false;ui.ff.hidden=false;ui.ff.scrollIntoView({block:"center",behavior:reduce?"auto":"smooth"})};
const runCart=async(o,ui)=>{
 if(cbusy)return;cbusy=true;ui.btn.disabled=true;ui.btn.classList.add("ld");ui.ff.hidden=true;
 const ok=await attempt(o);cbusy=false;
 if(ok){ccur=null;
  try{sessionStorage.setItem("kcmd",JSON.stringify({tel:o.data.tel,p:o.sum,prix:o.tot,id:o.id,ss:o.slugs,s:""}))}catch(x){}
  cset([]);location.href=BASE+"merci/";return}
 ui.btn.disabled=false;ui.btn.classList.remove("ld");failCart(o,ui)};
const pui=()=>({btn:f.querySelector("button.btn"),ff:$("#ff"),ffwa:$("#ff-wa"),ffr:$("#ff-r"),wa:f.dataset.wa||""});

/* ───────── Page produit : panier ─────────
   Panier vide : rien ne change (le formulaire commande ce seul produit).
   « Ajouter au panier » : le bouton devient « تمت الإضافة إلى السلة » (vert) + une corbeille rouge ; la barre fixe du bas montre les miniatures du panier ;
   dès que CE produit est dans le panier, « اضغط هنا لإتمام الطلب » mène à la page panier ; si seul un AUTRE produit y est, on ne voit que « أضفه إلى السلة » ;
   dès que le panier n'est pas vide, le formulaire commande TOUT le panier (un encadré le dit clairement). */
if(f&&$("[data-cart-add]")){
 const slug=f.dataset.slug||(location.pathname.match(/\/p\/([^\/]+)/)||[])[1]||"";
 const rows0=$$("[data-cart-row]"),th=$("[data-stk-th]"),nEl=$("[data-stk-n]"),fc=$("[data-fm-cart]");
 const keyOf=()=>{if(VAR&&!vcur())return null;const v=vcur();return ckey({s:slug,r:v?(v.r||v.c):[]})};   // identifie la ligne du panier de ce produit (+ option choisie)
 const lineNow=()=>{const k=keyOf();return k==null?null:cget().find(y=>ckey(y)===k)||null};
 const needPick=btn=>{   // une option (couleur, taille…) n'est pas choisie : on le montre, rien n'est ajouté
  if(!VAR||vcur())return false;
  $$(".vars .vg").forEach(g=>g.classList.toggle("miss",pick[+g.dataset.g]==null));
  const z=btn.closest(".pinfo")?".vars-top":".vars-fm",g=$(z+" .vg.miss")||$(".vg.miss");
  if(g)g.scrollIntoView({block:"center",behavior:reduce?"auto":"smooth"});
  return true};
 const lineTot=l=>{const p=CATMAP&&CATMAP[l.s];return offTotal(p?p.offers:(l.s===slug?OFF:null),unitOf(l),l.q)};   // total d'une ligne, offre comprise
 const curImg=()=>{const s=($(".fm-sum img")||{}).src||"";return s.indexOf(BASE)===0?s.slice(BASE.length):""};
 const mkItem=()=>{const v=vcur(),it={s:slug,q:qte,r:v?(v.r||v.c):[],lb:vlabel(),k:(v&&v.s)||f.dataset.sku||"",im:-1,p:+f.dataset.price,n:f.dataset.p,i:curImg()};
  if(VAR&&VAR.i)VAR.i.forEach((m,i)=>{if(pick[i]!=null&&Object.prototype.hasOwnProperty.call(m,pick[i]))it.im=m[pick[i]][0]});   // la photo liée à la couleur choisie
  return it};
 /* ajoute ce produit au panier ; renvoie true si le produit est (maintenant) dans le panier */
 const addCur=btn=>{
  if(needPick(btn))return false;
  if(slug==="_pv"){shOpen('<div class="cs-ok"><span class="cs-tick">'+IC_OK+'</span><div><b id="cs-t" dir="rtl">معاينة: لم تتم إضافة شيء إلى السلة</b><small>Aperçu : rien n\'est ajouté au panier</small></div></div>');return false}
  const it=mkItem(),L=cget(),k=ckey(it);
  if(L.some(y=>ckey(y)===k))return true;
  if(L.length>=LMAX){shOpen('<div class="cs-ok cs-bad"><span class="cs-tick">!</span><div><b id="cs-t" dir="rtl">السلة ممتلئة ('+LMAX+' منتجاً كحد أقصى)</b><small>Panier plein ('+LMAX+' produits maximum)</small></div></div><a class="btn cs-go" href="'+BASE+'panier/"><span><b dir="rtl">عرض السلة</b><small>Voir le panier</small></span>'+IC_GO+'</a>');return false}
  L.push(it);
  if(!cset(L)){   // navigation privée stricte, stockage bloqué… : on le dit au lieu de faire croire que c'est ajouté
   shOpen('<div class="cs-ok cs-bad"><span class="cs-tick">!</span><div><b id="cs-t" dir="rtl">تعذر حفظ السلة في هذا المتصفح</b><small>Impossible d’enregistrer le panier sur ce navigateur</small></div></div><p class="cs-n"><span dir="rtl">يمكنك طلب هذا المنتج مباشرة بالضغط على «اطلب الآن».</span><span>Vous pouvez le commander directement avec « Commander ».</span></p><a class="btn cs-go" href="#order" data-x><span><b dir="rtl">اطلب الآن</b><small>Commander</small></span>'+IC_GO+'</a>');return false}
  try{if(window.fbq&&!window.KPV)fbq("track","AddToCart",{content_name:it.n,content_type:"product",value:offTotal(OFF,it.p,it.q),currency:"MAD"},{eventID:"AddToCart."+Date.now().toString(36)+Math.random().toString(36).slice(2,8)})}catch(e){}
  const bc=$(".hb-cart")||$(".kh .ic-btn.cart");if(bc){bc.classList.remove("bump");void bc.offsetWidth;bc.classList.add("bump")}
  return true};

 /* barre fixe : « add » (ajouter) → « ok » (تمت الإضافة، un instant) → « fin » (اضغط هنا لإتمام الطلب, reste affiché) */
 let fl=0,flT=0;
 const paintStk=pop=>{if(!stk||!stk.hasAttribute("data-stk"))return;
  const L=cget(),n=L.length;
  if(!fl){stk.dataset.m=n?"cart":"empty";stk.dataset.s=lineNow()?"fin":"add"}
  nEl.textContent=n>99?"99+":n;
  th.innerHTML=L.slice(-3).map((l,i,a)=>imgTag(l,pop&&i===a.length-1?"pop":"")).join("")};
 /* encadré du formulaire : ce que la commande va contenir */
 const paintFm=()=>{if(!fc)return;
  const L=cget();if(!L.length){fc.hidden=true;return}
  const ln=lineNow(),all=ln?L:L.concat([{s:slug,q:qte,p:+f.dataset.price,i:curImg(),im:-1}]),
        tot=all.reduce((a,l)=>a+lineTot(l),0),n=all.length;
  $("[data-fc-th]",fc).innerHTML=all.slice(-3).map(l=>imgTag(l)).join("");
  $("[data-fc-t]",fc).textContent=ln?"طلبك يشمل كل منتجات سلتك":"طلبك يشمل هذا المنتج مع كل منتجات سلتك";
  $("[data-fc-tf]",fc).textContent=ln?"Votre commande inclut tout votre panier":"Votre commande inclut ce produit et tout votre panier";
  $("[data-fc-n]",fc).textContent=nProd(n);$("[data-fc-nf]",fc).textContent=n+" produit"+(n>1?"s":"");
  $("[data-fc-tot]",fc).textContent=fmt(tot)+" DH";fc.hidden=false};
 /* boutons « Commander » (haut de page, sous « Votre choix », avis) : dès que le panier n'est pas vide, plus de « اطلب الآن » ;
    transition « cinéma » vers « اضغط هنا لإتمام الطلب » (le bouton mène alors au panier) */
  const ctas=[...$$('a.btn[href="#order"]')].filter(a=>!a.closest(".stk")&&!a.classList.contains("btn-out")&&$(".bl",a)).map(a=>{
   const old=$(".bl",a),sw=document.createElement("span"),nw=document.createElement("span"),wipe=document.createElement("u");
   sw.className="cta-sw";nw.className="bl cta-new";old.classList.add("cta-old");wipe.className="cta-wipe";wipe.setAttribute("aria-hidden","true");
   nw.innerHTML='<b dir="rtl">'+(a.dataset.fa||"اضغط هنا لإتمام الطلب")+'</b><small>'+(a.dataset.ff||"Finaliser ma commande")+'</small>';
   a.insertBefore(sw,old);sw.append(old,nw);a.append(wipe);a.classList.add("cta-cine");return a});
  const paintCta=(on,pop)=>ctas.forEach(a=>{
   if((a.dataset.fin==="1")===on)return;
   a.dataset.fin=on?"1":"";clearTimeout(a._t1);clearTimeout(a._t2);a.classList.remove("go");
   if(!on||!pop||reduce){a.classList.toggle("fin",on);return}
   const g=$(".btn-go",a);if(g)a.style.setProperty("--wipe",getComputedStyle(g).backgroundColor);
   void a.offsetWidth;a.classList.add("go");
   a._t1=setTimeout(()=>a.classList.add("fin"),400);a._t2=setTimeout(()=>a.classList.remove("go"),1300)});
  const sync=pop=>{
   const ln=lineNow(),other=cartMode()&&!ln;
   /* un AUTRE produit est dans le panier mais pas celui-ci : aucun bouton « Commander » / « إتمام الطلب » sur cette page, seulement « أضفه إلى السلة » ;
      dès que ce produit est ajouté, les boutons réapparaissent (avec la transition « cinéma » vers « اضغط هنا لإتمام الطلب ») */
   ctas.forEach(a=>a.classList.toggle("cta-off",other));root.classList.toggle("cart-other",other);
   paintCta(!!ln,pop===true);
   $$(".offb").forEach(o=>o.classList.toggle("inc",!!ln));   // produit déjà dans le panier : les boutons sous « Votre choix » restent affichés (état « ajouté »)
  rows0.forEach(r=>r.classList.toggle("in",!!ln));
  root.classList.toggle("has-cart",cartMode());
  if(ln)qSet(ln.q);   // le sélecteur de quantité suit la ligne du panier
  paintStk(pop===true);paintFm();
  if(cartMode()&&!CATMAP)catalog().then(()=>sync(),()=>{})};   // prix du jour + photos des anciennes lignes
 pcSync=()=>sync();
 qOnChange=()=>{const k=keyOf();if(k!=null){const L=cget(),y=L.find(z=>ckey(z)===k);if(y&&y.q!==qte){y.q=qte;cset(L);if(ccur){qdel(ccur.id);ccur=null}}}paintFm()};
 $$("[data-cart-add]").forEach(b=>b.addEventListener("click",()=>{
  const prev=stk&&stk.dataset.m;
  if(!addCur(b))return;
  if(stk&&b.closest(".stk")){   // depuis la barre fixe : petit « film » (ajouté ✓) puis la barre passe en mode panier
   fl=1;stk.dataset.s="ok";if(prev)stk.dataset.m=prev;sync(true);
   clearTimeout(flT);flT=setTimeout(()=>{fl=0;stk.classList.add("morph");sync();setTimeout(()=>stk.classList.remove("morph"),800)},1100)
  }else sync(true)}));
 /* corbeille : on demande confirmation avant de retirer le produit */
 const askRm=from=>{
  shOpen('<div class="cs-ok cs-bad"><span class="cs-tick">'+IC_TR+'</span><div><b id="cs-t" dir="rtl">حذف هذا المنتج من السلة؟</b><small>Retirer ce produit du panier ?</small></div></div>'+
   '<p class="cs-n"><span dir="rtl">الضغط على «حذف» يعني أنك تريد حذف هذا المنتج من السلة.</span><span>En cliquant sur « Supprimer », ce produit sera retiré de votre panier.</span></p>'+
   '<div class="cs-yn"><button type="button" class="cs-del" data-rm-yes>'+IC_TR+'<span><b dir="rtl">حذف</b><small>Supprimer</small></span></button><button type="button" class="cs-no" data-x data-focus><span><b dir="rtl">لا</b><small>Non</small></span></button></div>');
  shFrom=from;
  $("[data-rm-yes]",sh).onclick=()=>{const k=keyOf();if(k!=null){cset(cget().filter(y=>ckey(y)!==k));if(ccur){qdel(ccur.id);ccur=null}}shClose();sync()}};
 $$("[data-cart-rm]").forEach(b=>b.addEventListener("click",()=>askRm(b)));
 /* ce produit est dans le panier : les boutons « اضغط هنا لإتمام الطلب » mènent à la page panier.
    S'il n'y est pas, ces boutons sont cachés (voir sync) : on ne commande jamais un produit que le visiteur n'a pas ajouté lui-même. */
 document.addEventListener("click",e=>{const a=e.target.closest&&e.target.closest('a[href="#order"]');
  if(!a||!lineNow())return;
  e.preventDefault();
  location.href=BASE+"panier/"},true);
 /* formulaire : panier non vide => une seule commande avec tout le panier (+ ce produit s'il n'y était pas) */
 cartSubmit=async()=>{
  const b=f.querySelector("button.btn"),d=new FormData(f),nom=String(d.get("nom")||"").trim(),tel=normTel(d.get("tel")),ville=String(d.get("ville")||"").trim();
  if(!telOk(tel)){telIn.focus();return}
  telIn.value=tel;
  if(!lineNow()&&!addCur(b))return;
  sync();b.disabled=true;b.classList.add("ld");
  let P;try{P=await catalog()}catch(x){b.disabled=false;b.classList.remove("ld");alert("تعذر التحقق من الأسعار الحالية، أعد المحاولة / Impossible de vérifier les prix, réessayez");return}
  const byS=Object.fromEntries(P.map(p=>[p.slug,p])),rows=cget().map(l=>mkRow(byS,l));
  if(!rows.length||rows.some(r=>r.st!=="ok")){b.disabled=false;b.classList.remove("ld");
   shOpen('<div class="cs-ok cs-bad"><span class="cs-tick">!</span><div><b id="cs-t" dir="rtl">بعض منتجات سلتك لم تعد متوفرة</b><small>Certains produits de votre panier ne sont plus disponibles</small></div></div><a class="btn cs-go" href="'+BASE+'panier/"><span><b dir="rtl">راجع سلتك</b><small>Voir le panier</small></span>'+IC_GO+'</a>');return}
  viaCart=true;const o=buildCart(f.dataset.sheet,{nom,tel,ville},rows);qadd(o);runCart(o,pui())};
 addEventListener("pageshow",()=>{if(!fl)sync()});
 addEventListener("storage",e=>{if(e.key===CK&&!fl)sync()});
 sync();
}

/* produits suggérés (bas de la page produit) : même catégorie d'abord, jamais le produit lui-même ni un produit épuisé */
const rel=$("#rel");
if(rel)(async()=>{try{
 const P=await catalog(),sl=rel.dataset.slug,ct=rel.dataset.cat;
 const hs=s=>{let h=7;for(const c of s)h=(h*31+c.charCodeAt(0))|0;return h>>>0};
 const ok=P.filter(p=>p.slug!==sl&&!p.pack&&!p.out&&!outAll(p)&&!(p.gift&&p.gift.hide)&&p.images&&p.images.length).sort((a,b)=>hs(sl+a.slug)-hs(sl+b.slug));
 const L=ok.filter(p=>p.category===ct).concat(ok.filter(p=>p.category!==ct)).slice(0,4);
 if(!L.length)return;
 $("#rel-grid").innerHTML=L.map((p,i)=>{const off=p.old_price>p.price?Math.round((1-p.price/p.old_price)*100):0,o=BASE+cover(p);
  return `<a class="card" style="--i:${i}" href="${BASE}p/${esc(p.slug)}/"><div class="card-img"><img src="${esc(small800(o))}" data-o="${esc(o)}" alt="${esc(p.name_fr)}" loading="lazy" decoding="async">${off?'<span class="badge">PROMO</span>':""}</div><div class="card-b"><h3>${esc(p.name_fr)}</h3><p class="ar" dir="rtl">${esc(p.name_ar)}</p><div class="price"><b>${esc(p.price)} DH</b>${off?`<s>${esc(p.old_price)} DH</s>`:""}</div></div></a>`}).join("");
 rel.hidden=false}catch(x){}})();


/* ───────── باكات ذات صلة (bas des pages) ─────────
   page pack    : les autres packs qui ont au moins un produit en commun avec lui (en stock)
   page produit : les packs qui contiennent ce produit */
const prel=$("[data-prel]");
if(prel)(async()=>{try{
 const P=await catalog(),sl=prel.dataset.slug,me=CATMAP[sl],ids=p=>((p.pack&&p.pack.items)||[]).map(i=>i.s);
 let L;
 if(prel.dataset.kind==="pack"){if(!me)return;const mine=new Set(ids(me)),sh=p=>ids(p).filter(s=>mine.has(s)).length;
  L=P.filter(p=>p.pack&&p.slug!==sl&&!p.out&&p.images&&p.images.length&&sh(p)>0).sort((a,b)=>sh(b)-sh(a)||(b.old_price-b.price)-(a.old_price-a.price))}
 else L=P.filter(p=>p.pack&&!p.out&&p.images&&p.images.length&&ids(p).includes(sl)).sort((a,b)=>(b.old_price-b.price)-(a.old_price-a.price));
 L=L.slice(0,6);if(!L.length)return;
 const by=Object.fromEntries(P.map(p=>[p.slug,p]));
 $("[data-prel-l]",prel).innerHTML=L.map(p=>packCard(p,by,BASE)).join("");$("[data-prel-l]",prel).classList.toggle("pks-few",L.length<3);prel.hidden=false}catch(x){}})();

/* ───────── Page « Panier » ───────── */
const cp=$("#cp");
if(cp)(()=>{
 const g=id=>document.getElementById(id);
 const load=g("cp-load"),empty=g("cp-empty"),err=g("cp-err"),main=g("cp-main"),note=g("cp-note"),list=g("cp-lines"),sub=g("cp-sub"),form=g("cf"),go=g("cp-go"),ff=g("cp-ff"),ffwa=g("cp-ff-wa"),ffr=g("cp-ff-r");
 const SHEET=cp.dataset.sheet,WA=cp.dataset.wa,UI={btn:go,ff,ffwa,ffr,wa:WA};
 const cta=g("cp-cta"),bar=g("cp-bar");   // « اضغط هنا واطلب منتجاتك » : barre fixe en bas de l'écran ; elle disparaît dès que le formulaire est à l'écran
 if(cta)cta.addEventListener("click",e=>{e.preventDefault();form.scrollIntoView({behavior:reduce?"auto":"smooth",block:"start"});
  setTimeout(()=>{try{if(form.elements.nom&&!form.elements.nom.value)form.elements.nom.focus({preventScroll:true})}catch(x){}},reduce?0:500)});
 if(bar&&"IntersectionObserver" in window)new IntersectionObserver(es=>{bar.classList.toggle("away",es[0].isIntersecting)},{rootMargin:"0px 0px -96px 0px"}).observe(form);
 let byS=null,rows=[];
 const img=r=>{const p=r.p;if(!p||!p.images.length)return[BASE+"assets/icon.png",BASE+"assets/icon.png"];const i=r.l.im,x=Number.isInteger(i)&&i>=0&&p.images[i]&&!isGif(p.images[i])?p.images[i]:cover(p);return[BASE+small800(x),BASE+x]};
 const li=r=>{const{l}=r,p=r.p||{name_fr:l.n||l.s,name_ar:"",images:[]},ok=r.st==="ok",[s,o]=img(r),k=esc(ckey(l)),href=BASE+"p/"+esc(l.s)+"/",
   h=esc(normS([p.name_fr,p.name_ar,l.lb,r.sku||l.k].join(" ")));
  return `<li class="cp-l${ok?"":" is-bad"}" data-k="${k}" data-h="${h}"><a class="cp-img" href="${href}" tabindex="-1" aria-hidden="true"><img src="${esc(s)}" data-o="${esc(o)}" alt="" loading="lazy" decoding="async"></a>`+
   `<div class="cp-b"><a class="cp-n" href="${href}" dir="auto">${esc(p.name_fr)}</a><span class="cp-ar" dir="rtl">${esc(p.name_ar)}</span>${l.lb?`<span class="cp-v" dir="auto">${esc(l.lb)}</span>`:""}`+
   (ok?`<div class="cp-pr"><b>${fmt(r.lt)} DH</b>${l.q>1&&!(r.sv>0)?`<small>${l.q} × ${fmt(r.u)} DH</small>`:""}${r.sv>0?`<em class="cp-sv"><span dir="rtl">وفّرت <bdi dir="ltr">${fmt(r.sv)} DH</bdi></span><span>Économie ${fmt(r.sv)} DH</span></em>`:""}</div>${giftBlock(l.s)}`:`<p class="cp-bad"><span dir="rtl">${BAD[r.st][0]}</span><span>${BAD[r.st][1]}</span></p>`)+
   `<div class="cp-act">${ok?`<div class="cp-q" role="group" aria-label="Quantité / الكمية"><button type="button" data-q="-1" aria-label="Moins / أقل"${l.q<=1?" disabled":""}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14"/></svg></button><output aria-live="polite">${l.q}</output><button type="button" data-q="1" aria-label="Plus / أكثر"${l.q>=mxQ(r.p&&r.p.offers)?" disabled":""}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg></button></div>`:"<span></span>"}`+
   `<button type="button" class="cp-rm" data-rm aria-label="Retirer du panier / حذف من السلة">${IC_TR}</button></div></div></li>`};   // corbeille seule, sans texte
 /* recherche DANS le panier (loupe de l'en-tête) */
 const sb=g("cp-sb"),sp=g("cp-srch"),qi=g("cp-q"),qx=g("cp-qx"),nores=g("cp-nores");
 const applyQ=()=>{const t=normS(qi.value).split(" ").filter(Boolean).map(w=>w.length>3&&w.startsWith("ال")?w.slice(2):w);let all=0,shown=0;
  [...list.children].forEach(x=>{all++;const ok=!t.length||t.every(w=>(x.dataset.h||"").includes(w));x.hidden=!ok;if(ok)shown++});
  nores.hidden=!(t.length&&all&&!shown)};
 const sOpen=o=>{sp.hidden=!o;sb.setAttribute("aria-expanded",String(o));
  if(o){sp.scrollIntoView({block:"center",behavior:reduce?"auto":"smooth"});try{qi.focus({preventScroll:true})}catch(x){}}
  else{qi.value="";applyQ();sb.focus()}};
 sb.onclick=()=>sOpen(sp.hidden);qx.onclick=()=>sOpen(false);
 qi.addEventListener("input",applyQ);qi.addEventListener("keydown",e=>{if(e.key==="Escape")sOpen(false)});
 const draw=()=>{
  rows=cget().map(l=>mkRow(byS,l));
  const ok=rows.filter(r=>r.st==="ok"),units=ok.reduce((a,r)=>a+r.l.q,0),tot=Math.round(ok.reduce((a,r)=>a+r.lt,0)*100)/100;
  window.KCART_TOTAL=tot;load.hidden=true;err.hidden=true;
  empty.hidden=rows.length>0;main.hidden=!rows.length;
  if(!rows.length){sub.hidden=true;if(bar)bar.hidden=true;return}
  sub.textContent=ok.length?ok.length+" "+(ok.length>1?"produits":"produit")+" · "+units+" "+(units>1?"articles":"article"):"";sub.hidden=!ok.length;
  list.innerHTML=rows.map(li).join("");applyQ();
  const chg=ok.filter(r=>r.l.p!=null&&+r.l.p!==r.u),bad=rows.length-ok.length,m=[];
  if(chg.length)m.push(`<p><span dir="rtl">تغيّر سعر ${chg.map(r=>"«"+esc(r.p.name_fr)+"»").join("، ")} منذ إضافته إلى السلة. الأسعار المعروضة هنا هي الأسعار الحالية.</span><span>Le prix de ${chg.map(r=>"« "+esc(r.p.name_fr)+" »").join(", ")} a changé depuis l’ajout. Les prix affichés sont les prix actuels.</span></p>`);
  if(bad)m.push(`<p><span dir="rtl">${bad>1?"بعض المنتجات غير متوفرة":"أحد المنتجات غير متوفر"} ولن ${bad>1?"تدخل":"يدخل"} في الطلب. يمكنك حذف${bad>1?"ها":"ه"} من السلة.</span><span>${bad>1?"Certains produits ne sont":"Un produit n’est"} plus disponible${bad>1?"s":""} et ne ser${bad>1?"ont":"a"} pas dans la commande.</span></p>`);
  note.innerHTML=m.join("");note.hidden=!m.length;
  const gfr=g("cp-gf");if(gfr)gfr.hidden=!ok.some(r=>giftsFor(CATL,r.l.s).length);
  g("cp-sub-t").textContent=g("cp-tot").textContent=fmt(tot)+" DH";
  go.disabled=!ok.length;form.classList.toggle("is-off",!ok.length);if(bar)bar.hidden=!ok.length};
 const edit=(k,fn)=>{const L=cget(),i=L.findIndex(x=>ckey(x)===k);if(i<0)return;fn(L,i);cset(L);
  if(ccur){qdel(ccur.id);ccur=null;ff.hidden=true}   // le panier a changé : l'ancienne commande en attente n'est plus la bonne
  draw()};
 list.addEventListener("click",e=>{const b=e.target.closest("button");if(!b||b.disabled)return;const k=b.closest("li").dataset.k;
  if(b.dataset.q)edit(k,(L,i)=>{const p=byS&&byS[L[i].s];L[i].q=stepQ(p&&p.offers,L[i].q,+b.dataset.q,QMAX)});   // avec offres : 1 → 2 → 3… seulement les quantités écrites
  else if(b.hasAttribute("data-rm"))edit(k,(L,i)=>{L.splice(i,1)})});
 const start=async()=>{
  load.hidden=false;err.hidden=true;main.hidden=empty.hidden=true;if(bar)bar.hidden=true;
  if(!cget().length){load.hidden=true;empty.hidden=false;return}
  let P;try{P=await catalog()}catch(x){load.hidden=true;err.hidden=false;return}
  byS=Object.fromEntries(P.map(p=>[p.slug,p]));{const L=cget();let ch=false;L.forEach(l=>{const p=byS[l.s],n=p?snapQ(p.offers,l.q,QMAX):l.q;if(n!==l.q){l.q=n;ch=true}});if(ch)cset(L)}draw()};   // sans le catalogue on ne peut pas garantir les prix : on n'affiche rien de faux et on ne laisse pas commander
 g("cp-retry").onclick=start;
 addEventListener("pageshow",e=>{if(e.persisted)start()});
 addEventListener("storage",e=>{if(e.key===CK&&byS)draw()});
 /* téléphone : même règles que sur la page produit */
 const tin=form.elements.tel;
 const chk=()=>tin.setCustomValidity(telOk(normTel(tin.value))?"":"Numéro invalide, ex : 0612345678 · رقم الهاتف غير صحيح، مثال: 0612345678");
 const clean=()=>{const n=normTel(tin.value);if(telOk(n)&&n!==tin.value)tin.value=n;chk()};
 tin.addEventListener("input",chk);tin.addEventListener("change",clean);tin.addEventListener("blur",clean);tin.addEventListener("paste",()=>setTimeout(clean));chk();
 /* envoi : même chemin fiable que la commande d'un seul produit (identifiant unique, file d'attente sur le téléphone, renvoi automatique, WhatsApp en secours) */
 form.onsubmit=e=>{e.preventDefault();
  if(!SHEET){alert("Erreur, réessayez / حاول مرة أخرى");return}
  if(!rows.some(r=>r.st==="ok"))return;
  const d=new FormData(form),o=buildCart(SHEET,{nom:String(d.get("nom")||"").trim(),tel:normTel(d.get("tel")),ville:String(d.get("ville")||"").trim()},rows);
  if(!telOk(o.data.tel)){tin.focus();return}
  tin.value=o.data.tel;qadd(o);runCart(o,UI)};
 ffr.onclick=()=>{if(ccur)runCart(ccur,UI)};
 addEventListener("online",()=>{if(ccur&&!ff.hidden)runCart(ccur,UI)});
 addEventListener("pageshow",e=>{if(e.persisted){ccur=null;cbusy=false;go.classList.remove("ld");ff.hidden=true}});
 start();
})();

/* ───────── Page « merci » ───────── */
if($(".mx")){
 let o={};try{o=JSON.parse(sessionStorage.getItem("kcmd"))||{}}catch(x){}
 if(o.tel){$("#mx-p").textContent=`${o.p} · ${o.prix} DH`;$("#mx-tel").textContent=o.tel;$("#mx-sum").hidden=false}
 if(o.id&&$("#mx-id")){$("#mx-id").textContent=o.id;$("#mx-idw").hidden=false;$("#mx-sum").hidden=false}   // numéro de commande (à citer si on nous écrit)
 /* autres produits de la boutique (le produit qui vient d'être commandé est exclu) */
 const mm=$("#mx-more");
 if(mm)(async()=>{try{
  const L=(await(await fetch("../products.json",{cache:"no-cache"})).json()).filter(p=>!(o.ss||[o.s]).includes(p.slug)&&!p.pack&&!p.out&&!(p.gift&&p.gift.hide)&&p.images&&p.images.length).slice(0,4);
  if(!L.length)return;
  $("#mx-grid").innerHTML=L.map((p,i)=>{const off=p.old_price>p.price?Math.round((1-p.price/p.old_price)*100):0;
   return `<a class="card" style="--i:${i}" href="../p/${esc(p.slug)}/"><div class="card-img"><img src="../${esc(cover(p))}" alt="${esc(p.name_fr)}" loading="lazy" decoding="async">${off?'<span class="badge">PROMO</span>':""}</div><div class="card-b"><h3>${esc(p.name_fr)}</h3><p class="ar" dir="rtl">${esc(p.name_ar)}</p><div class="price"><b>${esc(p.price)} DH</b>${off?`<s>${esc(p.old_price)} DH</s>`:""}</div></div></a>`}).join("");
  mm.hidden=false}catch(x){}})();
 /* horaires de confirmation : 10 h → 19 h (heure du Maroc). Dans la plage : rien de plus à afficher.
    Avant 10 h : « on vous appelle aujourd'hui après 10 h » · à partir de 19 h : « demain après 10 h » */
 const HRS={from:10,to:19},late=$("#mx-late");
 if(late){
  const mn=(()=>{try{const p=new Intl.DateTimeFormat("en-GB",{timeZone:"Africa/Casablanca",hour:"numeric",minute:"numeric",hourCycle:"h23"}).formatToParts(new Date()),g=t=>+p.find(x=>x.type===t).value;return(g("hour")%24)*60+g("minute")}
   catch(x){const d=new Date();return d.getHours()*60+d.getMinutes()}})();
  const k=mn<HRS.from*60?"today":mn>=HRS.to*60?"tomorrow":"";
  if(k){
   $("b",late).textContent=k==="today"?"سيتم الاتصال بك اليوم بعد الساعة 10 صباحاً لتأكيد الطلبية.":"سيتم الاتصال بك غداً بعد الساعة 10 صباحاً لتأكيد الطلبية.";
   $("small",late).textContent=k==="today"?"Nous vous appellerons aujourd’hui après 10 h pour confirmer votre commande.":"Nous vous appellerons demain après 10 h pour confirmer votre commande.";
   late.hidden=false}
 }
}
})();

/* ───────── Ambiance visuelle (décor seulement : aucun texte) ───────── */
(()=>{
 if(matchMedia("(prefers-reduced-motion:reduce)").matches)return;
 const $=(s,r=document)=>r.querySelector(s),$$=s=>[...document.querySelectorAll(s)],R=(a,b)=>a+Math.random()*(b-a);
 document.documentElement.classList.add("fx");
 const io="IntersectionObserver" in window;
 /* bulles : légères, mises en pause hors écran */
 const small=matchMedia("(max-width:639px)").matches,N=small?9:14;
 [".order",".ft",".hf-in",".mx-hero",".hd"].forEach(sel=>{const h=$(sel);if(!h)return;
  const b=document.createElement("div");b.className="bub";b.setAttribute("aria-hidden","true");
  for(let k=0;k<N;k++){const i=document.createElement("i");
   i.style.cssText=`--x:${R(2,96).toFixed(1)}%;--s:${R(8,26).toFixed(0)}px;--d:${R(9,17).toFixed(1)}s;--w:${(-R(0,14)).toFixed(1)}s;--dx:${R(-26,26).toFixed(0)}px`;b.appendChild(i)}
  h.insertBefore(b,h.firstChild);
  if(io)new IntersectionObserver(es=>b.classList.toggle("on",es[0].isIntersecting)).observe(h);else b.classList.add("on")});
 /* mise au point des photos de la liste des avantages */
 const fe=$$(".feat");
 if(fe.length){if(io){const o=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add("lit");o.unobserve(e.target)}}),{threshold:.3});fe.forEach(f=>o.observe(f))}else fe.forEach(f=>f.classList.add("lit"))}
 /* progression de lecture (page produit) */
 if($(".pfold")){const p=document.createElement("div");p.className="sp";p.setAttribute("aria-hidden","true");document.body.appendChild(p);
  let t=0;const u=()=>{t=0;const m=document.documentElement.scrollHeight-innerHeight;p.style.transform=`scaleX(${m>0?Math.min(1,scrollY/m):0})`};
  addEventListener("scroll",()=>{if(!t)t=requestAnimationFrame(u)},{passive:true});u()}
 /* confettis à l'arrivée sur « merci » (une seule fois par commande) */
 if($(".mx")){let d=false;try{d=sessionStorage.getItem("kcf")==="1";sessionStorage.setItem("kcf","1")}catch(x){}
  try{if(!d){const C=["#ff8a5b","#fff6ea","#ffc7a8","#4f8fb8","#ff9d76"],n=small?34:56;
   for(let k=0;k<n;k++){const c=document.createElement("i");c.className="cf";
    c.style.cssText=`--x:${R(0,100).toFixed(1)}%;--s:${R(5,9).toFixed(0)}px;--c:${C[k%C.length]};--d:${R(2.6,4.4).toFixed(1)}s;--w:${R(0,.9).toFixed(2)}s;--dx:${R(-70,70).toFixed(0)}px;--r:${R(-540,540).toFixed(0)}deg`;
    document.body.appendChild(c);setTimeout(()=>c.remove(),6000)}}}catch(x){}}
 /* « nouvelle commande » : on réarme les confettis */
 document.addEventListener("submit",e=>{if(e.target&&e.target.id==="of"){try{sessionStorage.removeItem("kcf")}catch(x){}}},true);
})();

/* ───────── Meta Pixel (Kaleno) ───────── */
(function(){
  if(window.KPV)return;
  var PID="2196772417588996";
  !function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};
  if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;
  s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');
  fbq('init',PID);
  t('track','PageView');
  /* event_id : indispensable pour que Meta déduplique Pixel + serveur (même nom d'évènement + même event_id). Dernier id de chaque évènement : window.KEID */
  function t(a,e,d,id){try{id=id||e+"."+Date.now().toString(36)+Math.random().toString(36).slice(2,8);(window.KEID=window.KEID||{})[e]=id;fbq(a,e,d||{},{eventID:id});return id}catch(x){}}
  var f=document.getElementById("of");
  /* page produit : ViewContent + InitiateCheckout (1er focus dans le formulaire) */
  if(f){
    var price=+f.dataset.price||0,name=f.dataset.p||"";
    t("track","ViewContent",{content_name:name,content_type:"product",value:price,currency:"MAD"});
    var ic=false;
    f.addEventListener("focusin",function(){if(ic)return;ic=true;t("track","InitiateCheckout",{content_name:name,content_type:"product",value:price,currency:"MAD"})});
  }
  /* page panier : début de commande (1er focus dans le formulaire) */
  var cf=document.getElementById("cf");
  if(cf){var ic2=false;cf.addEventListener("focusin",function(){if(ic2)return;ic2=true;t("track","InitiateCheckout",{content_type:"product",value:+window.KCART_TOTAL||0,currency:"MAD"})})}
  /* page « merci » : commande envoyée -> Purchase (1 seule fois par commande) */
  if(document.querySelector(".mx")){
    var o={};try{o=JSON.parse(sessionStorage.getItem("kcmd"))||{}}catch(x){}
    var done=false;try{done=sessionStorage.getItem("kpx")==="1"}catch(x){}
    if(o.tel&&!done){
      t("track","Purchase",{content_name:o.p||"",content_type:"product",value:+o.prix||0,currency:"MAD"},o.id?"purchase."+o.id:"");
      try{sessionStorage.setItem("kpx","1")}catch(x){}
    }
  }
  /* nouvelle commande : on réarme le Purchase */
  document.addEventListener("submit",function(e){if(e.target&&e.target.id==="of"){try{sessionStorage.removeItem("kpx")}catch(x){}}},true);
})();

/* ANALYTICS-START: ajouté par admin.py depuis Réglages - ne pas modifier à la main */
(function(){
  if(window.KPV)return;   /* aperçu local : aucune statistique */
  var CODE="kaleno";
  /* page produit /p/<slug>/ -> « slug » ; accueil et autres -> « accueil » */
  var m=location.pathname.match(/\/p\/([^\/]+)/),slug=m?m[1]:(/\/panier\//.test(location.pathname)?"panier":"accueil");
  var s=document.createElement("script");s.async=true;s.src="https://gc.zgo.at/count.js";
  s.setAttribute("data-goatcounter","https://"+CODE+".goatcounter.com/count");
  document.head.appendChild(s);
  function ev(name){try{if(window.goatcounter&&window.goatcounter.count)window.goatcounter.count({path:name+"/"+slug,title:name,event:true})}catch(x){}}
  document.addEventListener("click",function(e){
    if(e.target.closest&&e.target.closest("[data-cart-add]"))ev("ajout");   /* clic sur « Ajouter au panier » */
    var a=e.target.closest&&e.target.closest("a[href]");if(!a)return;
    var h=a.getAttribute("href")||"";
    if(h==="#order")ev("cta");                       /* clic sur « Commander / اطلب الآن » */
    else if(h.indexOf("wa.me")>-1)ev("whatsapp");     /* clic sur WhatsApp */
  },true);
  document.addEventListener("submit",function(e){if(e.target&&(e.target.id==="of"||e.target.id==="cf"))ev("commande")},true);   /* commande envoyée (page produit ou panier) */
})();
/* ANALYTICS-END */
