"use strict";
// Files are downloaded locally; no upload, persistence change or external service.
function createPortabilityView({byId,onContentExport,onLeadExport,onImportPreview,onImportApply}){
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
  const input=byId("import-file"),preview=byId("import-preview");
  let generation=0;
  function clearPreview(resetInput=false){
    generation++;preview.hidden=true;preview.replaceChildren();byId("import-feedback").textContent="";
    if(resetInput)input.value="";
  }
  function add(parent,tag,text){
    const element=document.createElement(tag);element.textContent=text;parent.append(element);return element;
  }
  function show(result,candidate){
    preview.replaceChildren();preview.hidden=false;
    add(preview,"h3","Proposed replacement");
    const c=result.counts;
    add(preview,"p",c.added+" added · "+c.changed+" changed · "+c.removed+" removed · "+c.unchanged+" unchanged");
    add(preview,"p",result.published+" published properties in package. "+(result.orderChanged?"Property membership or order differs.":"Property order unchanged."));
    add(preview,"p",result.siteFields.length?"Website fields changed: "+result.siteFields.join(", "):"Website settings unchanged.");
    if(result.missingMedia.length){
      add(preview,"p","Blocked: "+result.missingMedia.length+" uploaded image reference(s) are unavailable in this database.");
      const list=document.createElement("ul");preview.append(list);
      for(const key of result.missingMedia)add(list,"li",key);
    }
    const list=document.createElement("ul");preview.append(list);
    for(const change of (result.review?result.changes:result.changes.slice(0,30))){
      add(list,"li",change.kind+": "+change.title+" ("+change.id+")"+(change.fields.length?" — "+change.fields.join(", "):""));
    }
    if(!result.review&&result.changes.length>30)add(preview,"p","Showing first 30 of "+result.changes.length+" changed records.");
    add(preview,"p","Preview only. Nothing has been saved.");
    if(result.review&&!result.missingMedia.length){
      add(preview,"p","Replacement removes properties absent from this file. Enquiries, uploaded images and tracking configuration are retained. Export or back up your content first.");
      const button=add(preview,"button","Replace saved content");
      button.type="button";button.id="apply-import";button.className="secondary";
      button.addEventListener("click",async()=>{
        if(!confirm("Replace all saved properties and website settings with this reviewed package? This cannot be undone here."))return;
        clearPreview(true);
        await onImportApply(candidate,result.review);
      });
    }
  }
  input.addEventListener("change",()=>clearPreview());
  byId("clear-import-preview").addEventListener("click",()=>clearPreview(true));
  byId("preview-import").addEventListener("click",async()=>{
    clearPreview();
    const current=generation,file=input.files[0];
    const active=()=>current===generation;
    if(!file){byId("import-feedback").textContent="Choose a JSON package first.";return;}
    if(file.size>IMPORT_MAX_BYTES){byId("import-feedback").textContent="Package exceeds 2 MiB.";return;}
    try{
      const text=new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer());
      if(!active())return;
      let parsed;
      try{parsed=JSON.parse(text);}catch{throw new Error("Invalid JSON package.");}
      const candidate=validateContentPackage(parsed);
      if(!active())return;
      await onImportPreview(candidate,result=>{if(active())show(result,candidate);});
    }catch(error){
      if(active())byId("import-feedback").textContent=error.message||"Unable to validate package.";
    }
  });
  return Object.freeze({clear(){
    clearPreview(true);
    byId("content-export-feedback").textContent="";byId("lead-export-feedback").textContent="";
  }});
}
