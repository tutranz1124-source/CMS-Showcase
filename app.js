"use strict";
const seed = [
  {id: "p1", title: "The Canopy", location: "Garden District · Fictional", description: "A quiet residential collection built around open green spaces.", status: "published", landingUrl: "./landing-demo.html", propertyType: "Residential", developmentStage: "Concept", extendedDescription: "The Canopy is a fictional design study exploring a quieter relationship between home and landscape. Shared garden spaces and sheltered thresholds connect the imagined residences to the outdoors.\n\nThe collection studies how natural textures, generous daylight and simple circulation can support everyday routines. Images illustrate the design direction rather than a real development.", highlights: ["Landscape-led residential concept","Sheltered outdoor gathering spaces","Natural textures and generous daylight"], gallery: ["hero","interior"]},
  {id: "p2", title: "Meridian House", location: "Riverside · Fictional", description: "Contemporary homes with a connection to the waterfront.", status: "published", propertyType: "Residential", developmentStage: "Concept", extendedDescription: "Meridian House imagines an urban waterfront address shaped by light, views and the rhythm of the surrounding landscape. The concept pairs a contemporary building silhouette with welcoming shared spaces.\n\nInterior studies emphasize flexible rooms, warm finishes and a gradual transition between private living and communal areas. This is an illustrative portfolio concept.", highlights: ["Waterfront-inspired architectural concept","Flexible living arrangements","Warm, understated interior palette"], gallery: ["interior","studio"]},
  {id: "p3", title: "Studio Quarter", location: "Arts District · Fictional", description: "A mixed-use concept for creative urban living.", status: "draft", propertyType: "Mixed-use", developmentStage: "Concept", extendedDescription: "Studio Quarter is an unpublished fictional study of spaces for creative work and everyday living. Its concept explores adaptable rooms, textured facades and shared spaces for informal collaboration.", highlights: ["Adaptable mixed-use concept","Creative workspace study","Textured architectural materials"], gallery: ["studio","interior"]}
];
const byId = id => document.getElementById(id);
const form = byId("editor");
let editing = null;
let warning = "";
function fresh(){return normalizeProjects(seed);}
let contentStore=null,siteWarning="";
let items=LOCAL_MODE?[]:fresh(),site=normalizeSiteSettings({});
if(!LOCAL_MODE){
  try{
    contentStore=createBrowserContentStore({storage:localStorage,locks:navigator.locks,fresh});
    const saved=contentStore.load();items=saved.projects;site=saved.site;
  }catch{
    warning=siteWarning="Stored browser content is unavailable or invalid. Showing defaults; existing storage has not been changed.";
  }
}
let authenticated=false;
let projectTokens=new Map(),siteToken=undefined;
let ready=!LOCAL_MODE;
let pending=false;
let reloadRequired=false;
let lastRenderedHash=null;
async function commitBrowserContent(projects,settings){
  if(pending||!contentStore)throw new Error("Browser content storage is unavailable or busy.");
  setPending(true);
  try{await contentStore.commit(projects,settings);items=projects;site=settings;warning=siteWarning="";}
  finally{setPending(false);}
}
async function persist(next){
  try{await commitBrowserContent(next,site);}
  catch(error){warning=error.message||"Browser write failed. Nothing saved.";return false;}
  render();return true;
}
function node(tag,text,className){
  const el=document.createElement(tag);
  if(text!==undefined)el.textContent=text;
  if(className)el.className=className;
  return el;
}
function publicPath(prefix,slug){
  const query=new URLSearchParams(attribution).toString();
  return "/"+prefix+"/"+encodeURIComponent(slug)+(query?"?"+query:"");
}
function projectHref(item){return LOCAL_MODE?publicPath("projects",item.slug):"#project/"+item.slug;}
const {refreshMotion,scrollPublicAnchor,motionPreference}=createMotionView();
// Presentation-only project filters never change the stored inventory.
function filterProjectRows(){
  const query=byId("project-search").value.trim().toLowerCase();
  const status=byId("project-filter").value;
  let visible=0;
  for(const row of byId("rows").querySelectorAll(".record")){
    const match=(!query||row.dataset.search.includes(query))&&(status==="all"||row.dataset.status===status);
    row.hidden=!match;
    if(match)visible++;
  }
  byId("project-results").textContent=visible+" of "+items.length+" properties";
  byId("project-no-results").hidden=visible!==0||items.length===0;
}
function updateEditorSelection(){
  for(const row of byId("rows").querySelectorAll(".record")){
    const selected=editing!==null&&row.dataset.projectId===editing;
    row.classList.toggle("record-selected",selected);
    const edit=row.querySelector("button");
    edit.setAttribute("aria-pressed",String(selected));
  }
}
byId("project-search").addEventListener("input",filterProjectRows);
byId("project-filter").addEventListener("change",filterProjectRows);
let uploadedMedia=[];
const siteForm=byId("site-editor");
const {artClass,attachUpload,updateGalleryPreview,setMediaSelection,validateMediaSelection,editorMediaValid,editorData,renderMediaLibrary,setImageClass,describeArt,updateCoverPreview,updateHeroPreview}=createMediaView({
  byId,node,form,siteForm,localMode:LOCAL_MODE,
  isAuthenticated:()=>authenticated,isPending:()=>pending,
  getUploadedMedia:()=>uploadedMedia,getEditing:()=>editing,
  onDelete:id=>localAction("media-feedback",async()=>{
    await api("/api/admin/media/"+id,"DELETE");await refreshMedia();return "Image deleted.";
  }),
  onUpload:(file,editor)=>localAction("media-feedback",async()=>{
    await api("/api/admin/media?name="+encodeURIComponent(Array.from(file.name).slice(0,80).join("")),"POST",file);
    editor.reset();await refreshMedia();return "Image uploaded. Select it in a content editor.";
  })
});
async function refreshMedia(){
  uploadedMedia=await api("/api/admin/media");
  renderMediaLibrary();updateCoverPreview();updateGalleryPreview();updateHeroPreview();
  renderContentPreview();updateDirtyState();
}

function render(){
  const published=items.filter(x=>x.status==="published");
  const cards=byId("cards");cards.replaceChildren();
  const heroProjects=byId("hero-projects");heroProjects.replaceChildren();
  for(const item of published.slice(0,3)){
    const link=node("a",undefined,"hero-project");link.href=projectHref(item);
    const thumb=node("span",undefined,"record-thumb "+artClass(item));thumb.setAttribute("aria-hidden","true");attachUpload(thumb,item.coverImage);
    link.append(thumb,node("span",item.title,"hero-project-title"));heroProjects.append(link);
  }
  heroProjects.parentElement.hidden=published.length===0||site.heroPreviews==="hide";
  for(const [index,item] of published.entries()){
    const card=node("article",undefined,"property");
    const art=node("div",undefined,"property-art "+artClass(item));describeArt(art,item);attachUpload(art,item.coverImage);
    const link=node("a","View project","button");link.href=projectHref(item);link.setAttribute("aria-label","View project: "+item.title);
    const copy=node("div",undefined,"property-copy");
    const label=node("div",undefined,"project-index");label.append(node("span",String(index+1).padStart(2,"0")+" /"),node("span",item.location));
    copy.append(label,node("h3",item.title));
    if(item.propertyType||item.developmentStage)copy.append(node("p",[item.propertyType,item.developmentStage].filter(Boolean).join(" · "),"property-classification"));
    copy.append(node("p",item.description),link);card.append(art,copy);cards.append(card);
  }
  if(!published.length)cards.append(node("p","No published properties. Check back for the next collection.","empty-state"));
  const stats=byId("stats");stats.replaceChildren();
  for(const [label,count] of [["Properties",items.length],["Published",published.length],["Drafts",items.length-published.length]]){
    const stat=node("div",undefined,"stat");stat.append(node("strong",String(count)),node("span",label,"muted"));stats.append(stat);
  }
  const rows=byId("rows");rows.replaceChildren();
  for(const item of items){
    const row=node("div",undefined,"record");row.dataset.projectId=item.id;row.dataset.status=item.status;row.dataset.search=[item.title,item.location,item.slug].join(" ").toLowerCase();const details=node("div",undefined,"record-info");
    const heading=node("div",undefined,"record-heading");heading.append(node("strong",item.title),node("span",item.status==="published"?"Published":"Draft","publication "+item.status));
    details.append(heading,node("div",(LOCAL_MODE?"/projects/":"#project/")+item.slug,"muted"));
    if(item.landingUrl)details.append(node("div",item.landingUrl==="./landing-demo.html"?"Sample campaign linked":"External campaign linked","muted"));
    if(item.status==="published"){const link=node("a",LOCAL_MODE?"View published page":"View live demo page","muted");link.href=projectHref(item);details.append(link);}
    const edit=node("button","Edit","secondary");edit.type="button";edit.setAttribute("aria-label","Edit "+item.title);edit.addEventListener("click",()=>openEditor(item.id));const thumbnail=node("div",undefined,"record-thumb "+artClass(item));thumbnail.setAttribute("aria-hidden","true");attachUpload(thumbnail,item.coverImage,true);row.append(thumbnail,details,edit);rows.append(row);
  }
  if(!items.length)rows.append(node("p","No properties yet. Select New property to get started.","empty-state"));
  filterProjectRows();updateEditorSelection();
  byId("feedback").textContent=warning;
  renderLeadProjects(published);
  renderLeads();
  refreshMotion();
}
function openEditor(id,focus=true){
  if(focus&&editorDirty(form)&&!confirm("Discard unsaved property changes?"))return false;
  editing=id;form.reset();const item=items.find(x=>x.id===id);
  byId("editor-title").textContent=item?"Edit property":"New property";
  if(item)for(const field of ["title","slug","location","description","status","landingUrl","seoTitle","seoDescription","coverImage","coverAlt"])form.elements.namedItem(field).value=item[field];
  setMediaSelection(form.elements.namedItem("coverImage"),item?.coverImage||"auto");
  for(const key of ["propertyType","developmentStage","extendedDescription"])form.elements.namedItem(key).value=item?.[key]||"";
  form.elements.namedItem("highlights").value=(item?.highlights||[]).join("\n");
  GALLERY_FIELDS.forEach((key,index)=>setMediaSelection(form.elements.namedItem(key),item?.gallery[index]||""));
  byId("delete").hidden=!item;
  for(const group of form.querySelectorAll("details"))group.open=Boolean(item&&(group.classList.contains("property-content-fields")?item.propertyType||item.developmentStage||item.extendedDescription||item.highlights.length||item.gallery.length:group.querySelector("[name=landingUrl]")?item.landingUrl:item.seoTitle||item.seoDescription));
  updateCoverPreview();updateGalleryPreview();updateEditorSelection();markClean(form);
  if(focus)form.elements.namedItem("title").focus();
  return true;
}
form.addEventListener("submit",async event=>{
  event.preventDefault();if(LOCAL_MODE&&(!ready||!authenticated||pending))return;
  if(!editorMediaValid(form)){byId("feedback").textContent="An image is unavailable. Choose a replacement or explicitly clear the gallery slot.";return;}
  const data=editorData(form);
  const item={id:editing|| (globalThis.crypto?.randomUUID?.() ?? ("p"+Date.now()+"-"+Math.random().toString(36).slice(2))),title:String(data.get("title")).trim(),location:String(data.get("location")).trim(),description:String(data.get("description")).trim(),status:String(data.get("status"))};
  try{Object.assign(item,normalizeCover({coverImage:data.get("coverImage"),coverAlt:data.get("coverAlt")}));}catch{byId("feedback").textContent="Choose an image from the library and a valid description.";return;}
  try{Object.assign(item,normalizePropertyContent({
    propertyType:data.get("propertyType"),developmentStage:data.get("developmentStage"),extendedDescription:data.get("extendedDescription"),
    highlights:String(data.get("highlights")).split(/\r?\n/).map(value=>value.trim()).filter(Boolean),
    gallery:GALLERY_FIELDS.map(key=>data.get(key)).filter(Boolean)
  }));}catch(error){byId("feedback").textContent=error.message;return;}
  const used=new Set(items.filter(x=>x.id!==editing).map(x=>x.slug));
  const rawSlug=String(data.get("slug")).trim();
  item.slug=LOCAL_MODE?rawSlug:chooseDemoSlug(rawSlug,item.title,items.find(x=>x.id===editing),used);
  if((item.slug&&!validSlug(item.slug))||(!LOCAL_MODE&&used.has(item.slug))){byId("feedback").textContent="Use a unique URL slug with lowercase letters, digits and single hyphens.";return;}
  try{item.landingUrl=normalizeLandingUrl(data.get("landingUrl"));}catch{byId("feedback").textContent="Enter a valid HTTPS campaign URL, use the sample, or leave it blank.";return;}
  try{Object.assign(item,normalizeProjectSeo({seoTitle:data.get("seoTitle"),seoDescription:data.get("seoDescription")}));}catch{byId("feedback").textContent="SEO title or description is too long.";return;}
  if(LOCAL_MODE){
    const {id,...payload}=item;const target=editing;
    await localAction("feedback",async()=>{
      await api(target?"/api/admin/projects/"+encodeURIComponent(target):"/api/admin/projects",target?"PUT":"POST",payload,target?projectTokens.get(target):undefined);
      return refreshAfterProjectWrite("Property saved to SQLite.");
    });return;
  }
  let next;
  try{next=normalizeProjects(editing?items.map(x=>x.id===editing?item:x):[...items,item]);}catch{byId("feedback").textContent="Complete all fields within their length limits.";return;}
  const saved=await persist(next);if(saved)openEditor(null,false);
  byId("feedback").textContent=saved?"Property saved. Website preview updated.":warning;
});
byId("use-demo-landing").addEventListener("click",()=>{form.elements.namedItem("landingUrl").value="./landing-demo.html";updateDirtyState();});
byId("add").addEventListener("click",()=>openEditor(null));
byId("cancel").addEventListener("click",()=>openEditor(null));
byId("delete").addEventListener("click",async()=>{
  const item=items.find(x=>x.id===editing);
  if(!item||!confirm("Delete this property and remove its public page?"))return;
  if(LOCAL_MODE){await localAction("feedback",async()=>{await api("/api/admin/projects/"+encodeURIComponent(item.id),"DELETE",undefined,projectTokens.get(item.id));return refreshAfterProjectWrite("Property deleted.");});return;}
  const saved=await persist(items.filter(x=>x.id!==item.id));if(saved)openEditor(null,false);
  byId("feedback").textContent=saved?"Property deleted.":warning;
});
byId("reset").addEventListener("click",async()=>{
  if(LOCAL_MODE)return;
  if(!confirm("Replace this browser\'s project demo data with fictional defaults?"))return;
  const saved=await persist(fresh());if(saved)openEditor(null,false);byId("feedback").textContent=saved?"Demo reset.":warning;
});
byId("skip-content").addEventListener("click",()=>{
  const active=document.querySelector("main:not([hidden])");
  if(active)active.focus();
});
function appendPropertyContent(content,item){
  const facts=[item.propertyType,item.developmentStage].filter(Boolean);
  if(facts.length){const block=node("div",undefined,"detail-facts");for(const value of facts)block.append(node("span",value));content.append(block);}
  if(item.extendedDescription){const block=node("section",undefined,"detail-section");block.append(node("h2","About the property"),node("p",item.extendedDescription,"detail-long-copy"));content.append(block);}
  if(item.highlights.length){const block=node("section",undefined,"detail-section");const list=node("ul",undefined,"detail-highlights");for(const value of item.highlights)list.append(node("li",value));block.append(node("h2","Highlights"),list);content.append(block);}
  if(item.gallery.length){
    const block=node("section",undefined,"detail-section"),grid=node("div",undefined,"detail-gallery");
    item.gallery.forEach((key,index)=>{const figure=node("figure"),art=node("div",undefined,"property-art "+(MEDIA_KEYS.includes(key)?"art-"+key:"art-canopy"));art.setAttribute("aria-hidden","true");attachUpload(art,key);figure.append(art,node("figcaption","Illustrative view "+(index+1)));grid.append(figure);});
    block.append(node("h2","Gallery"),grid);content.append(block);
  }
}
function route(options={}){
  const smoothPublic=options.smoothPublic===true&&!byId("public").hidden;
  const navigated=ready&&lastRenderedHash!==location.hash;
  if(ready)lastRenderedHash=location.hash;
  const views=[["#admin","projects","Projects"],["#admin/overview","overview","Overview"],["#admin/campaigns","campaigns","Campaign management"],["#admin/settings","settings","Website settings"],["#admin/leads","leads","Consultation leads"]];
  const current=views.find(([hash])=>hash===location.hash);
  const admin=Boolean(current);
  byId("admin").querySelector("h1").textContent=current?.[2]||"CMS workspace";
  for(const [hash,key] of views){
    const active=hash===location.hash;
    byId(key+"-admin").hidden=!active;
    if(active)byId(key+"-tab").setAttribute("aria-current","page");else byId(key+"-tab").removeAttribute("aria-current");
  }
  const detail=location.hash.startsWith("#project/");
  byId("admin").hidden=!ready||!admin;byId("public").hidden=!ready||admin||detail;byId("project-detail").hidden=!ready||!detail;
  byId("login-panel").hidden=!LOCAL_MODE||authenticated;
  byId("admin-content").hidden=LOCAL_MODE&&!authenticated;
  byId("session-actions").hidden=!LOCAL_MODE||!authenticated;
  const content=byId("detail-content");content.replaceChildren();
  const project=detail?publishedProject(items,location.hash.slice(9)):null;
  if(detail){const item=project;
    if(item){const art=node("div",undefined,"property-art detail-art "+artClass(item));describeArt(art,item);attachUpload(art,item.coverImage);content.append(node("p","The collection","eyebrow"),node("h1",item.title,"admin-title"),node("p",item.location,"detail-location"),art,node("p",item.description,"detail-description"));
      appendPropertyContent(content,item);
      const enquire=node("a","Request sample consultation","button");enquire.href="#consultation/"+item.slug;content.append(enquire);
      const landing=landingForProject(item);
      if(landing){const campaign=node("a","Explore campaign","button secondary");campaign.href=LOCAL_MODE?publicPath("campaigns",item.slug):landing;
        if(LOCAL_MODE){content.append(campaign,node("p","Campaign page hosted by the local CMS.","muted"));}
        else if(landing.startsWith("https://")){campaign.target="_blank";campaign.rel="noopener noreferrer";content.append(campaign,node("p","Opens the external campaign website in a new tab.","muted"));}
        else{content.append(campaign,node("p","Bundled fictional campaign page.","muted"));}
      }
    }
    else{content.append(node("h1","Project not available","admin-title"),node("p","This project may be unpublished, removed or available only in another browser."));}
  }
  const meta=pageMetadata(site,project,admin,detail&&!project);
  document.title=meta.title;
  document.querySelector('meta[name="description"]').setAttribute("content",meta.description);
  // Re-rendering after a save must not reset an enquiry or move the viewport.
  if(navigated){
    if(location.hash==="#consultation"||location.hash==="#consultation?source=sample-campaign"||location.hash.startsWith("#consultation/")){
      configureEnquiry(location.hash);scrollPublicAnchor(location.hash,smoothPublic);
    }else{
      if(!admin&&!detail)configureEnquiry("#consultation");
      if(location.hash==="#projects"||(!admin&&!detail&&smoothPublic))scrollPublicAnchor(location.hash,smoothPublic);
      else window.scrollTo({top:0,behavior:"instant"});
    }
  }
  // Hash navigation has no native page-load focus reset. Move focus to the
  // visible destination, without undoing the route's scroll behavior.
  // Keep sidebar navigation focus when it is still visible.
  if(navigated){
    if(admin){
      if(!byId("admin").contains(document.activeElement)||document.activeElement.closest("[hidden]"))byId("admin").focus({preventScroll:true});
    }else if(detail)byId("project-detail").focus({preventScroll:true});
    else if(location.hash==="#projects")byId("projects").focus({preventScroll:true});
    else if(location.hash.startsWith("#consultation"))byId("consultation").focus({preventScroll:true});
    else byId("public").focus({preventScroll:true});
  }
  const activeNav=admin?"#admin":location.hash.startsWith("#consultation")?"#consultation":detail||location.hash==="#projects"?"#projects":"#public";
  document.querySelectorAll(".topbar nav a").forEach(a=>{
    if(a.getAttribute("href")===activeNav)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");
  });
}
// Independent keys keep website settings and project reset operations isolated.
const siteElements={collectionTagline:"collection-tagline",collectionDescription:"collection-description",consultationEyebrow:"consultation-eyebrow",consultationTitle:"consultation-title",consultationDescription:"consultation-description",brand:"site-brand",heroEyebrow:"hero-eyebrow",heroTitle:"hero-title",heroDescription:"hero-description",heroButton:"hero-button",collectionEyebrow:"collection-eyebrow",collectionTitle:"collection-title",footer:"footer-text"};
function renderSite(){
  for(const [key,id] of Object.entries(siteElements))byId(id).textContent=site[key];
  byId("footer-brand").textContent=site.brand;
  byId("admin-brand").textContent=site.brand;
  const hero=document.querySelector("#public .hero-image");setImageClass(hero,MEDIA_KEYS.includes(site.heroImage)?"art-"+site.heroImage:"art-hero");attachUpload(hero,site.heroImage);
  byId("hero-projects").parentElement.hidden=site.heroPreviews==="hide"||!items.some(p=>p.status==="published");
  byId("collection-artwork").hidden=site.collectionArtwork==="hide";
  byId("collection-artwork").parentElement.classList.toggle("without-artwork",site.collectionArtwork==="hide");
  const collection=byId("projects"),consultation=byId("consultation");
  const first=site.sectionOrder==="collection-first"?collection:consultation;
  const second=first===collection?consultation:collection;
  if(first.nextElementSibling!==second)byId("public").insertBefore(first,second);
}
function fillSiteForm(){
  for(const key of [...Object.keys(SITE_LIMITS),...Object.keys(SITE_OPTIONS)])siteForm.elements.namedItem(key).value=site[key];
  const key=LOCAL_MODE&&!authenticated?"hero":site.heroImage;
  setMediaSelection(siteForm.elements.namedItem("heroImage"),key);
  updateHeroPreview();markClean(siteForm);renderContentPreview();
}
function renderContentPreview(){
  updateContentPreview({
    preview:byId("site-preview-content"),data:Object.fromEntries(editorData(siteForm)),
    items,allowed:!LOCAL_MODE||authenticated,node,setImageClass,attachUpload
  });
}
const {editorDirty,markClean,updateDirtyState}=createEditorState({
  byId,form,siteForm,editorData,renderContentPreview
});
async function saveSite(next,message){
  if(LOCAL_MODE){
    await localAction("site-feedback",async()=>{
      await api("/api/admin/settings","PUT",next,siteToken);
      try{
        const snapshot=await api("/api/admin/editor-state");
        site=normalizeSiteSettings(snapshot.site);siteToken=snapshot.siteToken;
        renderSite();fillSiteForm();route();await refreshMedia();return message;
      }catch(error){
        if(error.status===401)clearSession();
        requireReload(message+" Reload to refresh server data.");
        return message+" Reload required.";
      }
    });return;
  }
  try{await commitBrowserContent(items,next);}
  catch(error){siteWarning=error.message||"Browser write failed. Nothing saved.";byId("site-feedback").textContent=siteWarning;return;}
  renderSite();fillSiteForm();route();
  byId("site-feedback").textContent=siteWarning||message;
}
siteForm.addEventListener("submit",async event=>{
  event.preventDefault();
  let next;
  if(!editorMediaValid(siteForm)){byId("site-feedback").textContent="The selected hero image is unavailable. Choose another image.";return;}
  try{next=normalizeSiteSettings(Object.fromEntries(editorData(siteForm)));}
  catch{byId("site-feedback").textContent="Complete all website fields within their length limits.";return;}
  await saveSite(next,"Website settings saved.");
});
byId("site-discard").addEventListener("click",()=>{fillSiteForm();byId("site-feedback").textContent=siteWarning||"Unsaved changes discarded.";});
byId("site-reset").addEventListener("click",async()=>{if(confirm("Restore default website content and hero image? Projects will not change."))await saveSite(normalizeSiteSettings({}),"Website defaults restored.");});
const LEAD_KEY="form-field.cms.leads.v1";
const leadForm=byId("lead-form");
let leadWarning="";
let leadSource="website";
let enquiryUnavailable=false;
// Capture only the current document query; never forward attribution to external destinations.
const query=new URLSearchParams(location.search);
const attribution=normalizeAttribution(Object.fromEntries(UTM_FIELDS.map(key=>[key,query.get(key)])));
function attributionText(value){return UTM_FIELDS.filter(key=>value[key]).map(key=>key+"="+value[key]).join(" · ");}
function loadLeads(){
  try{const raw=localStorage.getItem(LEAD_KEY);return normalizeLeads(raw===null?[]:JSON.parse(raw));}
  catch{leadWarning="Lead storage unavailable or invalid. No records loaded.";return [];}
}
let leads=LOCAL_MODE?[]:loadLeads();
function persistLeads(next,renderAll=true){
  const normalized=normalizeLeads(next);
  try{localStorage.setItem(LEAD_KEY,JSON.stringify(normalized));leadWarning="";}
  catch{leadWarning="Browser storage unavailable. Lead changes are session-only.";}
  leads=normalized;if(renderAll)renderLeads();else renderLeadStats();return !leadWarning;
}
function renderLeadProjects(published=items.filter(p=>p.status==="published")){
  const select=leadForm.elements.namedItem("projectId");
  const previous=select.value;
  select.replaceChildren(new Option("General enquiry",""));
  for(const item of published)select.add(new Option(item.title,item.id));
  const previousAvailable=published.some(p=>p.id===previous);
  if(enquiryUnavailable||(previous&&previous!=="__unavailable__"&&!previousAvailable)){
    enquiryUnavailable=true;
    const option=new Option("Previous project unavailable — choose an option","__unavailable__");option.disabled=true;select.add(option);select.value=option.value;
  }else select.value=previousAvailable?previous:"";
}
function configureEnquiry(hash){
  const context=resolveEnquiry(hash,items);
  leadSource=context.source;enquiryUnavailable=context.unavailable;
  const select=leadForm.elements.namedItem("projectId");
  // Clear previous selection deliberately on navigation to a new enquiry context.
  select.value="";
  renderLeadProjects();
  if(!enquiryUnavailable)select.value=context.projectId;
  byId("lead-source").textContent="Demo source: "+leadSource;
  byId("lead-attribution").textContent=attributionText(attribution);
  byId("lead-feedback").textContent=enquiryUnavailable?"The linked project is no longer available. Choose a property or General enquiry to continue.":"";
}
leadForm.elements.namedItem("projectId").addEventListener("change",()=>{
  if(enquiryUnavailable){
    enquiryUnavailable=false;leadSource="website";
    byId("lead-source").textContent="Demo source: "+leadSource;
    byId("lead-feedback").textContent="";
  }
});
const businessView=createBusinessView({
  byId,node,localMode:LOCAL_MODE,canAccess:()=>!LOCAL_MODE||authenticated,
  getRecords:()=>({items,leads}),publicPath,
  editFromBusiness(id){
    if(!openEditor(id))return;
    location.hash="#admin";
    requestAnimationFrame(()=>form.elements.namedItem("title").focus());
  }
});
function renderBusinessWorkspace(){businessView.render();}
function renderLeadStats(){
  const counts=leadCounts(leads);
  const summary=byId("lead-stats");summary.replaceChildren();
  for(const state of LEAD_STATES){const stat=node("div",undefined,"lead-stat");stat.append(node("strong",String(counts[state])),node("span",state,"muted"));summary.append(stat);}
  renderBusinessWorkspace();
}
function renderLeads(){
  const rows=byId("lead-rows");rows.replaceChildren();
  renderLeadStats();
  const projectsById=new Map(items.map(p=>[p.id,p]));
  for(const lead of [...leads].sort((a,b)=>b.createdAt-a.createdAt)){
    const entry=node("article",undefined,"lead-entry");
    const title=leadProjectTitle(lead,projectsById);
    entry.append(node("h3",lead.topic,"lead-title"),node("p",title+" · "+lead.source+" · "+new Date(lead.createdAt).toLocaleString(),"muted"));
    const campaign=attributionText(lead.attribution);if(campaign)entry.append(node("p",campaign,"muted"));
    const editor=node("form");
    const stateLabel=node("label","Status");const state=node("select");
    for(const value of LEAD_STATES)state.add(new Option(value[0].toUpperCase()+value.slice(1),value));
    state.value=lead.status;stateLabel.append(state);
    const noteLabel=node("label","Internal demo note");const note=node("textarea");note.maxLength=300;note.rows=2;note.value=lead.note;noteLabel.append(note);
    const save=node("button","Save");save.type="submit";
    editor.append(stateLabel,noteLabel,save);
    editor.addEventListener("submit",async event=>{
      event.preventDefault();
      if(LOCAL_MODE){await localAction("lead-admin-feedback",async()=>{const updated=await api("/api/admin/leads/"+encodeURIComponent(lead.id),"PUT",{status:state.value,note:note.value.trim()});leads=normalizeLeads(leads.map(l=>l.id===lead.id?updated:l));state.value=updated.status;note.value=updated.note;renderLeadStats();return "Lead updated.";});return;}
      try{const saved=persistLeads(leads.map(l=>l.id===lead.id?{...l,status:state.value,note:note.value.trim()}:l),false);note.value=note.value.trim();byId("lead-admin-feedback").textContent=saved?"Lead updated.":leadWarning;}
      catch{byId("lead-admin-feedback").textContent="Invalid lead update.";}
    });
    entry.append(editor);rows.append(entry);
  }
  if(!leads.length)rows.append(node("p","No enquiries yet. Submit a sample enquiry from the website.","empty-state"));
  byId("lead-admin-feedback").textContent=leadWarning;
}
leadForm.addEventListener("submit",async event=>{
  event.preventDefault();
  if(enquiryUnavailable){byId("lead-feedback").textContent="Choose an available project or General enquiry first.";return;}
  if(!LOCAL_MODE&&leads.length>=500){byId("lead-feedback").textContent="Demo limit reached. Clear leads in CMS before continuing.";return;}
  const data=new FormData(leadForm);
  if(LOCAL_MODE){await localAction("lead-feedback",async()=>{await api("/api/leads","POST",{topic:data.get("topic"),source:leadSource,projectId:data.get("projectId"),attribution});
    if(authenticated){try{leads=normalizeLeads(await api("/api/admin/leads"));renderLeads();}catch(error){if(error.status===401)clearSession();requireReload("Enquiry saved. Reload to refresh the lead list.");return "Enquiry saved. Reload required.";}}
    return "Sample enquiry saved to the server.";},false);return;}
  try{
    const lead=makeDemoLead({id:globalThis.crypto?.randomUUID?.()??("l"+Date.now()+"-"+Math.random().toString(36).slice(2)),createdAt:Date.now(),topic:data.get("topic"),source:leadSource,projectId:data.get("projectId"),attribution},items);
    const saved=persistLeads([...leads,lead]);
    byId("lead-feedback").textContent=saved?"Sample enquiry saved. View it in CMS Leads.":leadWarning;
  }catch{byId("lead-feedback").textContent="Unable to submit this sample enquiry.";}
});
byId("lead-reset").addEventListener("click",async()=>{if(!confirm("Clear all fictional enquiries? Projects and website settings will not change."))return;
  if(LOCAL_MODE){await localAction("lead-admin-feedback",async()=>{await api("/api/admin/leads","DELETE");leads=[];renderLeads();return "Demo leads cleared.";});return;}
  const saved=persistLeads([]);byId("lead-admin-feedback").textContent=saved?"Demo leads cleared.":leadWarning;});
const TRACKING_KEY="form-field.cms.tracking.v1";
const trackingForm=byId("tracking-editor");
let trackingWarning="";
function loadTracking(){try{const raw=localStorage.getItem(TRACKING_KEY);return normalizeTracking(raw===null?{}:JSON.parse(raw));}catch{trackingWarning="Tracking configuration unavailable; showing defaults.";return normalizeTracking({});}}
let tracking=LOCAL_MODE?normalizeTracking({}):loadTracking();
function renderTracking(){for(const key of Object.keys(tracking))trackingForm.elements.namedItem(key).value=tracking[key];byId("tracking-preview").textContent=JSON.stringify({mode:"preview-only",...tracking},null,2);}
async function saveTracking(next){if(LOCAL_MODE){await localAction("tracking-feedback",async()=>{tracking=normalizeTracking(await api("/api/admin/tracking","PUT",next));renderTracking();return "Configuration saved (preview only).";});return;}try{localStorage.setItem(TRACKING_KEY,JSON.stringify(next));trackingWarning="";}catch{trackingWarning="Browser storage unavailable; changes are session-only.";}tracking=next;renderTracking();byId("tracking-feedback").textContent=trackingWarning||"Configuration saved (preview only).";}
trackingForm.addEventListener("submit",async event=>{event.preventDefault();try{await saveTracking(normalizeTracking(Object.fromEntries(new FormData(trackingForm))));}catch{byId("tracking-feedback").textContent="Check the identifier formats shown in the fields.";}});
byId("tracking-reset").addEventListener("click",async()=>{if(confirm("Clear demo tracking identifiers?"))await saveTracking(normalizeTracking({}));});
const portabilityView=createPortabilityView({
  byId,
  onContentExport:async exportContent=>{
    if(!ready||pending)return;
    if(LOCAL_MODE){
      await localAction("content-export-feedback",async()=>{
        const [projects,settings]=await Promise.all([api("/api/admin/projects"),api("/api/settings")]);
        return exportContent(projects,settings);
      });return;
    }
    try{byId("content-export-feedback").textContent=exportContent(items,site)+(warning||siteWarning?" Browser content storage has a warning; review the exported records.":"");}
    catch{byId("content-export-feedback").textContent="Content export failed.";}
  },
  onImportPreview:async(candidate,show)=>{
    if(!ready||pending||(LOCAL_MODE&&!authenticated))return;
    if(LOCAL_MODE){
      await localAction("import-feedback",async()=>{
        const result=await api("/api/admin/content-import/preview","POST",candidate);
        show(result);return "Validation preview complete. No changes applied.";
      });return;
    }
    const result=previewContentPackage(candidate,items,site);
    try{
      if(!contentStore)throw new Error("Browser storage unavailable.");
      contentStore.assertCurrent();
      if(!navigator.locks?.request)throw new Error("Safe browser writes require Web Locks.");
      result.review=JSON.stringify(makeContentPackage(items,site));
      show(result);byId("import-feedback").textContent="Validation preview complete. No changes applied.";
    }catch(error){show(result);byId("import-feedback").textContent=error.message;}
  },
  onImportApply:async(candidate,review)=>{
    if(!ready||pending||(LOCAL_MODE&&!authenticated))return;
    if(editorDirty(form)||editorDirty(siteForm)){
      byId("import-feedback").textContent="Discard or save unsaved editor changes, then preview again.";return;
    }
    if(!LOCAL_MODE){
      try{
        if(JSON.stringify(makeContentPackage(items,site))!==review)throw new Error("Content changed since preview. Review again.");
        const validated=validateContentPackage(candidate);
        await commitBrowserContent(validated.projects,validated.site);
      }catch(error){byId("import-feedback").textContent=error.message||"Browser import failed. Nothing saved.";return;}
      try{render();renderSite();openEditor(null,false);fillSiteForm();route();byId("import-feedback").textContent="Content replaced successfully. Enquiries retained.";}
      catch{requireReload("Content replaced. Reload to refresh the workspace.");}
      return;
    }
    await localAction("import-feedback",async()=>{
      await api("/api/admin/content-import/apply","PUT",{package:candidate,review,confirmation:"replace-content"});
      try{
        const snapshot=await api("/api/admin/editor-state");
        items=normalizeProjects(snapshot.projects);site=normalizeSiteSettings(snapshot.site);
        projectTokens=new Map(Object.entries(snapshot.projectTokens));siteToken=snapshot.siteToken;
        render();renderSite();openEditor(null,false);fillSiteForm();await refreshMedia();route();
        return "Content replaced successfully. Enquiries and media retained.";
      }catch(error){
        if(error.status===401)clearSession();
        requireReload("Content replaced. Reload to refresh the workspace.");
        return "Content replaced. Reload required.";
      }
    });
  },
  onLeadExport:async exportLeads=>{
    if(!ready||pending)return;
    if(LOCAL_MODE){
      await localAction("lead-export-feedback",async()=>exportLeads(await api("/api/admin/leads")));return;
    }
    try{byId("lead-export-feedback").textContent=exportLeads(leads)+(leadWarning?" Current browser state may include session-only changes.":"");}
    catch{byId("lead-export-feedback").textContent="Enquiry export failed.";}
  }
});
let revisionCursor=null;
function clearRevisionView(){
  revisionCursor=null;byId("revision-list").replaceChildren();byId("revision-detail").replaceChildren();
  byId("revision-detail").hidden=true;byId("revision-older").hidden=true;byId("revision-feedback").textContent="";
}
async function loadRevisions(older=false){
  if(!LOCAL_MODE||!authenticated||pending)return;
  await localAction("revision-feedback",async()=>{
    const data=await api("/api/admin/revisions"+(older&&revisionCursor?"?before="+revisionCursor:""));
    clearRevisionView();
    for(const item of data.items){
      const row=node("div",undefined,"revision-entry");
      row.append(node("strong",item.label),node("p",new Date(item.createdAt).toISOString()+" · "+item.operation,"muted"),
        node("p",item.changedFields.join(", "),"muted"));
      const button=node("button","View snapshot","secondary");button.type="button";
      button.addEventListener("click",()=>localAction("revision-feedback",async()=>{
        const revision=await api("/api/admin/revisions/"+item.id);
        const detail=byId("revision-detail");detail.replaceChildren();detail.hidden=false;
        detail.append(node("h3",item.label+" — "+item.operation),node("h4","Before"),node("pre",JSON.stringify(revision.before,null,2)),
          node("h4","After"),node("pre",JSON.stringify(revision.after,null,2)));
        for(const side of ["before","after"]){
          if(!revision[side])continue;
          const restore=node("button","Review restore "+side,"secondary");restore.type="button";
          restore.addEventListener("click",()=>reviewRecovery(item.id,side));detail.append(restore);
        }
        return "Historical snapshot loaded.";
      }));row.append(button);byId("revision-list").append(row);
    }
    revisionCursor=data.nextBefore;byId("revision-older").hidden=revisionCursor===null;
    return data.items.length?data.items.length+" recent revisions. Load recent changes to return to the first page.":"No recorded changes yet.";
  });
}
async function reviewRecovery(id,side){
  await localAction("revision-feedback",async()=>{
    const result=await api("/api/admin/revisions/"+id+"/restore-preview?side="+side);
    const detail=byId("revision-detail");detail.replaceChildren();detail.hidden=false;
    detail.append(node("h3","Recovery preview"),node("p",result.recreate?"Recreate the property with its original ID at the end of the list.":"Replace this resource with the selected snapshot."),
      node("p","Changed fields: "+(result.changedFields.join(", ")||"None")),
      node("h4","Current saved content"),node("pre",JSON.stringify(result.current,null,2)),
      node("h4","Proposed restored content"),node("pre",JSON.stringify(result.target,null,2)));
    if(result.kind==="project")detail.append(node("p","Resulting publication status: "+result.target.status));
    if(result.missingMedia.length)detail.append(node("p","Blocked: missing images "+result.missingMedia.join(", ")));
    if(result.slugConflict)detail.append(node("p","Blocked: another property uses this slug."));
    if(result.unchanged)detail.append(node("p","Already matches current content."));
    if(!result.missingMedia.length&&!result.slugConflict&&!result.unchanged){
      const button=node("button","Restore reviewed snapshot","secondary");button.type="button";button.id="restore-revision";
      button.addEventListener("click",async()=>{
        if(editorDirty(form)||editorDirty(siteForm)){byId("revision-feedback").textContent="Save or discard unsaved editor changes first.";return;}
        if(!confirm("Restore the reviewed historical content? Publication status may change. The current state will be recorded in history."))return;
        button.remove();
        await localAction("revision-feedback",async()=>{
          await api("/api/admin/revisions/"+id+"/restore","PUT",{side,review:result.review,confirmation:"restore-snapshot"});
          clearRevisionView();
          try{
            const snapshot=await api("/api/admin/editor-state");
            items=normalizeProjects(snapshot.projects);site=normalizeSiteSettings(snapshot.site);
            projectTokens=new Map(Object.entries(snapshot.projectTokens));siteToken=snapshot.siteToken;
            render();renderSite();openEditor(null,false);fillSiteForm();await refreshMedia();route();
            return "Historical content restored. Load recent changes to review the new revision.";
          }catch(error){
            if(error.status===401)clearSession();
            requireReload("Content restored. Reload to refresh the workspace.");
            return "Content restored. Reload required.";
          }
        });
      });detail.append(button);
    }
    return "Recovery preview loaded. Nothing saved.";
  });
}
byId("revision-load").addEventListener("click",()=>loadRevisions());
byId("revision-older").addEventListener("click",()=>loadRevisions(true));
byId("revision-panel").hidden=!LOCAL_MODE;
function clearSession(){
  clearRevisionView();
  portabilityView.clear();
  authenticated=false;csrfToken="";projectTokens.clear();siteToken=undefined;items=items.filter(p=>p.status==="published");leads=[];tracking=normalizeTracking({});
  uploadedMedia=[];renderMediaLibrary();
  byId("hero-preview").querySelector(".uploaded-image")?.remove();
  byId("site-preview-content").replaceChildren();
  editing=null;form.reset();updateCoverPreview();updateGalleryPreview();markClean(form);fillSiteForm();byId("editor-title").textContent="New property";byId("delete").hidden=true;
  render();renderTracking();route();
}
function setPending(value){
  pending=value;
  byId("busy-status").hidden=!value;
  for(const id of ["admin-content","login-form","lead-form"]){const element=byId(id);element.inert=value;element.setAttribute("aria-busy",String(value));}
}
function requireReload(message){
  reloadRequired=true;byId("app-status").textContent=message;byId("app-status").hidden=false;
}
async function refreshAfterProjectWrite(message){
  try{
    const snapshot=await api("/api/admin/editor-state");
    items=normalizeProjects(snapshot.projects);projectTokens=new Map(Object.entries(snapshot.projectTokens));
    render();openEditor(null,false);route();await refreshMedia();return message;
  }catch(error){
    if(error.status===401)clearSession();
    requireReload(message+" Reload to refresh server data before making further changes.");
    return message+" Reload required.";
  }
}
async function localAction(feedback,action,adminRequired=true){
  if(pending||!ready||(adminRequired&&!authenticated))return;
  if(reloadRequired&&feedback!=="app-status"){byId(feedback).textContent="Reload required before further changes.";return;}
  setPending(true);
  try{byId(feedback).textContent=await action();}
  catch(error){
    if(error.status===401){clearSession();byId("login-feedback").textContent="Session expired. Sign in again.";}
    if(!(error instanceof ApiError)||error.status>=500)requireReload("Request outcome could not be confirmed. Reload to check server data before retrying.");
    else if(error.status===403&&adminRequired)requireReload("Authorization or CSRF check failed. Reload to refresh your session.");
    else if(error.status===412||error.status===428)requireReload("Saved content is stale. Copy unsaved edits before reloading.");
    byId(feedback).textContent=error instanceof ApiError?error.message:"Request could not be confirmed. Reload before retrying.";
  }finally{setPending(false);}
}
async function loadPrivate(session){
  // Stage data before revealing the workspace.
  const [snapshot,records,config,media]=await Promise.all([api("/api/admin/editor-state"),api("/api/admin/leads"),api("/api/admin/tracking"),api("/api/admin/media")]);
  const nextItems=normalizeProjects(snapshot.projects),nextSite=normalizeSiteSettings(snapshot.site),nextLeads=normalizeLeads(records),nextTracking=normalizeTracking(config);
  csrfToken=session.csrfToken;items=nextItems;site=nextSite;projectTokens=new Map(Object.entries(snapshot.projectTokens));siteToken=snapshot.siteToken;
  leads=nextLeads;tracking=nextTracking;uploadedMedia=media;authenticated=true;renderMediaLibrary();fillSiteForm();renderSite();
}
byId("login-form").addEventListener("submit",async event=>{
  event.preventDefault();if(!LOCAL_MODE||!ready||pending||authenticated)return;
  if(reloadRequired){byId("login-feedback").textContent="Reload before signing in again.";return;}
  const loginForm=event.currentTarget;const token=loginForm.elements.namedItem("token").value;
  loginForm.reset();setPending(true);
  try{const session=await api("/api/auth/login","POST",{token});await loadPrivate(session);render();renderTracking();route();byId("login-feedback").textContent="";}
  catch(error){clearSession();byId("login-feedback").textContent=error instanceof ApiError?error.message:"Login or loading failed. Try again.";}
  finally{setPending(false);}
});
byId("logout").addEventListener("click",async()=>{
  if((editorDirty(form)||editorDirty(siteForm))&&!confirm("Sign out and discard unsaved content edits?"))return;
  await localAction("app-status",async()=>{await api("/api/auth/logout","POST");clearSession();location.reload();return "Signed out.";});
  if(authenticated&&byId("app-status").textContent)byId("app-status").hidden=false;
});
async function bootstrap(){
  if(LOCAL_MODE){
    byId("mode-notice").textContent="Local full-stack edition · SQLite storage · Fictional data only.";
    byId("admin-mode").textContent="Content operations / Local server";
    byId("admin-description").textContent="Manage website content stored on the local server.";
    byId("reset").closest(".maintenance").hidden=true;
    byId("seo-help").textContent="Title and description are rendered by the local server on published project pages.";
    byId("app-status").hidden=false;byId("app-status").textContent="Loading local CMS…";route();
    try{
      const [projects,settings]=await Promise.all([api("/api/projects"),api("/api/settings")]);
      items=normalizeProjects(projects);site=normalizeSiteSettings(settings);
      try{const session=await api("/api/auth/session");await loadPrivate(session);}
      catch(error){if(error.status!==401)byId("login-feedback").textContent="Unable to restore session. Sign in again.";}
      ready=true;byId("app-status").hidden=true;
    }catch{byId("app-status").textContent="Local server data unavailable. Reload to retry. Demo storage is not used.";return;}
  }
  render();renderSite();fillSiteForm();renderTracking();markClean(form);
  byId("site-feedback").textContent=siteWarning;byId("tracking-feedback").textContent=trackingWarning;
  route();
}
// Handle deliberate public navigation without moving interactive controls. Preserve native links,
 // modifier-clicks, cross-view navigation and back/forward hash routing.
document.addEventListener("click",event=>{
  if(event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey||!ready||byId("public").hidden)return;
  const link=event.target.closest?.("a[href]");
  if(!link||link.hasAttribute("download")||(link.target&&link.target!=="_self"))return;
  const hash=link.getAttribute("href");
  if(!["#public","#projects","#consultation","#admin","#admin/overview","#admin/campaigns","#admin/settings","#admin/leads"].includes(hash))return;
  event.preventDefault();
  const publicAnchor=["#public","#projects","#consultation"].includes(hash);
  if(location.hash===hash){if(publicAnchor)scrollPublicAnchor(hash,true);return;}
  history.pushState(null,"",hash);
  route({smoothPublic:publicAnchor});
});
window.addEventListener("hashchange",route);
bootstrap();