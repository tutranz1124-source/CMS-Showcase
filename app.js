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
  renderLeadProjects();
  renderLeads();
}
function openEditor(id){
  editing=id;form.reset();const item=items.find(x=>x.id===id);
  byId("editor-title").textContent=item?"Edit property":"New property";
  if(item)for(const field of ["title","slug","location","description","status","landingUrl","seoTitle","seoDescription"])form.elements.namedItem(field).value=item[field];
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
  try{Object.assign(item,normalizeProjectSeo({seoTitle:data.get("seoTitle"),seoDescription:data.get("seoDescription")}));}catch{byId("feedback").textContent="SEO title or description is too long.";return;}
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
  const leadsView=location.hash==="#admin/leads";
  const admin=location.hash==="#admin"||settingsView||leadsView;
  byId("projects-admin").hidden=settingsView||leadsView;
  byId("settings-admin").hidden=!settingsView;
  byId("leads-admin").hidden=!leadsView;
  for(const [id,active] of [["projects-tab",!settingsView&&!leadsView],["settings-tab",settingsView],["leads-tab",leadsView]]){if(active)byId(id).setAttribute("aria-current","page");else byId(id).removeAttribute("aria-current");}
  const detail=location.hash.startsWith("#project/");
  byId("admin").hidden=!admin;byId("public").hidden=admin||detail;byId("project-detail").hidden=!detail;
  const content=byId("detail-content");content.replaceChildren();
  const project=detail?publishedProject(items,location.hash.slice(9)):null;
  if(detail){const item=project;
    if(item){const art=node("div",undefined,"property-art detail-art");art.setAttribute("aria-hidden","true");content.append(node("h1",item.title,"admin-title"),node("p",item.location,"muted"),art,node("p",item.description));
      const enquire=node("a","Request sample consultation","button");enquire.href="#consultation/"+item.slug;content.append(enquire);
      const landing=landingForProject(item);
      if(landing){const campaign=node("a","Explore campaign","button");campaign.href=landing;
        if(landing.startsWith("https://")){campaign.target="_blank";campaign.rel="noopener noreferrer";content.append(campaign,node("p","Opens the external campaign website in a new tab.","muted"));}
        else{content.append(campaign,node("p","Bundled fictional campaign page.","muted"));}
      }
    }
    else{content.append(node("h1","Project not available","admin-title"),node("p","This project may be unpublished, removed or available only in another browser."));}
  }
  const meta=pageMetadata(site,project,admin,detail&&!project);
  document.title=meta.title;
  document.querySelector('meta[name="description"]').setAttribute("content",meta.description);
  if(!admin&&!detail&&!location.hash.startsWith("#consultation"))configureEnquiry("#consultation");
  if(location.hash==="#projects")requestAnimationFrame(()=>byId("projects").scrollIntoView());
  else if(location.hash==="#consultation"||location.hash==="#consultation?source=sample-campaign"||location.hash.startsWith("#consultation/")){
    configureEnquiry(location.hash);requestAnimationFrame(()=>byId("consultation").scrollIntoView());
  }else window.scrollTo(0,0);
  document.querySelectorAll(".topbar nav a").forEach(a=>{
    if(a.getAttribute("href")===(admin?"#admin":location.hash.startsWith("#consultation")?"#consultation":"#public"))a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");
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
const LEAD_KEY="form-field.cms.leads.v1";
const leadForm=byId("lead-form");
let leadWarning="";
let leadSource="website";
// Capture only the current document query; never forward attribution to external destinations.
const query=new URLSearchParams(location.search);
const attribution=normalizeAttribution(Object.fromEntries(UTM_FIELDS.map(key=>[key,query.get(key)])));
function attributionText(value){return UTM_FIELDS.filter(key=>value[key]).map(key=>key+"="+value[key]).join(" · ");}
function loadLeads(){
  try{const raw=localStorage.getItem(LEAD_KEY);return normalizeLeads(raw===null?[]:JSON.parse(raw));}
  catch{leadWarning="Lead storage unavailable or invalid. No records loaded.";return [];}
}
let leads=loadLeads();
function persistLeads(next){
  const normalized=normalizeLeads(next);
  try{localStorage.setItem(LEAD_KEY,JSON.stringify(normalized));leadWarning="";}
  catch{leadWarning="Browser storage unavailable. Lead changes are session-only.";}
  leads=normalized;renderLeads();return !leadWarning;
}
function renderLeadProjects(){
  const select=leadForm.elements.namedItem("projectId");
  const previous=select.value;
  select.replaceChildren(new Option("General enquiry",""));
  for(const item of items.filter(p=>p.status==="published"))select.add(new Option(item.title,item.id));
  select.value=items.some(p=>p.id===previous&&p.status==="published")?previous:"";
}
function configureEnquiry(hash){
  leadSource="website";
  let projectId="";
  if(hash==="#consultation?source=sample-campaign")leadSource="sample-campaign";
  else if(hash.startsWith("#consultation/")){
    const project=publishedProject(items,hash.slice("#consultation/".length));
    if(project){projectId=project.id;leadSource="project";}
  }
  renderLeadProjects();leadForm.elements.namedItem("projectId").value=projectId;
  byId("lead-source").textContent="Demo source: "+leadSource;
  byId("lead-attribution").textContent=attributionText(attribution);
  byId("lead-feedback").textContent="";
}
function renderLeads(){
  const rows=byId("lead-rows");rows.replaceChildren();
  byId("lead-stats").textContent=LEAD_STATES.map(s=>s+": "+leads.filter(l=>l.status===s).length).join(" · ");
  for(const lead of [...leads].sort((a,b)=>b.createdAt-a.createdAt)){
    const entry=node("article",undefined,"lead-entry");
    const current=items.find(p=>p.id===lead.projectId);
    const title=lead.projectTitle?(current?current.title:lead.projectTitle+" (removed project)"):"General enquiry";
    entry.append(node("strong","Sample visitor · "+lead.topic),node("p",title+" · "+lead.source+" · "+new Date(lead.createdAt).toLocaleString(),"muted"));
    const campaign=attributionText(lead.attribution);if(campaign)entry.append(node("p",campaign,"muted"));
    const editor=node("form");
    const stateLabel=node("label","Status");const state=node("select");
    for(const value of LEAD_STATES)state.add(new Option(value,value));
    state.value=lead.status;stateLabel.append(state);
    const noteLabel=node("label","Internal demo note");const note=node("textarea");note.maxLength=300;note.rows=2;note.value=lead.note;noteLabel.append(note);
    const save=node("button","Save");save.type="submit";
    editor.append(stateLabel,noteLabel,save);
    editor.addEventListener("submit",event=>{
      event.preventDefault();
      try{const saved=persistLeads(leads.map(l=>l.id===lead.id?{...l,status:state.value,note:note.value.trim()}:l));byId("lead-admin-feedback").textContent=saved?"Lead updated.":leadWarning;}
      catch{byId("lead-admin-feedback").textContent="Invalid lead update.";}
    });
    entry.append(editor);rows.append(entry);
  }
  if(!leads.length)rows.append(node("p","No enquiries yet. Submit a sample enquiry from the website."));
  byId("lead-admin-feedback").textContent=leadWarning;
}
leadForm.addEventListener("submit",event=>{
  event.preventDefault();
  if(leads.length>=500){byId("lead-feedback").textContent="Demo limit reached. Clear leads in CMS before continuing.";return;}
  const data=new FormData(leadForm);
  try{
    const lead=makeDemoLead({id:globalThis.crypto?.randomUUID?.()??("l"+Date.now()+"-"+Math.random().toString(36).slice(2)),createdAt:Date.now(),topic:data.get("topic"),source:leadSource,projectId:data.get("projectId"),attribution},items);
    const saved=persistLeads([...leads,lead]);
    byId("lead-feedback").textContent=saved?"Sample enquiry saved. View it in CMS Leads.":leadWarning;
  }catch{byId("lead-feedback").textContent="Unable to submit this sample enquiry.";}
});
byId("lead-reset").addEventListener("click",()=>{if(confirm("Clear all fictional enquiries? Projects and website settings will not change.")){const saved=persistLeads([]);byId("lead-admin-feedback").textContent=saved?"Demo leads cleared.":leadWarning;}});
const TRACKING_KEY="form-field.cms.tracking.v1";
const trackingForm=byId("tracking-editor");
let trackingWarning="";
function loadTracking(){try{const raw=localStorage.getItem(TRACKING_KEY);return normalizeTracking(raw===null?{}:JSON.parse(raw));}catch{trackingWarning="Tracking configuration unavailable; showing defaults.";return normalizeTracking({});}}
let tracking=loadTracking();
function renderTracking(){for(const key of Object.keys(tracking))trackingForm.elements.namedItem(key).value=tracking[key];byId("tracking-preview").textContent=JSON.stringify({mode:"preview-only",...tracking},null,2);}
function saveTracking(next){try{localStorage.setItem(TRACKING_KEY,JSON.stringify(next));trackingWarning="";}catch{trackingWarning="Browser storage unavailable; changes are session-only.";}tracking=next;renderTracking();byId("tracking-feedback").textContent=trackingWarning||"Configuration saved (preview only).";}
trackingForm.addEventListener("submit",event=>{event.preventDefault();try{saveTracking(normalizeTracking(Object.fromEntries(new FormData(trackingForm))));}catch{byId("tracking-feedback").textContent="Check the identifier formats shown in the fields.";}});
byId("tracking-reset").addEventListener("click",()=>{if(confirm("Clear demo tracking identifiers?"))saveTracking(normalizeTracking({}));});
renderTracking();byId("tracking-feedback").textContent=trackingWarning;
window.addEventListener("hashchange",route);
render();renderSite();fillSiteForm();byId("site-feedback").textContent=siteWarning;configureEnquiry(location.hash);route();