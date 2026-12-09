(async()=>{
const g=document.getElementById("grid");
if(g){const P=await(await fetch("products.json")).json();
 g.innerHTML=P.length?P.map(p=>`<a class="card" href="p/${p.slug}/"><img src="${p.images[0]}" alt=""><h3>${p.name_fr}</h3><div class="ar" dir="rtl">${p.name_ar}</div><span class="pr">${p.price} DH</span></a>`).join(""):"<p>Bientôt : de nouvelles découvertes ✨</p>"}
const f=document.getElementById("of");
if(f)f.onsubmit=async e=>{e.preventDefault();const d=new FormData(f),b=f.querySelector("button");
 d.append("produit",f.dataset.p);d.append("prix",f.dataset.price);d.append("date",new Date().toLocaleString("fr-MA"));
 if(!f.dataset.sheet){location.href=`https://wa.me/${f.dataset.wa}?text=`+encodeURIComponent(`${f.dataset.p}\n${d.get("nom")}\n${d.get("tel")}\n${d.get("adr")}`);return}
 b.disabled=true;try{await fetch(f.dataset.sheet,{method:"POST",mode:"no-cors",body:new URLSearchParams(d)});
  f.innerHTML='<p class="ok">✅ Merci ! Nous vous appelons très bientôt.<br><span dir="rtl">شكراً! سنتصل بك قريباً</span></p>'}
 catch(x){b.disabled=false;alert("Erreur, réessayez / حاول مرة أخرى")}}
})();
