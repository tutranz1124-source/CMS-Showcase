"use strict";
// Owns form snapshots and the unload guard, not saved records or editor writes.
function createEditorState({byId,form,siteForm,editorData,renderContentPreview}){
  const cleanForms=new Map();
  let unloadGuard=false;
  function formSnapshot(editor){return JSON.stringify([...editorData(editor).entries()]);}
  function editorDirty(editor){return cleanForms.has(editor)&&cleanForms.get(editor)!==formSnapshot(editor);}
  function beforeUnload(event){event.preventDefault();event.returnValue="";}
  function updateDirtyState(){
    const propertyDirty=editorDirty(form),siteDirty=editorDirty(siteForm);
    for(const [id,dirty] of [["project-dirty",propertyDirty],["site-dirty",siteDirty]]){
      const status=byId(id);const message=dirty?"Unsaved changes":"No unsaved changes";
      if(status.textContent!==message)status.textContent=message;
      status.classList.toggle("is-dirty",dirty);
    }
    const guard=propertyDirty||siteDirty;
    if(guard!==unloadGuard){
      unloadGuard=guard;
      if(guard)window.addEventListener("beforeunload",beforeUnload);
      else window.removeEventListener("beforeunload",beforeUnload);
    }
  }
  function markClean(editor){cleanForms.set(editor,formSnapshot(editor));updateDirtyState();}
  form.addEventListener("input",updateDirtyState);
  form.addEventListener("change",updateDirtyState);
  siteForm.addEventListener("input",()=>{updateDirtyState();renderContentPreview();});
  siteForm.addEventListener("change",()=>{updateDirtyState();renderContentPreview();});
  return Object.freeze({editorDirty,markClean,updateDirtyState});
}
