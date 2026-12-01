"use strict";
const KEY = "form-field.cms.v1";
const seed = [
  {id: "p1", title: "The Canopy", location: "Garden District · Fictional", description: "A quiet residential collection built around open green spaces.", status: "published"},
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
    if(item.status==="published"){const link=node("a","View live demo page","muted");link.href="#project/"+item.slug;details.append(link);}
    const edit=node("button","Edit","secondary");edit.type="button";edit.addEventListener("click",()=>openEditor(item.id));row.append(details,edit);rows.append(row);
  }
  if(!items.length)rows.append(node("p","No properties. Create one to begin."));
  byId("feedback").textContent=warning;
}
function openEditor(id){
  editing=id;form.reset();const item=items.find(x=>x.id===id);
  byId("editor-title").textContent=item?"Edit property":"New property";
  if(item)for(const field of ["title","slug","location","description","status"])form.elements.namedItem(field).value=item[field];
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
  let next;
  try{next=normalizeProjects(editing?items.map(x=>x.id===editing?item:x):[...items,item]);}catch{byId("feedback").textContent="Complete all fields within their length limits.";return;}
  const saved=persist(next);openEditor(null);
  byId("feedback").textContent=saved?"Property saved. Website preview updated.":warning;
});
byId("add").addEventListener("click",()=>openEditor(null));
byId("cancel").addEventListener("click",()=>openEditor(null));
byId("delete").addEventListener("click",()=>{
  const item=items.find(x=>x.id===editing);
  if(!item||!confirm("Delete this property and remove its public page?"))return;
  const saved=persist(items.filter(x=>x.id!==item.id));openEditor(null);
  byId("feedback").textContent=saved?"Property deleted.":warning;
});
byId("reset").addEventListener("click",()=>{
  if(!confirm("Replace this browser's demo data with fictional defaults?"))return;
  const saved=persist(fresh());openEditor(null);byId("feedback").textContent=saved?"Demo reset.":warning;
});
function route(){
  const admin=location.hash==="#admin";
  const detail=location.hash.startsWith("#project/");
  byId("admin").hidden=!admin;byId("public").hidden=admin||detail;byId("project-detail").hidden=!detail;
  const content=byId("detail-content");content.replaceChildren();
  if(detail){const item=publishedProject(items,location.hash.slice(9));
    if(item){const art=node("div",undefined,"property-art detail-art");art.setAttribute("aria-hidden","true");content.append(node("h1",item.title,"admin-title"),node("p",item.location,"muted"),art,node("p",item.description));}
    else{content.append(node("h1","Project not available","admin-title"),node("p","This project may be unpublished, removed or available only in another browser."));}
    document.title=(item?item.title:"Project not available")+" — FORM & FIELD";
  }else{document.title=(admin?"CMS workspace":"FORM & FIELD")+" — CMS Showcase";}
  if(location.hash==="#projects")requestAnimationFrame(()=>byId("projects").scrollIntoView());
  else window.scrollTo(0,0);
  document.querySelectorAll(".topbar nav a").forEach(a=>{
    if(a.getAttribute("href")===(admin?"#admin":"#public"))a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");
  });
}
window.addEventListener("hashchange",route);render();route();