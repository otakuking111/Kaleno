(()=>{
const $=(s,r=document)=>r.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const isGif=u=>/\.gif(\?|$)/i.test(u);
const cover=p=>p.images.find(i=>!isGif(i))||p.images[0];   // la grille garde une image fixe (pas de GIF)

/* ───────── Accueil : grille des produits ───────── */
const grid=$("#grid");
if(grid)(async()=>{
 try{
  const P=await(await fetch("products.json",{cache:"no-cache"})).json();
  grid.dataset.n=Math.min(P.length,2);   // 1 seul produit → grande carte mise en avant
  grid.innerHTML=P.length?P.map(p=>{
   const off=p.old_price>p.price?Math.round((1-p.price/p.old_price)*100):0;
   return `<a class="card" href="p/${esc(p.slug)}/"><div class="card-img"><img src="${esc(cover(p))}" alt="${esc(p.name_fr)}" loading="lazy" decoding="async">${off?`<span class="badge">-${off}%</span>`:""}</div>`+
    `<div class="card-b"><h3>${esc(p.name_fr)}</h3><p class="ar" dir="rtl">${esc(p.name_ar)}</p>`+
    `<div class="price"><b>${esc(p.price)} DH</b>${off?`<s>${esc(p.old_price)} DH</s>`:""}</div>`+
    `<span class="btn">Commander / اطلب الآن</span></div></a>`}).join("")
   :`<p class="empty">Bientôt : de nouvelles découvertes ✨</p>`;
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
