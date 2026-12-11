// Mets un mot de passe long ICI, uniquement dans l'éditeur Apps Script (ce fichier du site est public).
const KEY="";
const safe=v=>{v=String(v||"");return /^[=+\-@]/.test(v)?"'"+v:v};
const out=o=>ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
function doPost(e){
  const ss=SpreadsheetApp.getActiveSpreadsheet(), p=e.parameter;
  /* ── Commandes (admin local) : lecture + changement de statut, protégés par KEY ── */
  if(p.action=="orders"||p.action=="order_st"||p.action=="order_del"){
    if(!KEY||p.key!==KEY) return out({ok:false,err:"Clé incorrecte"});
    const s0=ss.getSheets()[0], n=s0.getLastRow();
    if(p.action=="orders"){
      if(n<2) return out({ok:true,items:[]});
      const from=Math.max(2,n-299), v=s0.getRange(from,1,n-from+1,7).getValues();
      const fd=d=>d instanceof Date?Utilities.formatDate(d,ss.getSpreadsheetTimeZone(),"dd/MM/yyyy HH:mm:ss"):String(d);
      return out({ok:true,items:v.map((r,i)=>({row:from+i,date:fd(r[0]),produit:String(r[1]),prix:String(r[2]),nom:String(r[3]),tel:String(r[4]).replace(/^'/,""),adr:String(r[5]),st:String(r[6]||"Nouveau")})).reverse()});
    }
    const row=parseInt(p.row,10);
    if(!(row>=2&&row<=n)) return out({ok:false,err:"Ligne introuvable"});
    if(String(s0.getRange(row,5).getValue()).replace(/^'/,"")!==String(p.tel||"")) return out({ok:false,err:"Le tableau a changé, actualise la liste"});
    if(p.action=="order_del"){ s0.deleteRow(row); return out({ok:true}); }
    s0.getRange(row,7).setValue(["Nouveau","Confirmé","Livré","Annulé"].indexOf(p.st)>-1?p.st:"Nouveau");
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
  if(s.getLastRow()==0) s.appendRow(["Date","Produit","Prix","Nom complet","Téléphone","Adresse","Statut"]);
  s.appendRow([p.date,p.produit,p.prix,safe(p.nom),"'"+p.tel,safe(p.adr),"Nouveau"]);
  return ContentService.createTextOutput("ok");
}
