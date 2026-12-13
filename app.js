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

/* ───────── Accueil : catégories + recherche (français et arabe) ───────── */
const grid=$("#grid");
if(grid)(async()=>{
 const CATS=Object.fromEntries($$("#catlist .cat-opt").filter(o=>o.dataset.c!=="all").map(o=>[o.dataset.c,o.querySelector(".nm").firstChild.textContent]));   // liste générée depuis categories.json
 // normalise : minuscules, sans accents français, sans tashkeel arabe, أ/إ/آ→ا، ى→ي، ة→ه
 const norm=s=>String(s??"").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f\u0640\u064b-\u065f\u0670]/g,"").replace(/ى/g,"ي").replace(/ة/g,"ه").replace(/\s+/g," ").trim();
 const opts=$$("#catlist .cat-opt"),cat=$("#cat"),cbtn=$("#catbtn"),clist=$("#catlist"),clb=$("#catlb"),cn=$("#catn"),ca=$("#catar"),q=$("#q"),panel=$("#srch"),sbtn=$("#sbtn"),S={cat:"all",q:""};
 let P=[];
 const card=(p,i)=>{
  const off=p.old_price>p.price?Math.round((1-p.price/p.old_price)*100):0;
  return `<a class="card${p.out?" is-out":""}" style="--i:${Math.min(i,9)}" href="p/${esc(p.slug)}/"><div class="card-img"><img src="${esc(cover(p))}" alt="${esc(p.name_fr)}" loading="lazy" decoding="async">${p.out?`<span class="badge out">نافد</span>`:off?`<span class="badge">PROMO</span>`:""}</div>`+
   `<div class="card-b"><h3>${esc(p.name_fr)}</h3><p class="ar" dir="rtl">${esc(p.name_ar)}</p>`+
   `<div class="price"><b>${esc(p.price)} DH</b>${off?`<s>${esc(p.old_price)} DH</s>`:""}</div></div></a>`};
 const render=()=>{
  // mots de la recherche ; on retire « ال » (article arabe) : الكريم → كريم
  const t=norm(S.q).split(" ").filter(Boolean).map(w=>w.length>3&&w.startsWith("ال")?w.slice(2):w);
  const hit=(p,k)=>t.every(w=>p[k].includes(w));
  const L=t.length?P.filter(p=>hit(p,"_h")).sort((a,b)=>hit(b,"_n")-hit(a,"_n")):S.cat==="all"?P:P.filter(p=>p.category===S.cat);
  opts.forEach(o=>o.setAttribute("aria-selected",String(!t.length&&o.dataset.c===S.cat)));
  const cur=opts.find(o=>o.dataset.c===S.cat);clb.textContent=t.length?"Résultats":cur.querySelector(".nm").firstChild.textContent;ca.textContent=t.length?"نتائج":cur.querySelector("small").textContent;cn.textContent=t.length?L.length:cur.querySelector(".n").textContent;
  grid.innerHTML=L.length?L.map(card).join(""):`<p class="empty">${t.length?"Aucun résultat · لا توجد نتائج":"Bientôt · قريباً"}</p>`};
 const closeSearch=()=>{panel.hidden=true;sbtn.setAttribute("aria-expanded","false");q.value="";S.q="";render()};
 try{
  P=await(await fetch("products.json",{cache:"no-cache"})).json();
  P.sort((a,b)=>!!a.out-!!b.out);   // les produits épuisés passent à la fin
  P.forEach(p=>{p._n=norm([p.name_fr,p.name_ar,CATS[p.category]].join(" "));   // noms + catégorie
   p._h=norm([p._n,p.desc,...(p.features||[]).map(f=>f.t)].join(" "))});     // + description (résultats moins prioritaires)
  const menu=o=>{clist.hidden=!o;cbtn.setAttribute("aria-expanded",String(o))};
  opts.forEach(c=>{c.querySelector(".n").textContent=c.dataset.c==="all"?P.length:P.filter(p=>p.category===c.dataset.c).length;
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
    entre l'en-tête / le bandeau et le bouton « Commander » (jamais plus haute que large) */
 const fitBox=matchMedia("(max-width:639px)");
 const svh=()=>{try{if(window.CSS&&CSS.supports("height","100svh")){const e=document.createElement("div");e.style.cssText="position:fixed;top:0;left:0;width:0;height:100svh;visibility:hidden;pointer-events:none";document.body.appendChild(e);const h=e.offsetHeight;e.remove();if(h)return h}}catch(x){}return innerHeight};
 const offIn=(el,root)=>{let y=0;while(el&&el!==root){y+=el.offsetTop;el=el.offsetParent}return y};   // offsetTop cumulé (un parent animé devient offsetParent)
 /* hauteur réellement visible : on prend la plus petite des deux mesures (dans le navigateur d'Instagram « svh » peut être trop grand) */
 const visH=()=>Math.min(svh(),innerHeight||1e9);
 const fit=()=>{const pi=$(".pinfo"),cta=$("#cta");
  if(!fitBox.matches||!pi||!cta){gal.style.removeProperty("--gh");return}
  if(typing())return;   // clavier ouvert : on ne bouge pas la page pendant la saisie
  const above=($(".top")||{offsetHeight:0}).offsetHeight+($(".dstrip")||{offsetHeight:0}).offsetHeight,
        ov=-(parseFloat(getComputedStyle(pi).marginTop)||0),
        sb=$(".stk"),pp=$(".pp"),
        /* mode compact : la barre fixe porte le bouton « Commander » ; la photo laisse seulement la place du prix + de cette barre */
        need=root.classList.contains("cmp")&&sb&&pp?offIn(pp,pi)+pp.offsetHeight+sb.offsetHeight+8-ov:offIn(cta,pi)+cta.offsetHeight+14-ov,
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
const goOrder=()=>{const fm=$("#of");if(!fm)return false;
 /* on descend au formulaire SANS clavier, et on le cadre pour qu'on le voie en entier (centré ; s'il est plus haut que l'écran, on part de son titre) */
 const r=fm.getBoundingClientRect(),H=window.visualViewport?visualViewport.height:innerHeight,top=scrollY+r.top;
 const pad=root.classList.contains("cmp")?6:24;   // petit écran : on garde chaque pixel pour que tout le formulaire reste visible
 const y=r.height+pad<=H?top-(H-r.height)/2:top-(pad>6?12:4);
 scrollTo({top:Math.max(0,Math.round(y)),behavior:reduce?"auto":"smooth"});return true};
document.addEventListener("click",e=>{const a=e.target.closest&&e.target.closest('a[href="#order"]');if(a&&goOrder())e.preventDefault()});
$$(".feat-img img,.feat-img video").forEach(i=>i.addEventListener("click",()=>goOrder()));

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
/* quantité : 1 à 10 ; le total et « 2 × 329 DH » se mettent à jour */
let qte=1;
if(f){const unit=+f.dataset.price,qm=$("#qm"),qp=$("#qp"),qv=$("#qv"),qt=$("#qt"),qs=$("#qs"),MAX=10;
 const upd=()=>{qv.textContent=qte;qt.textContent=unit*qte+" DH";qs.hidden=qte<2;qs.textContent=qte+" × "+unit+" DH";qm.disabled=qte<=1;qp.disabled=qte>=MAX};
 qm.onclick=()=>{if(qte>1){qte--;upd()}};qp.onclick=()=>{if(qte<MAX){qte++;upd()}};
 addEventListener("pageshow",()=>{qte=1;upd()})}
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
  vpaint();
  const m=VAR.i[i]&&Object.prototype.hasOwnProperty.call(VAR.i[i],r.value)?VAR.i[i][r.value]:null;if(m&&gal&&gal._go)gal._go(m[0])});
 /* envoi sans choix : le navigateur bloque, on montre quoi choisir */
 let told=false;
 f.addEventListener("invalid",e=>{const g=e.target.closest(".vg");if(!g)return;e.preventDefault();g.classList.add("miss");
  if(told)return;told=true;const r=e.target;setTimeout(()=>{told=false;r.focus({preventScroll:true});g.scrollIntoView({block:"center",behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"})})},true);
 vreset();
 addEventListener("pageshow",e=>{if(e.persisted)return;   // retour arrière : le navigateur a pu recocher des boutons
  $$(".vars-fm input:checked").forEach(r=>{pick[grp(r)]=r.value});vpaint()});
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
 const chk=()=>telIn.setCustomValidity(telOk(normTel(telIn.value))?"":"رقم الهاتف غير صحيح، مثال: 0612345678 · Numéro invalide, ex : 0612345678");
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
 const tot=f.dataset.price*qte,base=vl?f.dataset.p+" ("+vl+")":f.dataset.p,name=qte>1?base+" ×"+qte:base,id=mkId(),data={};
 d.forEach((v,k)=>{data[k]=v});   // compatible avec l'ancien script Google : « Produit » = nom ×N, « Prix » = total
 Object.assign(data,{nom,tel,ville,produit:name,prix:tot,qte,sku,prix_unitaire:f.dataset.price,date:new Date().toLocaleString("fr-MA"),oid:id});
 if(vl)data.variante=vl;
 return cur={id,sig,url:f.dataset.sheet,data,t:Date.now(),name,tot}};
const ff=$("#ff"),ffwa=$("#ff-wa"),ffr=$("#ff-r");
const waText=o=>["طلب جديد (تعذر إرساله من الموقع)","المنتج: "+o.name,...(o.data.variante?["SKU: "+o.data.sku]:[]),"المجموع: "+o.tot+" DH","الاسم: "+o.data.nom,"الهاتف: "+o.data.tel,"المدينة: "+o.data.ville,"المرجع: "+o.id].join("\n");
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
  const o=build();if(!telOk(o.data.tel)){telIn.focus();return}
  telIn.value=o.data.tel;qadd(o);run(o)};   // gardée sur le téléphone AVANT l'envoi
 if(ffr)ffr.onclick=()=>{if(cur)run(cur)};
 addEventListener("online",()=>{if(cur&&ff&&!ff.hidden)run(cur)});   // la connexion revient : on réessaie tout de suite
 addEventListener("pageshow",e=>{if(e.persisted){cur=null;busy=false;f.reset();vreset();if(ff)ff.hidden=true;const b=f.querySelector("button.btn");b.disabled=false;b.classList.remove("ld")}});
}
/* commandes restées en attente (réseau coupé lors d'une visite précédente) : renvoi silencieux, sur toutes les pages */
const flush=()=>window.KPV||qget().forEach(o=>{
 if(!o||!o.id||!o.url||!o.data||Date.now()-o.t>MAXAGE){if(o&&o.id)qdel(o.id);return}
 if(cur&&cur.id===o.id)return;attempt(o)});
addEventListener("load",()=>setTimeout(flush,1500));
addEventListener("online",flush);

/* ───────── Page « merci » ───────── */
if($(".mx")){
 let o={};try{o=JSON.parse(sessionStorage.getItem("kcmd"))||{}}catch(x){}
 if(o.tel){$("#mx-p").textContent=`${o.p} · ${o.prix} DH`;$("#mx-tel").textContent=o.tel;$("#mx-sum").hidden=false}
 if(o.id&&$("#mx-id")){$("#mx-id").textContent=o.id;$("#mx-idw").hidden=false;$("#mx-sum").hidden=false}   // numéro de commande (à citer si on nous écrit)
 /* autres produits de la boutique (le produit qui vient d'être commandé est exclu) */
 const mm=$("#mx-more");
 if(mm)(async()=>{try{
  const L=(await(await fetch("../products.json",{cache:"no-cache"})).json()).filter(p=>p.slug!==o.s&&!p.out&&p.images&&p.images.length).slice(0,4);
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
  fbq('track','PageView');
  function t(){try{fbq.apply(null,arguments)}catch(x){}}
  var f=document.getElementById("of");
  /* page produit : ViewContent + InitiateCheckout (1er focus dans le formulaire) */
  if(f){
    var price=+f.dataset.price||0,name=f.dataset.p||"";
    t("track","ViewContent",{content_name:name,content_type:"product",value:price,currency:"MAD"});
    var ic=false;
    f.addEventListener("focusin",function(){if(ic)return;ic=true;t("track","InitiateCheckout",{content_name:name,content_type:"product",value:price,currency:"MAD"})});
  }
  /* page « merci » : commande envoyée -> Purchase (1 seule fois par commande) */
  if(document.querySelector(".mx")){
    var o={};try{o=JSON.parse(sessionStorage.getItem("kcmd"))||{}}catch(x){}
    var done=false;try{done=sessionStorage.getItem("kpx")==="1"}catch(x){}
    if(o.tel&&!done){
      t("track","Purchase",{content_name:o.p||"",content_type:"product",value:+o.prix||0,currency:"MAD"});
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
})();
/* ANALYTICS-END */
