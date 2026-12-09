function doPost(e){
  const s=SpreadsheetApp.getActiveSheet(), p=e.parameter;
  if(s.getLastRow()==0) s.appendRow(["Date","Produit","Prix","Nom complet","Téléphone","Adresse","Statut"]);
  s.appendRow([p.date,p.produit,p.prix,p.nom,"'"+p.tel,p.adr,"Nouveau"]);
  return ContentService.createTextOutput("ok");
}
