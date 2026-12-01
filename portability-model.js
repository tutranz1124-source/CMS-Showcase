"use strict";
// Explicit export contract. No spread of arbitrary stored fields into the package.
const CONTENT_PACKAGE_FORMAT="form-field.content";
const CONTENT_PACKAGE_VERSION=1;
const PORTABLE_PROJECT_FIELDS=Object.freeze([
  "id","title","location","description","status","slug","landingUrl","seoTitle","seoDescription",
  "coverImage","coverAlt","propertyType","developmentStage","extendedDescription","highlights","gallery"
]);
function makeContentPackage(projects,settings){
  const clean=normalizeProjects(projects).map(item=>Object.fromEntries(PORTABLE_PROJECT_FIELDS.map(key=>[key,item[key]])));
  const site=normalizeSiteSettings(settings);
  const requiredMedia=[...new Set([site.heroImage,...clean.flatMap(item=>[item.coverImage,...item.gallery])].filter(isUploadedMedia))].sort();
  return {format:CONTENT_PACKAGE_FORMAT,version:CONTENT_PACKAGE_VERSION,projects:clean,site,requiredMedia};
}
// Quote every CSV cell, including headers. Prefix formula-like values even after
// leading whitespace/control characters. CSV is a report, not a lossless backup.
function csvReportCell(value){
  let text=String(value??"");
  if(/^[\s\u0000-\u001f\u007f\u200b\u200e\u200f\u202a-\u202e\u2060-\u206f\ufeff]*[=+\-@＝＋－＠]/u.test(text)||/^[\t\r\n]/.test(text))text="'"+text;
  return '"'+text.replaceAll('"','""')+'"';
}
function makeEnquiryCsv(records){
  const headers=["id","createdAtUtc","projectId","projectTitleAtSubmission","topic","source","status",...UTM_FIELDS,"note"];
  const rows=normalizeLeads(records).map(lead=>[
    lead.id,new Date(lead.createdAt).toISOString(),lead.projectId,lead.projectTitle,lead.topic,lead.source,lead.status,
    ...UTM_FIELDS.map(key=>lead.attribution[key]||""),lead.note
  ]);
  return "\ufeff"+[headers,...rows].map(row=>row.map(csvReportCell).join(",")).join("\r\n")+"\r\n";
}


// Bounded, read-only import preview. No mutation or default substitution.
const IMPORT_MAX_BYTES=2*1024*1024;
const IMPORT_MAX_PROJECTS=250;
function exactPackageKeys(value,keys,label){
  if(!value||typeof value!=="object"||Array.isArray(value)||Object.keys(value).length!==keys.length||!keys.every(key=>Object.hasOwn(value,key)))throw new Error("Invalid "+label+" fields.");
}
function validateContentPackage(value){
  exactPackageKeys(value,["format","version","projects","site","requiredMedia"],"content package");
  if(value.format!==CONTENT_PACKAGE_FORMAT||value.version!==CONTENT_PACKAGE_VERSION)throw new Error("Unsupported content package format or version.");
  if(!Array.isArray(value.projects)||value.projects.length>IMPORT_MAX_PROJECTS)throw new Error("Choose a package with at most "+IMPORT_MAX_PROJECTS+" properties.");
  exactPackageKeys(value.site,Object.keys(DEFAULT_SITE),"website settings");
  for(const item of value.projects){
    exactPackageKeys(item,PORTABLE_PROJECT_FIELDS,"property");
    if(typeof item.id!=="string"||!/^[A-Za-z0-9_-]{1,100}$/.test(item.id)||!validSlug(item.slug))throw new Error("Invalid property ID or slug.");
    if(!Array.isArray(item.gallery)||!Array.isArray(item.highlights))throw new Error("Invalid property content lists.");
    for(const key of PORTABLE_PROJECT_FIELDS){
      if(key!=="gallery"&&key!=="highlights"&&typeof item[key]!=="string")throw new Error("Invalid property field: "+key+".");
    }
  }
  if(!Object.values(value.site).every(item=>typeof item==="string"))throw new Error("Invalid website setting value.");
  const refs=[...new Set([value.site.heroImage,...value.projects.flatMap(item=>[item.coverImage,...item.gallery])].filter(isUploadedMedia))].sort();
  if(!Array.isArray(value.requiredMedia)||value.requiredMedia.length!==refs.length||!value.requiredMedia.every(isUploadedMedia)||JSON.stringify([...value.requiredMedia].sort())!==JSON.stringify(refs))throw new Error("Uploaded media manifest does not match content references.");
  if(refs.length&&!(typeof LOCAL_MODE!=="undefined"&&LOCAL_MODE))throw new Error("This package requires uploaded images. Use the local edition with the original media; the static demo supports bundled media only.");
  const strings=[...Object.values(value.site),...value.projects.flatMap(item=>Object.values(item).flat())];
  if(strings.some(item=>typeof item==="string"&&/[\uD800-\uDFFF]/u.test(item)))throw new Error("Package contains invalid Unicode text.");
  return makeContentPackage(value.projects,value.site);
}
function previewContentPackage(candidate,projects,settings,availableMedia=[]){
  const current=makeContentPackage(projects,settings);
  const previous=new Map(current.projects.map(item=>[item.id,item]));
  const incoming=new Map(candidate.projects.map(item=>[item.id,item]));
  const counts={added:0,changed:0,removed:0,unchanged:0};
  const changes=[];
  for(const item of candidate.projects){
    const before=previous.get(item.id);
    const fields=before?PORTABLE_PROJECT_FIELDS.filter(key=>JSON.stringify(before[key])!==JSON.stringify(item[key])):[];
    const kind=!before?"added":fields.length?"changed":"unchanged";
    counts[kind]++;
    if(kind!=="unchanged")changes.push({kind,id:item.id,title:item.title,fields});
  }
  for(const item of current.projects)if(!incoming.has(item.id)){counts.removed++;changes.push({kind:"removed",id:item.id,title:item.title,fields:[]});}
  const siteFields=Object.keys(candidate.site).filter(key=>candidate.site[key]!==current.site[key]);
  const media=new Set(availableMedia);
  const missingMedia=candidate.requiredMedia.filter(key=>!media.has(key));
  const orderChanged=JSON.stringify(current.projects.map(item=>item.id))!==JSON.stringify(candidate.projects.map(item=>item.id));
  return {counts,changes,siteFields,missingMedia,orderChanged,published:candidate.projects.filter(item=>item.status==="published").length};
}
