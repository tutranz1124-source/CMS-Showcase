"use strict";
function textLength(value){return Array.from(value).length;}

function optionalText(value,max){if(value===undefined)return "";if(typeof value!=="string"||textLength(value.trim())>max)throw new Error("Invalid text");return value.trim();}

function normalizeProjectSeo(item){return {seoTitle:optionalText(item.seoTitle,70),seoDescription:optionalText(item.seoDescription,160)};}

function normalizeTracking(input){
  if(!input||typeof input!=="object"||Array.isArray(input))throw new Error("Invalid tracking settings");
  const result={ga4:optionalText(input.ga4,40),googleAds:optionalText(input.googleAds,40),metaPixel:optionalText(input.metaPixel,30)};
  if((result.ga4&&!/^G-[A-Z0-9]{4,20}$/.test(result.ga4))||(result.googleAds&&!/^AW-[0-9]{5,20}$/.test(result.googleAds))||(result.metaPixel&&!/^[0-9]{5,25}$/.test(result.metaPixel)))throw new Error("Invalid tracking identifier");
  return result;
}

const UTM_FIELDS=Object.freeze(["utm_source","utm_medium","utm_campaign"]);
function normalizeAttribution(input){
  const result={};
  for(const key of UTM_FIELDS){
    const value=input?.[key];
    // Only short campaign labels, not complete URLs, click IDs, or contact fields.
    if(typeof value==="string"&&/^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$/.test(value))result[key]=value;
  }
  return result;
}

function pageMetadata(site,project,admin,missing){
  if(admin)return {title:"CMS workspace — "+site.brand,description:"Fictional CMS administration demo."};
  if(missing)return {title:"Project not available — "+site.brand,description:"This fictional property is not available."};
  if(project)return {title:project.seoTitle||project.title+" — "+site.brand,description:project.seoDescription||project.description.slice(0,160)};
  return {title:site.brand+" — CMS Showcase",description:site.heroDescription.slice(0,160)};
}

// Build a first-party enquiry URL, not a tracking redirect or external landing URL.
function campaignEnquiryUrl(base,project,labels){
  if(!project||project.status!=="published"||!project.landingUrl||!validSlug(project.slug))throw new Error("Choose a published linked property");
  const normalized=normalizeAttribution(labels);
  if(!UTM_FIELDS.every(key=>normalized[key]&&normalized[key]===labels[key]))throw new Error("Complete all three campaign labels using the allowed characters");
  const url=new URL(base);
  if(!["http:","https:"].includes(url.protocol))throw new Error("Open the CMS over HTTP or HTTPS");
  url.search=new URLSearchParams(normalized).toString();
  url.hash="consultation/"+project.slug+(project.landingUrl==="./landing-demo.html"?"?source=sample-campaign":"");
  return url.href;
}
