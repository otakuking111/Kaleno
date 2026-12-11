(()=>{
const $=(s,r=document)=>r.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const isGif=u=>/\.gif(\?|$)/i.test(u);
const cover=p=>p.images.find(i=>!isGif(i))||p.images[0];   // la grille garde une image fixe (pas de GIF)

/* ───────── Accueil : catégories + recherche (français et arabe) ───────── */
const grid=$("#grid");
if(grid)(async()=>{
 const CATS={gadgets:"Gadgets",cosmetique:"Cosmétique",complements:"Compléments alimentaires","bien-etre":"Bien-être"};
 // normalise : minuscules, sans accents français, sans tashkeel arabe, أ/إ/آ→ا، ى→ي، ة→ه
 const norm=s=>String(s??"").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f\u0640\u064b-\u065f\u0670]/g,"").replace(/ى/g,"ي").replace(/ة/g,"ه").replace(/\s+/g," ").trim();
 const opts=$$("#catlist .cat-opt"),cat=$("#cat"),cbtn=$("#catbtn"),clist=$("#catlist"),clb=$("#catlb"),cn=$("#catn"),ca=$("#catar"),q=$("#q"),panel=$("#srch"),sbtn=$("#sbtn"),S={cat:"all",q:""};
 let P=[];
 const card=(p,i)=>{
  const off=p.old_price>p.price?Math.round((1-p.price/p.old_price)*100):0;
  return `<a class="card" style="--i:${Math.min(i,9)}" href="p/${esc(p.slug)}/"><div class="card-img"><img src="${esc(cover(p))}" alt="${esc(p.name_fr)}" loading="lazy" decoding="async">${off?`<span class="badge">PROMO</span>`:""}</div>`+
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
 }catch(e){grid.innerHTML=`<p class="empty">Chargement impossible. Écrivez-nous sur <a href="https://wa.me/212754093492"><u>WhatsApp</u></a>.</p>`}
})();

/* ───────── Page produit : galerie à faire défiler ───────── */
const gal=$("#gal");
if(gal){
 const tr=$(".gal-track",gal), sl=[...tr.children], dots=$$(".gal-dots button"), th=$$(".gal-thumbs button"),
       prev=$(".gal-nav.prev",gal), next=$(".gal-nav.next",gal), cnt=$(".gal-count b",gal);
 let cur=0;
 const padL=()=>parseFloat(getComputedStyle(tr).paddingLeft)||0;
 const mark=i=>{cur=i;
  [dots,th].forEach(g=>g.forEach((b,k)=>b.setAttribute("aria-current",k===i)));
  if(prev)prev.disabled=i===0; if(next)next.disabled=i===sl.length-1; if(cnt)cnt.textContent=i+1; arm();
  const t=th[i]; if(t&&t.offsetParent&&t.parentElement.scrollWidth>t.parentElement.clientWidth)t.parentElement.scrollTo({left:t.offsetLeft-t.parentElement.clientWidth/2+t.clientWidth/2,behavior:"smooth"})};
 const go=i=>{i=Math.max(0,Math.min(sl.length-1,i));tr.scrollTo({left:sl[i].offsetLeft-padL(),behavior:"smooth"})};
 let raf;
 tr.addEventListener("scroll",()=>{cancelAnimationFrame(raf);raf=requestAnimationFrame(()=>{
  const x=tr.scrollLeft,p=padL();let best=0,d=1e9;
  sl.forEach((s,i)=>{const k=Math.abs(s.offsetLeft-p-x);if(k<d){d=k;best=i}});
  if(x>=tr.scrollWidth-tr.clientWidth-2)best=sl.length-1;
  if(best!==cur)mark(best)})},{passive:true});
 dots.forEach((b,i)=>b.onclick=()=>go(i)); th.forEach((b,i)=>b.onclick=()=>go(i));
 if(prev)prev.onclick=()=>go(cur-1); if(next)next.onclick=()=>go(cur+1);
 tr.addEventListener("keydown",e=>{if(e.key==="ArrowRight"){e.preventDefault();go(cur+1)}if(e.key==="ArrowLeft"){e.preventDefault();go(cur-1)}});
 /* défilement automatique très doux (téléphone/tablette) : s'arrête dès que le visiteur touche la galerie,
    se met en pause hors écran / onglet masqué, et reste coupé si « réduire les animations » est activé */
 const AP=3800,small=matchMedia("(max-width:899px)");
 let tm=0,seen=true,stopped=sl.length<2||matchMedia("(prefers-reduced-motion:reduce)").matches;
 function arm(){clearTimeout(tm);if(stopped||!seen||document.hidden||!small.matches)return;tm=setTimeout(()=>go(cur>=sl.length-1?0:cur+1),AP)}
 const stop=()=>{stopped=true;clearTimeout(tm);gal.classList.remove("auto","paused")};
 if(!stopped){
  gal.style.setProperty("--ap",AP+"ms");gal.classList.add("auto");
  ["pointerdown","keydown","wheel"].forEach(ev=>gal.addEventListener(ev,stop,{passive:true,once:true}));
  document.addEventListener("visibilitychange",()=>{gal.classList.toggle("paused",document.hidden||!seen);arm()});
  if("IntersectionObserver" in window)new IntersectionObserver(es=>{seen=es[0].isIntersecting;gal.classList.toggle("paused",!seen||document.hidden);arm()},{threshold:.55}).observe(gal);
 }
 mark(0);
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
 const show=i=>{idx=(i+n)%n;im.src=imgs[idx].currentSrc||imgs[idx].src;im.alt=imgs[idx].alt;cnt.textContent=n>1?`${idx+1} / ${n}`:"";s=1;tx=ty=0;apply()};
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
 const io=new IntersectionObserver(es=>{es.forEach(e=>{
  if(e.target===cta)stk.classList.toggle("show",!e.isIntersecting);
  else vus[e.isIntersecting?"add":"delete"](e.target)});
  stk.classList.toggle("away",vus.size>0)},{rootMargin:"0px 0px -12% 0px"});
 [cta,$(".order"),$(".ft")].forEach(x=>x&&io.observe(x));
}else if(stk)stk.classList.add("show");

/* ───────── Un clic sur une photo mène au formulaire ───────── */
/* « اطلب الآن » : on descend au formulaire, le champ « nom » monte en haut de l'écran (téléphone) et reçoit le curseur.
   Un clic sur une photo (hors galerie) : on descend simplement au formulaire, sans clavier. */
const reduce=matchMedia("(prefers-reduced-motion:reduce)").matches;
const goOrder=()=>{const fm=$("#of");if(!fm)return false;
 /* on descend au formulaire SANS clavier, et on le cadre pour qu'on le voie en entier (centré ; s'il est plus haut que l'écran, on part de son titre) */
 const r=fm.getBoundingClientRect(),H=window.visualViewport?visualViewport.height:innerHeight,top=scrollY+r.top;
 const y=r.height+24<=H?top-(H-r.height)/2:top-12;
 scrollTo({top:Math.max(0,Math.round(y)),behavior:reduce?"auto":"smooth"});return true};
document.addEventListener("click",e=>{const a=e.target.closest&&e.target.closest('a[href="#order"]');if(a&&goOrder())e.preventDefault()});
$$(".feat-img img").forEach(i=>i.addEventListener("click",()=>goOrder()));

/* ───────── Apparition douce au défilement ───────── */
if("IntersectionObserver" in window&&!matchMedia("(prefers-reduced-motion:reduce)").matches){
 const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target)}}),{rootMargin:"0px 0px -8% 0px",threshold:.06});
 $$(".pdesc,.feat,.fm").forEach(el=>{if(el.getBoundingClientRect().top>innerHeight*.95){el.classList.add("rv");io.observe(el)}});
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
 const a=$("#avf"),o=$("#of");
 a.onsubmit=async e=>{e.preventDefault();
  const d=new FormData(a),b=a.querySelector("button"),nom=d.get("nom").trim(),txt=d.get("avis").trim();
  if(!nom||!txt||d.get("site_web"))return;
  if(!o.dataset.sheet){alert("Erreur, réessayez / حاول مرة أخرى");return}   // pas de Google Sheet configuré : rien n'est envoyé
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
const send=async()=>{
 const d=new FormData(f),b=f.querySelector("button.btn");
 const tot=f.dataset.price*qte;   // compatible avec l'ancien script Google : « Produit » = nom ×N, « Prix » = total
 d.append("produit",qte>1?f.dataset.p+" ×"+qte:f.dataset.p);d.append("prix",tot);d.append("qte",qte);d.append("sku",f.dataset.sku||"");d.append("prix_unitaire",f.dataset.price);d.append("date",new Date().toLocaleString("fr-MA"));
 b.disabled=true;b.classList.add("ld");
 try{await fetch(f.dataset.sheet,{method:"POST",mode:"no-cors",body:new URLSearchParams(d)});
  try{sessionStorage.setItem("kcmd",JSON.stringify({tel:d.get("tel"),p:qte>1?f.dataset.p+" ×"+qte:f.dataset.p,prix:tot}))}catch(x){}
  location.href="../../merci/"}
 catch(x){b.disabled=false;b.classList.remove("ld");alert("Erreur, réessayez / حاول مرة أخرى")}};
/* « نحن نتعامل مع الزبائن الجادين فقط » : message affiché APRÈS remplissage du formulaire, avant l'envoi */
const cf=$("#cf");
if(f)f.onsubmit=e=>{e.preventDefault();
 if(!f.dataset.sheet){alert("Erreur, réessayez / حاول مرة أخرى");return}   // pas de Google Sheet configuré : on n'affiche pas « merci » à tort
 if(!cf){send();return}
 let opener=document.activeElement;
 const yes=$("#cf-yes"),no=$("#cf-no"),sum=$("#cf-sum");
 const close=(back=true)=>{cf.hidden=true;document.documentElement.style.overflow="";document.removeEventListener("keydown",key);if(back&&opener&&opener.focus)opener.focus()};
 const key=ev=>{if(ev.key==="Escape")close();
  else if(ev.key==="Tab"){const a=document.activeElement;if(ev.shiftKey&&a===yes){ev.preventDefault();no.focus()}else if(!ev.shiftKey&&a===no){ev.preventDefault();yes.focus()}}};
 sum.textContent=(qte>1?f.dataset.p+" ×"+qte:f.dataset.p)+" · "+f.dataset.price*qte+" DH";
 yes.onclick=()=>{close(false);send()};no.onclick=()=>close();cf.onclick=ev=>{if(ev.target===cf)close()};
 cf.hidden=false;document.documentElement.style.overflow="hidden";document.addEventListener("keydown",key);yes.focus()};
if(f)addEventListener("pageshow",e=>{if(e.persisted){f.reset();const b=f.querySelector("button.btn");b.disabled=false;b.classList.remove("ld")}});

/* ───────── Page « merci » ───────── */
if($(".mx")){
 let o={};try{o=JSON.parse(sessionStorage.getItem("kcmd"))||{}}catch(x){}
 if(o.tel){$("#mx-p").textContent=`${o.p} · ${o.prix} DH`;$("#mx-tel").textContent=o.tel;$("#mx-sum").hidden=false}
}
})();

/* ───────── Meta Pixel (Kaleno) ───────── */
(function(){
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
