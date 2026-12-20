// Mets un mot de passe long ICI, uniquement dans l'éditeur Apps Script (ce fichier du site est public).
const KEY="";
// En-têtes du 1er onglet : les 7 premières colonnes gardent leur place (l'admin les lit par position). Name, Phone, City, Order ID, SKU, Quantity, Total = colonnes exigées par Shipeh.
const HEAD=["Date","Produit","Prix","Name","Phone","Address","Statut","City","Order ID","SKU","Quantity","Total"];
const safe=v=>{v=String(v||"");return /^[=+\-@]/.test(v)?"'"+v:v};
const out=o=>ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
/* ───── Shipeh (userscript → ici → admin local) : 2 onglets ajoutés, le 1er onglet et « Avis » ne sont jamais touchés ───── */
const SHP_L=["No","Status","Reason","Name","City","Phone","Product","Qty","COD","Date","FirstSeen","LastChange","LastSeen","Init"];
const SHP_W=["Key","Kind","Date","Order","Detail","Product","Amount","FirstSeen","Init"];
function shpTab(ss,name,head){
  const s=ss.getSheetByName(name)||ss.insertSheet(name,ss.getSheets().length);
  if(s.getLastRow()==0) s.getRange(1,1,1,head.length).setValues([head]);
  return s;
}
// آخر صف مستعمل في العمود A فقط (خلايا الرصيد في J:K لا تُحسب)
function shpLast(s){ const n=s.getLastRow(); if(n<1) return 0; const v=s.getRange(1,1,n,1).getValues(); let i=v.length; while(i>0&&v[i-1][0]==="") i--; return i; }
const shpT=(a,m)=>String(a==null?"":a).slice(0,m||200);
function shpPut(s,row,vals){ const r=s.getRange(row,1,vals.length,vals[0].length); r.setNumberFormat("@"); r.setValues(vals); }
function shpMeta(ss,cell,val){ const s=shpTab(ss,"ShipehWallet",SHP_W), c=s.getRange(cell); c.setNumberFormat("@"); c.setValue(String(val)); }
// Leads : une ligne par numéro de commande Shipeh (upsert). L'état brut est gardé tel quel ; LastChange ne bouge que si le statut change.
function shpLeads(ss,L,now){
  const s=shpTab(ss,"Shipeh",SHP_L), n=s.getLastRow(), W=SHP_L.length;
  const v=n>1?s.getRange(2,1,n-1,W).getValues().map(r=>r.map(String)):[];
  const init=v.length==0, idx={}; v.forEach((r,i)=>{idx[r[0]]=i});
  const add=[]; let chg=0;
  L.forEach(l=>{
    const no=String(l.no||"").replace(/\D/g,""); if(!no) return;
    const f=[no,shpT(l.status,60),shpT(l.reason,200),shpT(l.name,80),shpT(l.city,60),shpT(l.phone,30),shpT(l.product,200),String(parseInt(l.qty,10)||1),String(Number(l.cod)||0),shpT(l.date,30)];
    if(idx[no]===undefined){ idx[no]=v.length+add.length; add.push(f.concat([now,now,now,init?"1":""])); return; }
    const i=idx[no]; if(i>=v.length){ const r=add[i-v.length]; for(let k=1;k<10;k++) r[k]=f[k]; r[12]=now; return; }
    const r=v[i]; if(r[1]!==f[1]){ r[11]=now; chg++; }
    for(let k=1;k<10;k++) r[k]=f[k]; r[12]=now;
  });
  if(v.length) shpPut(s,2,v);
  if(add.length) shpPut(s,2+v.length,add);
  shpMeta(ss,"K4",now);
  return {n:L.length,new:add.length,changed:chg};
}
// Wallet : solde (cellules J1:K5 de l'onglet ShipehWallet) + mouvements, clé = type|date|commande|montant (jamais en double).
function shpWallet(ss,Wd,now){
  const s=shpTab(ss,"ShipehWallet",SHP_W), n=shpLast(s), have={};
  const init=n<2; if(n>1) s.getRange(2,1,n-1,1).getValues().forEach(r=>{have[String(r[0])]=1});
  const add=[];
  (Wd.tx||[]).forEach(t=>{
    const kind=["tx","wd","topup"].indexOf(t.k)>-1?t.k:"tx", amt=Number(t.amt); if(!isFinite(amt)) return;
    const key=[kind,shpT(t.d,20),shpT(t.no,20),amt.toFixed(2)].join("|"); if(have[key]) return; have[key]=1;
    add.push([key,kind,shpT(t.d,20),shpT(t.no,20),shpT(t.det,120),shpT(t.prod,200),amt.toFixed(2),now,init?"1":""]);
  });
  if(add.length) shpPut(s,n+1,add);
  if(Wd.balance!=null){ shpMeta(ss,"K1",Number(Wd.balance)||0); shpMeta(ss,"K2",Number(Wd.withdrawn)||0); shpMeta(ss,"K3",Number(Wd.min)||0); }
  shpMeta(ss,"J1","Balance"); shpMeta(ss,"J2","Withdrawn"); shpMeta(ss,"J3","Min"); shpMeta(ss,"J4","SyncLeads"); shpMeta(ss,"J5","SyncWallet"); shpMeta(ss,"K5",now);
  return {tx:(Wd.tx||[]).length,new:add.length};
}
function shpPush(ss,p){
  let d; try{ d=JSON.parse(p.data||"{}"); }catch(err){ return out({ok:false,err:"JSON invalide"}); }
  const lock=LockService.getScriptLock();
  try{ lock.waitLock(20000); }catch(err){ return out({ok:false,err:"Script occupé, réessaie"}); }
  try{
    const now=new Date().toISOString(), r={};
    if(Array.isArray(d.leads)) r.leads=shpLeads(ss,d.leads.slice(0,1000),now);
    if(d.wallet&&typeof d.wallet=="object") r.wallet=shpWallet(ss,d.wallet,now);
    SpreadsheetApp.flush();
    return out({ok:true,r:r});
  }finally{ lock.releaseLock(); }
}
function shpList(ss){
  const sl=ss.getSheetByName("Shipeh"), sw=ss.getSheetByName("ShipehWallet"), leads=[], tx=[], meta={};
  if(sl&&sl.getLastRow()>1){
    const n=sl.getLastRow(), from=Math.max(2,n-499);
    sl.getRange(from,1,n-from+1,SHP_L.length).getValues().forEach(r=>leads.push({no:String(r[0]),st:String(r[1]),why:String(r[2]),nom:String(r[3]),ville:String(r[4]),tel:String(r[5]).replace(/^'/,""),produit:String(r[6]),qte:parseInt(r[7],10)||1,cod:Number(r[8])||0,date:String(r[9]),fs:String(r[10]),lc:String(r[11]),ls:String(r[12]),init:String(r[13])=="1"?1:0}));
  }
  if(sw&&sw.getLastRow()>0){
    const n=shpLast(sw);
    if(n>1){ const from=Math.max(2,n-799); sw.getRange(from,1,n-from+1,SHP_W.length).getValues().forEach(r=>tx.push({k:String(r[1]),d:String(r[2]),no:String(r[3]),det:String(r[4]),prod:String(r[5]),amt:Number(r[6])||0,fs:String(r[7]),init:String(r[8])=="1"?1:0})); }
    const m=sw.getRange(1,11,5,1).getValues().map(r=>r[0]); meta.balance=Number(m[0])||0; meta.withdrawn=Number(m[1])||0; meta.min=Number(m[2])||0; meta.syncLeads=String(m[3]||""); meta.syncWallet=String(m[4]||"");
  }
  return out({ok:true,leads:leads,tx:tx,wallet:meta});
}
function doPost(e){
  const ss=SpreadsheetApp.getActiveSpreadsheet(), p=e.parameter;
  /* ── Shipeh : le userscript envoie (shp_push), l'admin local lit (shp_list). Toujours protégé par KEY. ── */
  if(p.action=="shp_push"||p.action=="shp_list"){
    if(!KEY||p.key!==KEY) return out({ok:false,err:"Clé incorrecte"});
    return p.action=="shp_push"?shpPush(ss,p):shpList(ss);
  }
  /* ── Commandes (admin local) : lecture + changement de statut, protégés par KEY ── */
  if(p.action=="orders"||p.action=="order_st"||p.action=="order_del"){
    if(!KEY||p.key!==KEY) return out({ok:false,err:"Clé incorrecte"});
    const s0=ss.getSheets()[0], n=s0.getLastRow();
    if(p.action=="orders"){
      if(n<2) return out({ok:true,items:[]});
      const from=Math.max(2,n-299), v=s0.getRange(from,1,n-from+1,Math.min(HEAD.length,s0.getMaxColumns())).getValues();
      const fd=d=>d instanceof Date?Utilities.formatDate(d,ss.getSpreadsheetTimeZone(),"dd/MM/yyyy HH:mm:ss"):String(d);
      const g=[],by={};
      v.forEach((r,i)=>{ const id=String(r[8]||"");
        if(id&&by[id]){ const o=by[id]; o.produit+=" + "+String(r[1]); o.prix=String((Number(o.prix)||0)+(Number(r[2])||0)); return; }
        const o={row:from+i,date:fd(r[0]),produit:String(r[1]),prix:String(r[2]),nom:String(r[3]),tel:String(r[4]).replace(/^'/,""),adr:[r[5],r[7]].filter(Boolean).join(" — "),st:String(r[6]||"Nouveau")};
        g.push(o); if(id) by[id]=o; });
      return out({ok:true,items:g.reverse()});
    }
    const row=parseInt(p.row,10);
    if(!(row>=2&&row<=n)) return out({ok:false,err:"Ligne introuvable"});
    if(String(s0.getRange(row,5).getValue()).replace(/^'/,"")!==String(p.tel||"")) return out({ok:false,err:"Le tableau a changé, actualise la liste"});
    const oid0=String(s0.getRange(row,9).getValue()||"");
    const rs=[row]; if(oid0){ const ids=s0.getRange(2,9,n-1,1).getValues(); ids.forEach((r,i)=>{ if(String(r[0])===oid0&&i+2!==row) rs.push(i+2); }); }
    if(p.action=="order_del"){ rs.sort((a,b)=>b-a).forEach(r=>s0.deleteRow(r)); return out({ok:true}); }
    const st=["Nouveau","Confirmé","Livré","Annulé"].indexOf(p.st)>-1?p.st:"Nouveau";
    rs.forEach(r=>s0.getRange(r,7).setValue(st));
    return out({ok:true});
  }
  if(p.type=="avis"||p.action){
    const a=ss.getSheetByName("Avis")||ss.insertSheet("Avis",ss.getSheets().length);
    if(a.getLastRow()==0) a.appendRow(["ID","Date","Produit","Nom","Avis","Statut"]);
    if(p.type=="avis"){
      if(!p.site_web) a.appendRow([Utilities.getUuid(),new Date().toISOString().slice(0,10),safe(p.slug),safe(String(p.nom||"").slice(0,40)),safe(String(p.avis||"").slice(0,400)),"En attente"]);
      return out({ok:true});
    }
    if(!KEY||p.key!==KEY) return out({ok:false,err:"Clé incorrecte"});
    const v=a.getDataRange().getValues();
    if(p.action=="list") return out({ok:true,items:v.slice(1).filter(r=>r[5]=="En attente").map(r=>({id:r[0],date:String(r[1]).slice(0,15),slug:String(r[2]),nom:String(r[3]),avis:String(r[4])}))});
    const i=v.findIndex(r=>r[0]==p.id);
    if(i<1) return out({ok:false,err:"Avis introuvable"});
    a.getRange(i+1,6).setValue(p.st=="ok"?"Autorisé":"Refusé");
    return out({ok:true});
  }
  const s=ss.getSheets()[0];
  if(s.getMaxColumns()<HEAD.length) s.insertColumnsAfter(s.getMaxColumns(),HEAD.length-s.getMaxColumns());
  const h=s.getRange(1,1,1,HEAD.length);
  if(h.getValues()[0].join("|")!==HEAD.join("|")) h.setValues([HEAD]);
  // Le site envoie un identifiant de commande (oid). Si le réseau coupe et que le site renvoie la même commande,
  // on la reconnaît ici et on ne l'ajoute pas deux fois. Sans oid (ancien site) : identifiant généré comme avant.
  const oid=/^K\d{6}[A-Z0-9]{6}$/.test(String(p.oid||""))?p.oid:"";
  const lock=LockService.getScriptLock(); let locked=false;
  try{ lock.waitLock(20000); locked=true; }catch(err){}   // sans verrou on continue quand même : mieux vaut un doublon qu'une commande perdue
  try{
    const n=s.getLastRow();
    if(oid && n>1){
      const from=Math.max(2,n-399);
      if(s.getRange(from,9,n-from+1,1).getValues().some(r=>String(r[0])===oid)) return ContentService.createTextOutput("ok");   // déjà reçue
    }
    const id=oid||("K"+Utilities.formatDate(new Date(),ss.getSpreadsheetTimeZone(),"yyMMdd")+Math.random().toString(36).slice(2,6).toUpperCase());
    // Shipeh : commande de plusieurs produits = UNE ligne par produit, avec le MÊME Order ID (Total = total de la ligne). Un seul produit : une ligne comme avant.
    let its=[]; try{ its=JSON.parse(p.items||"[]"); }catch(err){}
    if(!Array.isArray(its)||!its.length) its=null;
    const rows=its?its.map(i=>[p.date,safe(String(i.n||"")+((parseInt(i.q,10)||1)>1?" ×"+(parseInt(i.q,10)||1):"")),Number(i.t)||0,safe(p.nom),"'"+p.tel,safe(p.adr),"Nouveau",safe(p.ville),id,safe(i.sku),parseInt(i.q,10)||1,Number(i.t)||0])
      :[[p.date,p.produit,p.prix,safe(p.nom),"'"+p.tel,safe(p.adr),"Nouveau",safe(p.ville),id,safe(p.sku),parseInt(p.qte,10)||1,Number(p.prix)||0]];
    s.getRange(s.getLastRow()+1,1,rows.length,HEAD.length).setValues(rows);
    SpreadsheetApp.flush();
  }finally{ if(locked) lock.releaseLock(); }
  return ContentService.createTextOutput("ok");
}
