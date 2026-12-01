"use strict";
// Owns media rendering and selection semantics; never performs API writes.
const GALLERY_FIELDS=Object.freeze(["gallery1","gallery2","gallery3"]);
function createMediaView({byId,node,form,siteForm,localMode,isAuthenticated,isPending,getUploadedMedia,getEditing,onDelete,onUpload}){
  function artClass(item){return MEDIA_KEYS.includes(item.coverImage)?"art-"+item.coverImage:item.id==="p2"?"art-meridian":item.id==="p3"?"art-studio":"art-canopy";}
  function attachUpload(element,key,privateView=false){
    const previous=element.querySelector(".uploaded-image");
    const allowed=localMode&&isUploadedMedia(key)&&(!privateView||(isAuthenticated()&&getUploadedMedia().some(item=>item.id===key)));
    if(!allowed){previous?.remove();return;}
    const src=(privateView?"/api/admin/media/":"/api/media/")+key;
    if(previous?.getAttribute("src")===src)return;
    previous?.remove();
    const img=node("img",undefined,"uploaded-image");img.alt="";
    img.src=src;
    img.decoding="async";
    if(element.classList.contains("hero-image"))img.fetchPriority="high";
    else img.loading="lazy";
    element.append(img);
  }
  function mediaSelectors(){return [form.elements.namedItem("coverImage"),siteForm.elements.namedItem("heroImage"),...GALLERY_FIELDS.map(key=>form.elements.namedItem(key))];}
  function updateGalleryPreview(){
    GALLERY_FIELDS.forEach((name,index)=>{
      const key=form.elements.namedItem(name).value;
      const preview=byId("gallery-preview-"+(index+1));
      preview.hidden=!key;
      setImageClass(preview,MEDIA_KEYS.includes(key)?"art-"+key:"art-canopy");
      attachUpload(preview,key,true);
    });
  }
  for(const key of GALLERY_FIELDS)form.elements.namedItem(key).addEventListener("change",updateGalleryPreview);
  function setMediaSelection(select,key){
    if(isUploadedMedia(key)&&![...select.options].some(option=>option.value===key)){
      const missing=new Option("Image unavailable — choose another",key);
      missing.disabled=true;select.add(missing);
    }
    select.value=key;
    validateMediaSelection(select);
  }
  function validateMediaSelection(select){
    const key=select.value;
    const option=select.selectedOptions[0];
    const optional=GALLERY_FIELDS.includes(select.name);
    const valid=Boolean(option&&!option.disabled&&(key||optional)&&(!isUploadedMedia(key)||getUploadedMedia().some(item=>item.id===key)));
    if(valid)select.removeAttribute("aria-invalid");else select.setAttribute("aria-invalid","true");
    return valid;
  }
  function editorMediaValid(editor){
    return mediaSelectors().filter(select=>select.form===editor).map(validateMediaSelection).every(Boolean);
  }
  function editorData(editor){
    // FormData omits a selected disabled option. Preserve its actual value so that
    // an unavailable reference cannot disappear from a dirty snapshot.
    const data=new FormData(editor);
    for(const select of mediaSelectors())if(select.form===editor)data.set(select.name,select.value);
    return data;
  }
  for(const key of ["coverImage",...GALLERY_FIELDS])form.elements.namedItem(key).addEventListener("change",event=>validateMediaSelection(event.currentTarget));
  function renderMediaLibrary(){
    byId("local-media").hidden=!localMode||!isAuthenticated();
    for(const select of mediaSelectors()){
      const selected=select.value;
      for(const option of [...select.options])if(isUploadedMedia(option.value))option.remove();
      for(const item of getUploadedMedia())select.add(new Option(item.name,item.id));
      if(isUploadedMedia(selected)&&!isAuthenticated())select.selectedIndex=0;
      else if(selected||[...select.options].some(option=>option.value===""))setMediaSelection(select,selected);
      else select.selectedIndex=0;
    }
    const grid=byId("uploaded-media");grid.replaceChildren();
    byId("media-usage").textContent=getUploadedMedia().length+" / 40 uploads · "+(getUploadedMedia().reduce((sum,item)=>sum+item.bytes,0)/1048576).toFixed(1)+" / 40 MiB";
    for(const item of getUploadedMedia()){
      const tile=node("div",undefined,"media-tile");
      const preview=node("div",undefined,"media-preview");preview.setAttribute("aria-hidden","true");attachUpload(preview,item.id,true);
      const remove=node("button",item.usage?"In use":"Delete image","secondary");remove.type="button";remove.disabled=item.usage>0;
      remove.addEventListener("click",async()=>{
        if(mediaSelectors().some(select=>select.value===item.id)){
          byId("media-feedback").textContent="Choose another image in the open editor before deleting.";return;
        }
        if(!confirm("Delete this unused uploaded image?"))return;
        await onDelete(item.id);
      });
      tile.append(preview,node("strong",item.name),node("small",item.width+" × "+item.height+" · "+item.usage+" saved reference(s)"),remove);grid.append(tile);
    }
  }
  byId("media-upload").addEventListener("submit",async event=>{
    event.preventDefault();if(!localMode||!isAuthenticated()||isPending())return;
    const file=byId("media-file").files[0];
    if(!file||file.size>5*1024*1024){byId("media-feedback").textContent="Choose an image up to 5 MiB.";return;}
    await onUpload(file,event.currentTarget);
  });
  function setImageClass(element,cls){for(const key of MEDIA_KEYS)element.classList.remove("art-"+key);element.classList.add(cls);}
  function describeArt(element,item){if(item.coverAlt){element.setAttribute("role","img");element.setAttribute("aria-label",item.coverAlt);}else element.setAttribute("aria-hidden","true");}
  function updateCoverPreview(){const key=form.elements.namedItem("coverImage").value;const preview=byId("cover-preview");setImageClass(preview,artClass({id:getEditing(),coverImage:key}));attachUpload(preview,key,true);}
  form.elements.namedItem("coverImage").addEventListener("change",updateCoverPreview);
  function updateHeroPreview(){const key=siteForm.elements.namedItem("heroImage").value;const preview=byId("hero-preview");setImageClass(preview,MEDIA_KEYS.includes(key)?"art-"+key:"art-hero");attachUpload(preview,key,true);}
  siteForm.elements.namedItem("heroImage").addEventListener("change",event=>{validateMediaSelection(event.currentTarget);updateHeroPreview();});
  return Object.freeze({artClass,attachUpload,updateGalleryPreview,setMediaSelection,validateMediaSelection,editorMediaValid,editorData,renderMediaLibrary,setImageClass,describeArt,updateCoverPreview,updateHeroPreview});
}
