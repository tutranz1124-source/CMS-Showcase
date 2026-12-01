"use strict";
function slugify(value){return String(value).normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[đĐ]/g,"d").toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"").slice(0,80).replace(/-+$/g,"");}

function validSlug(value){return typeof value==="string"&&value.length<=80&&/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(value);}

function availableSlug(title,used){const base=slugify(title)||"project";let candidate=base;let i=2;while(used.has(candidate)){const suffix="-"+i++;candidate=base.slice(0,80-suffix.length).replace(/-+$/g,"")+suffix;}return candidate;}

function normalizeProjects(data){if(!Array.isArray(data))throw new Error("Invalid projects");const used=new Set(),ids=new Set();const fields={title:80,location:100,description:500};for(const item of data){if(!item||typeof item.id!=="string"||!item.id.trim()||ids.has(item.id)||!["draft","published"].includes(item.status)||!Object.entries(fields).every(([k,max])=>typeof item[k]==="string"&&item[k].trim()&&item[k].length<=max))throw new Error("Invalid project");ids.add(item.id);if(item.slug!==undefined){if(!validSlug(item.slug)||used.has(item.slug))throw new Error("Invalid or duplicate slug");used.add(item.slug);}}return data.map(item=>{if(item.slug!==undefined)return {...item};const slug=availableSlug(item.title,used);used.add(slug);return {...item,slug};});}

function publishedProject(items,slug){return items.find(item=>item.slug===slug&&item.status==="published")||null;}
