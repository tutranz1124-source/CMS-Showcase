"use strict";
function slugify(value){return String(value).normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[đĐ]/g,"d").toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"").slice(0,80).replace(/-+$/g,"");}

function validSlug(value){return typeof value==="string"&&value.length<=80&&/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(value);}

function availableSlug(title,used){const base=slugify(title)||"project";let candidate=base;let i=2;while(used.has(candidate)){const suffix="-"+i++;candidate=base.slice(0,80-suffix.length).replace(/-+$/g,"")+suffix;}return candidate;}

function requiredProjectText(value,max){return typeof value==="string"&&value.trim().length>0&&textLength(value)<=max;}

const MEDIA_KEYS=Object.freeze(["hero","canopy","meridian","studio","interior"]);
function isUploadedMedia(value){return typeof value==="string"&&/^upload-[0-9a-f]{32}$/.test(value);}
function normalizeMediaKey(value,fallback,allowAuto=false){
  if(value===undefined)return fallback;
  if(!MEDIA_KEYS.includes(value)&&!(allowAuto&&value==="auto")&&!(typeof LOCAL_MODE!=="undefined"&&LOCAL_MODE&&isUploadedMedia(value)))throw new Error("Invalid image selection");
  return value;
}
function normalizeCover(item){
  const coverImage=normalizeMediaKey(item.coverImage,"auto",true);
  const coverAlt=item.coverAlt===undefined?"":item.coverAlt;
  if(typeof coverAlt!=="string"||textLength(coverAlt.trim())>160)throw new Error("Invalid image description");
  return {coverImage,coverAlt:coverAlt.trim()};
}
const PROPERTY_TYPES=Object.freeze(["","Residential","Mixed-use","Commercial","Other"]);
const DEVELOPMENT_STAGES=Object.freeze(["","Concept","Planned","Under construction","Completed"]);
function normalizePropertyContent(item){
  const propertyType=item.propertyType===undefined?"":item.propertyType;
  const developmentStage=item.developmentStage===undefined?"":item.developmentStage;
  const extendedDescription=item.extendedDescription===undefined?"":item.extendedDescription;
  const highlights=item.highlights===undefined?[]:item.highlights;
  const gallery=item.gallery===undefined?[]:item.gallery;
  if(!PROPERTY_TYPES.includes(propertyType)||!DEVELOPMENT_STAGES.includes(developmentStage))throw new Error("Invalid property classification");
  if(typeof extendedDescription!=="string"||textLength(extendedDescription.trim())>2000)throw new Error("Invalid extended description");
  if(!Array.isArray(highlights)||highlights.length>5||!highlights.every(value=>typeof value==="string"&&value.trim()&&textLength(value.trim())<=100))throw new Error("Use up to five highlights of 100 characters");
  if(!Array.isArray(gallery)||gallery.length>3||new Set(gallery).size!==gallery.length)throw new Error("Choose up to three distinct gallery images");
  for(const key of gallery){if(typeof key!=="string")throw new Error("Invalid gallery image");normalizeMediaKey(key,"");}
  return {propertyType,developmentStage,extendedDescription:extendedDescription.trim(),highlights:highlights.map(value=>value.trim()),gallery:[...gallery]};
}
function normalizeProjects(data){if(!Array.isArray(data))throw new Error("Invalid projects");const used=new Set(),ids=new Set();const fields={title:80,location:100,description:500};for(const item of data){if(!item||typeof item.id!=="string"||!item.id.trim()||ids.has(item.id)||!["draft","published"].includes(item.status)||!Object.entries(fields).every(([k,max])=>requiredProjectText(item[k],max)))throw new Error("Invalid project");ids.add(item.id);if(item.slug!==undefined){if(!validSlug(item.slug)||used.has(item.slug))throw new Error("Invalid or duplicate slug");used.add(item.slug);}}return data.map(item=>{const landingUrl=normalizeLandingUrl(item.landingUrl);const seo=normalizeProjectSeo(item);const cover=normalizeCover(item);if(item.slug!==undefined)return {...item,landingUrl,...seo,...cover,...normalizePropertyContent(item)};const slug=availableSlug(item.title,used);used.add(slug);return {...item,slug,landingUrl,...seo,...cover,...normalizePropertyContent(item)};});}

function publishedProject(items,slug){return items.find(item=>item.slug===slug&&item.status==="published")||null;}

function normalizeLandingUrl(value){
  if(value===undefined||value==="")return "";
  if(typeof value!=="string")throw new Error("Invalid landing URL");
  const raw=value.trim();
  if(!raw)return "";
  if(raw==="./landing-demo.html")return raw;
  if(raw.length>2048||/[\s\\\u0000-\u001f\u007f]/u.test(raw)||!/^https:\/\//i.test(raw))throw new Error("Use a valid HTTPS landing URL");
  let url;
  try{url=new URL(raw);}catch{throw new Error("Invalid landing URL");}
  if(url.protocol!=="https:"||!url.hostname||url.username||url.password||url.href.length>2048)throw new Error("Invalid landing URL");
  return url.href;
}

function landingForProject(item){return item&&item.status==="published" ? normalizeLandingUrl(item.landingUrl) : "";}

function chooseDemoSlug(rawSlug,title,previous,used){return rawSlug||previous?.slug||availableSlug(title,used);}

function resolveEnquiry(hash,projects){
  if(hash==="#consultation?source=sample-campaign")return {projectId:"",source:"sample-campaign",unavailable:false};
  if(hash.startsWith("#consultation/")){
    const [slug,source]=hash.slice("#consultation/".length).split("?",2);
    const project=publishedProject(projects,slug);
    if(!project)return {projectId:"",source:"website",unavailable:true};
    return {projectId:project.id,source:source==="source=sample-campaign"&&project.landingUrl==="./landing-demo.html"?"sample-campaign":"project",unavailable:false};
  }
  return {projectId:"",source:"website",unavailable:false};
}
