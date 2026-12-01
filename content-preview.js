"use strict";
// Render an isolated preview; only the application can commit website settings.
function updateContentPreview({preview,data,items,allowed,node,setImageClass,attachUpload}){
  if(!allowed){preview.replaceChildren();return;}
  // Create the preview once; update text and visibility without replacing images
  // or rebuilding the entire preview on every keystroke.
  function field(tag,key,className){const el=node(tag,"",className);el.dataset.previewField=key;return el;}
  if(!preview.firstElementChild){
    const hero=node("div",undefined,"preview-hero");
    const image=node("div",undefined,"preview-photo media-preview art-hero");image.setAttribute("aria-hidden","true");
    const copy=node("div",undefined,"preview-copy");
    copy.append(field("small","brand"),field("p","heroEyebrow","eyebrow"),field("h3","heroTitle"),field("p","heroDescription"),field("span","heroButton","preview-cta"),node("small","","preview-thumbnails"));
    hero.append(image,copy);
    const collection=node("section",undefined,"preview-chapter preview-collection");
    const art=node("div",undefined,"media-preview art-interior");art.setAttribute("aria-hidden","true");
    collection.append(field("p","collectionEyebrow","eyebrow"),field("h3","collectionTitle"),field("p","collectionTagline","preview-tagline"),field("p","collectionDescription"),art);
    const consultation=node("section",undefined,"preview-chapter preview-consultation");
    consultation.append(field("p","consultationEyebrow","eyebrow"),field("h3","consultationTitle"),field("p","consultationDescription"),node("span","Sample enquiry form","preview-cta"));
    preview.append(hero,collection,consultation,field("small","footer","preview-footer"));
  }
  for(const el of preview.querySelectorAll("[data-preview-field]")){
    const value=data[el.dataset.previewField]||"";
    if(el.textContent!==value)el.textContent=value;
  }
  const image=preview.querySelector(".preview-photo");
  const key=data.heroImage;
  const cls=MEDIA_KEYS.includes(key)?"art-"+key:"art-hero";
  if(!image.classList.contains(cls))setImageClass(image,cls);
  attachUpload(image,key,true);
  const thumbs=preview.querySelector(".preview-thumbnails");
  const titles=items.filter(p=>p.status==="published").slice(0,3).map(p=>p.title).join(" · ");
  thumbs.hidden=data.heroPreviews!=="show"||!titles;
  if(thumbs.textContent!==titles)thumbs.textContent=titles;
  const collection=preview.querySelector(".preview-collection"),consultation=preview.querySelector(".preview-consultation");
  collection.querySelector(".media-preview").hidden=data.collectionArtwork!=="show";
  const first=data.sectionOrder==="consultation-first"?consultation:collection;
  const second=first===collection?consultation:collection;
  if(first.nextElementSibling!==second)preview.insertBefore(first,second);
}
