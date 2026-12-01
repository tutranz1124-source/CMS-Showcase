"use strict";
const KEY = "form-field.cms.v1";
const seed = [
  {id: "p1", title: "The Canopy", location: "Garden District · Fictional", description: "A quiet residential collection built around open green spaces.", status: "published", landingUrl: "./landing-demo.html"},
  {id: "p2", title: "Meridian House", location: "Riverside · Fictional", description: "Contemporary homes with a connection to the waterfront.", status: "published"},
  {id: "p3", title: "Studio Quarter", location: "Arts District · Fictional", description: "A mixed-use concept for creative urban living.", status: "draft"}
];
const byId = id => document.getElementById(id);
const form = byId("editor");
let editing = null;
let warning = "";
function fresh(){return normalizeProjects(seed);}
function load(){
  try {
    const raw = localStorage.getItem(KEY);
    if(raw===null)return fresh();
    const data=JSON.parse(raw);
    return normalizeProjects(data);
  } catch {
    warning="Stored demo data is unavailable or invalid. Showing defaults; reset or save to replace it.";
    return fresh();
  }
}
let items=load();
function persist(next){
  try { localStorage.setItem(KEY,JSON.stringify(next)); }
  catch { warning="Browser storage unavailable. Changes are session-only."; items=next; render(); return false; }
  warning=""; items=next;render();return true;
}
function node(tag,text,className){
  const el=document.createElement(tag);
  if(text!==undefined)el.textContent=text;
  if(className)el.className=className;
  return el;
}
function render(){
  const published=items.filter(x=>x.status==="published");
  const cards=byId("cards");cards.replaceChildren();
  for(const item of published){
    const card=node("article",undefined,"property");
    const art=node("div",undefined,"property-art");art.setAttribute("aria-hidden","true");
    const link=node("a","View project","button");link.href="#project/"+item.slug;
    card.append(art,node("h3",item.title),node("p",item.location,"muted"),node("p",item.description),link);cards.append(card);
  }
  if(!published.length)cards.append(node("p","No published properties."));
  const stats=byId("stats");stats.replaceChildren();
  for(const [label,count] of [["Properties",items.length],["Published",published.length],["Drafts",items.length-published.length]]){
    const stat=node("div",undefined,"stat");stat.append(node("strong",String(count)),node("span",label,"muted"));stats.append(stat);
  }
  const rows=byId("rows");rows.replaceChildren();
  for(const item of items){
    const row=node("div",undefined,"record");const details=node("div");
    details.append(node("strong",item.title),node("div",item.status+" · /"+item.slug,"muted"));
    if(item.landingUrl)details.append(node("div",item.landingUrl==="./landing-demo.html"?"Sample campaign linked":"External campaign linked","muted"));
    if(item.status==="published"){const link=node("a","View live demo page","muted");link.href="#project/"+item.slug;details.append(link);}
    const edit=node("button","Edit","secondary");edit.type="button";edit.addEventListener("click",()=>openEditor(item.id));row.append(details,edit);rows.append(row);
  }
  if(!items.length)rows.append(node("p","No properties. Create one to begin."));
  byId("feedback").textContent=warning;
}
function openEditor(id){
  editing=id;form.reset();const item=items.find(x=>x.id===id);
  byId("editor-title").textContent=item?"Edit property":"New property";
  if(item)for(const field of ["title","slug","location","description","status","landingUrl"])form.elements.namedItem(field).value=item[field];
  byId("delete").hidden=!item;
  form.elements.namedItem("title").focus();
}
form.addEventListener("submit",event=>{
  event.preventDefault();const data=new FormData(form);
  const item={id:editing|| (globalThis.crypto?.randomUUID?.() ?? ("p"+Date.now()+"-"+Math.random().toString(36).slice(2))),title:String(data.get("title")).trim(),location:String(data.get("location")).trim(),description:String(data.get("description")).trim(),status:String(data.get("status"))};
  const used=new Set(items.filter(x=>x.id!==editing).map(x=>x.slug));
  const rawSlug=String(data.get("slug")).trim();
  item.slug=rawSlug||availableSlug(item.title,used);
  if(!validSlug(item.slug)||used.has(item.slug)){byId("feedback").textContent="Use a unique URL slug with lowercase letters, digits and single hyphens.";return;}
  try{item.landingUrl=normalizeLandingUrl(data.get("landingUrl"));}catch{byId("feedback").textContent="Enter a valid HTTPS campaign URL, use the sample, or leave it blank.";return;}
  let next;
  try{next=normalizeProjects(editing?items.map(x=>x.id===editing?item:x):[...items,item]);}catch{byId("feedback").textContent="Complete all fields within their length limits.";return;}
  const saved=persist(next);openEditor(null);
  byId("feedback").textContent=saved?"Property saved. Website preview updated.":warning;
});
byId("use-demo-landing").addEventListener("click",()=>{form.elements.namedItem("landingUrl").value="./landing-demo.html";});
byId("add").addEventListener("click",()=>openEditor(null));
byId("cancel").addEventListener("click",()=>openEditor(null));
byId("delete").addEventListener("click",()=>{
  const item=items.find(x=>x.id===editing);
  if(!item||!confirm("Delete this property and remove its public page?"))return;
  const saved=persist(items.filter(x=>x.id!==item.id));openEditor(null);
  byId("feedback").textContent=saved?"Property deleted.":warning;
});
byId("reset").addEventListener("click",()=>{
  if(!confirm("Replace this browser\'s project demo data with fictional defaults?"))return;
  const saved=persist(fresh());openEditor(null);byId("feedback").textContent=saved?"Demo reset.":warning;
});
function route(){
  const settingsView=location.hash==="#admin/settings";
  const admin=location.hash==="#admin"||settingsView;
  byId("projects-admin").hidden=settingsView;
  byId("settings-admin").hidden=!settingsView;
  for(const [id,active] of [["projects-tab",!settingsView],["settings-tab",settingsView]]){if(active)byId(id).setAttribute("aria-current","page");else byId(id).removeAttribute("aria-current");}
  const detail=location.hash.startsWith("#project/");
  byId("admin").hidden=!admin;byId("public").hidden=admin||detail;byId("project-detail").hidden=!detail;
  const content=byId("detail-content");content.replaceChildren();
  if(detail){const item=publishedProject(items,location.hash.slice(9));
    if(item){const art=node("div",undefined,"property-art detail-art");art.setAttribute("aria-hidden","true");content.append(node("h1",item.title,"admin-title"),node("p",item.location,"muted"),art,node("p",item.description));
      const landing=landingForProject(item);
      if(landing){const campaign=node("a","Explore campaign","button");campaign.href=landing;
        if(landing.startsWith("https://")){campaign.target="_blank";campaign.rel="noopener noreferrer";content.append(campaign,node("p","Opens the external campaign website in a new tab.","muted"));}
        else{content.append(campaign,node("p","Bundled fictional campaign page.","muted"));}
      }
    }
    else{content.append(node("h1","Project not available","admin-title"),node("p","This project may be unpublished, removed or available only in another browser."));}
    document.title=(item?item.title:"Project not available")+" — "+site.brand;
  }else{document.title=(admin?(settingsView?"Website settings":"CMS workspace"):site.brand)+" — CMS Showcase";}
  if(location.hash==="#projects")requestAnimationFrame(()=>byId("projects").scrollIntoView());
  else window.scrollTo(0,0);
  document.querySelectorAll(".topbar nav a").forEach(a=>{
    if(a.getAttribute("href")===(admin?"#admin":"#public"))a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");
  });
}
// Independent keys keep website settings and project reset operations isolated.
const SITE_KEY="form-field.cms.site.v1";
const siteForm=byId("site-editor");
let siteWarning="";
function loadSite(){
  try{const raw=localStorage.getItem(SITE_KEY);return normalizeSiteSettings(raw===null?{}:JSON.parse(raw));}
  catch{siteWarning="Website settings could not be loaded. Defaults are displayed.";return normalizeSiteSettings({});}
}
let site=loadSite();
const siteElements={brand:"site-brand",heroEyebrow:"hero-eyebrow",heroTitle:"hero-title",heroDescription:"hero-description",heroButton:"hero-button",collectionEyebrow:"collection-eyebrow",collectionTitle:"collection-title",footer:"footer-text"};
function renderSite(){
  for(const [key,id] of Object.entries(siteElements))byId(id).textContent=site[key];
  byId("footer-brand").textContent=site.brand;
}
function fillSiteForm(){for(const key of Object.keys(SITE_LIMITS))siteForm.elements.namedItem(key).value=site[key];}
function saveSite(next,message){
  try{localStorage.setItem(SITE_KEY,JSON.stringify(next));siteWarning="";}
  catch{siteWarning="Browser storage unavailable. Website changes are session-only.";}
  site=next;renderSite();fillSiteForm();route();
  byId("site-feedback").textContent=siteWarning||message;
}
siteForm.addEventListener("submit",event=>{
  event.preventDefault();
  let next;
  try{next=normalizeSiteSettings(Object.fromEntries(new FormData(siteForm)));}
  catch{byId("site-feedback").textContent="Complete all website fields within their length limits.";return;}
  saveSite(next,"Website settings saved.");
});
byId("site-discard").addEventListener("click",()=>{fillSiteForm();byId("site-feedback").textContent=siteWarning||"Unsaved changes discarded.";});
byId("site-reset").addEventListener("click",()=>{if(confirm("Restore default website text? Projects will not change."))saveSite(normalizeSiteSettings({}),"Website defaults restored.");});
window.addEventListener("hashchange",route);
render();renderSite();fillSiteForm();byId("site-feedback").textContent=siteWarning;route();