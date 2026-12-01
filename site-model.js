"use strict";
const DEFAULT_SITE=Object.freeze({
  "brand": "FORM & FIELD",
  "heroEyebrow": "A considered way to live / 01",
  "heroTitle": "Spaces for\nwhat's next.",
  "heroDescription": "Discover a collection of thoughtfully imagined homes and urban destinations.",
  "heroButton": "Explore properties",
  "heroImage": "hero",
  "collectionEyebrow": "The collection",
  "collectionTitle": "Featured properties",
  "footer": "Fictional brand · Independent CMS portfolio project"
});
const SITE_LIMITS=Object.freeze({
  "brand": 60,
  "heroEyebrow": 80,
  "heroTitle": 100,
  "heroDescription": 300,
  "heroButton": 40,
  "collectionEyebrow": 80,
  "collectionTitle": 80,
  "footer": 160
});
function normalizeSiteSettings(input){
  if(!input||typeof input!=="object"||Array.isArray(input))throw new Error("Invalid website settings");
  const result={};
  for(const [key,max] of Object.entries(SITE_LIMITS)){
    const raw=Object.hasOwn(input,key)?input[key]:DEFAULT_SITE[key];
    if(typeof raw!=="string"||!raw.trim()||textLength(raw.trim())>max)throw new Error("Invalid setting: "+key);
    result[key]=raw.trim();
  }
  result.heroImage=normalizeMediaKey(input.heroImage,DEFAULT_SITE.heroImage);
  return result;
}
