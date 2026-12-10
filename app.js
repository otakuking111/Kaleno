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
 const opts=$$("#catlist .cat-opt"),cat=$("#cat"),cbtn=$("#catbtn"),clist=$("#catlist"),clb=$("#catlb"),cn=$("#catn"),q=$("#q"),panel=$("#srch"),sbtn=$("#sbtn"),S={cat:"all",q:""};
 let P=[];
 const card=p=>{
  const off=p.old_price>p.price?Math.round((1-p.price/p.old_price)*100):0;
  return `<a class="card" href="p/${esc(p.slug)}/"><div class="card-img"><img src="${esc(cover(p))}" alt="${esc(p.name_fr)}" loading="lazy" decoding="async">${off?`<span class="badge">-${off}%</span>`:""}</div>`+
   `<div class="card-b"><h3>${esc(p.name_fr)}</h3><p class="ar" dir="rtl">${esc(p.name_ar)}</p>`+
   `<div class="price"><b>${esc(p.price)} DH</b>${off?`<s>${esc(p.old_price)} DH</s>`:""}</div></div></a>`};
 const render=()=>{
  // mots de la recherche ; on retire « ال » (article arabe) : الكريم → كريم
  const t=norm(S.q).split(" ").filter(Boolean).map(w=>w.length>3&&w.startsWith("ال")?w.slice(2):w);
  const hit=(p,k)=>t.every(w=>p[k].includes(w));
  const L=t.length?P.filter(p=>hit(p,"_h")).sort((a,b)=>hit(b,"_n")-hit(a,"_n")):S.cat==="all"?P:P.filter(p=>p.category===S.cat);
  opts.forEach(o=>o.setAttribute("aria-selected",String(!t.length&&o.dataset.c===S.cat)));
  const cur=opts.find(o=>o.dataset.c===S.cat);clb.textContent=t.length?"Résultats · نتائج":cur.querySelector(".lb").textContent;cn.textContent=t.length?L.length:cur.querySelector(".n").textContent;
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
       prev=$(".gal-nav.prev",gal), next=$(".gal-nav.next",gal);
 let cur=0;
 const padL=()=>parseFloat(getComputedStyle(tr).paddingLeft)||0;
 const mark=i=>{cur=i;
  [dots,th].forEach(g=>g.forEach((b,k)=>b.setAttribute("aria-current",k===i)));
  if(prev)prev.disabled=i===0; if(next)next.disabled=i===sl.length-1;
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
 mark(0);
}

/* ───────── Barre de commande fixe ───────── */
const stk=$(".stk"),cta=$("#cta"),ord=$("#order");
if(stk&&"IntersectionObserver" in window){
 const io=new IntersectionObserver(es=>es.forEach(e=>{
  if(e.target===cta)stk.classList.toggle("show",!e.isIntersecting);
  if(e.target===ord)stk.classList.toggle("away",e.isIntersecting)}),{rootMargin:"0px 0px -12% 0px"});
 if(cta)io.observe(cta); if(ord)io.observe(ord);
}else if(stk)stk.classList.add("show");

/* ───────── Un clic sur une photo mène au formulaire ───────── */
$$(".gal-slide img,.feat-img img").forEach(i=>i.addEventListener("click",()=>{const o=$("#order");if(o)o.scrollIntoView({behavior:"smooth",block:"start"})}));

/* ───────── Commande ───────── */
const f=$("#of");
if(f)f.onsubmit=async e=>{e.preventDefault();
 const d=new FormData(f),b=f.querySelector("button");
 d.append("produit",f.dataset.p);d.append("prix",f.dataset.price);d.append("date",new Date().toLocaleString("fr-MA"));
 if(!f.dataset.sheet){
  location.href=`https://wa.me/${f.dataset.wa}?text=`+encodeURIComponent(`Commande Kaleno\nProduit : ${f.dataset.p} (${f.dataset.price} DH)\nNom : ${d.get("nom")}\nTél : ${d.get("tel")}\nAdresse : ${d.get("adr")}`);return}
 b.disabled=true;
 try{await fetch(f.dataset.sheet,{method:"POST",mode:"no-cors",body:new URLSearchParams(d)});
  f.innerHTML='<p class="ok">✅ Merci ! Nous vous appelons très bientôt.<br><span dir="rtl">شكراً! سنتصل بك قريباً</span></p>'}
 catch(x){b.disabled=false;alert("Erreur, réessayez / حاول مرة أخرى")}};
})();
