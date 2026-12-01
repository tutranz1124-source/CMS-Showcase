"use strict";
// Files are downloaded locally; no upload, persistence change or external service.
function createPortabilityView({byId,onContentExport,onLeadExport}){
  function download(content,type,name){
    const url=URL.createObjectURL(new Blob([content],{type}));
    const link=document.createElement("a");link.href=url;link.download=name;
    document.body.append(link);
    try{link.click();}finally{link.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);}
  }
  function exportContent(projects,site){
    const data=makeContentPackage(projects,site);
    download(JSON.stringify(data,null,2)+"\n","application/json","form-field-content-v1.json");
    return data.projects.length+" properties exported."+ (data.requiredMedia.length?" "+data.requiredMedia.length+" uploaded image reference(s) require the original media; bytes are not included.":" Uses bundled media only.");
  }
  function exportLeads(leads){
    download(makeEnquiryCsv(leads),"text/csv;charset=utf-8","form-field-enquiries.csv");
    return leads.length+" enquiry record(s) exported. Formula-like text is escaped for spreadsheet safety.";
  }
  byId("export-content").addEventListener("click",()=>onContentExport(exportContent));
  byId("export-leads").addEventListener("click",()=>onLeadExport(exportLeads));
  return Object.freeze({clear(){byId("content-export-feedback").textContent="";byId("lead-export-feedback").textContent="";}});
}
