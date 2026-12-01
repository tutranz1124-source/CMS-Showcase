"use strict";
const LEAD_TOPICS=Object.freeze(["Property information","Book a viewing","Pricing information"]);
const LEAD_SOURCES=Object.freeze(["website","project","sample-campaign"]);
const LEAD_STATES=Object.freeze(["new","contacted","closed"]);
function normalizeLeads(data){
  if(!Array.isArray(data)||data.length>500)throw new Error("Invalid lead list");
  const ids=new Set();
  return data.map(item=>{
    if(!item||typeof item.id!=="string"||!item.id.trim()||ids.has(item.id)||item.id.length>100||
      !Number.isInteger(item.createdAt)||item.createdAt<0||item.createdAt>8640000000000000||
      !LEAD_TOPICS.includes(item.topic)||!LEAD_SOURCES.includes(item.source)||!LEAD_STATES.includes(item.status)||
      typeof item.projectId!=="string"||item.projectId.length>100||typeof item.projectTitle!=="string"||textLength(item.projectTitle)>80||
      Boolean(item.projectId)!==Boolean(item.projectTitle)||typeof item.note!=="string"||textLength(item.note)>300)throw new Error("Invalid lead");
    ids.add(item.id);
    return {id:item.id,createdAt:item.createdAt,topic:item.topic,source:item.source,status:item.status,projectId:item.projectId,projectTitle:item.projectTitle,note:item.note,attribution:normalizeAttribution(item.attribution)};
  });
}

function makeDemoLead({id,createdAt,topic,source,projectId,attribution},projects){
  const project=projectId?projects.find(p=>p.id===projectId&&p.status==="published"):null;
  if(projectId&&!project)throw new Error("Project is unavailable");
  return normalizeLeads([{id,createdAt,topic,source,status:"new",projectId:project?.id||"",projectTitle:project?.title||"",note:"",attribution}])[0];
}

function leadCounts(records){const counts={new:0,contacted:0,closed:0};for(const record of records)if(Object.hasOwn(counts,record.status))counts[record.status]++;return counts;}

function leadProjectTitle(lead,projectsById){if(!lead.projectTitle)return "General enquiry";const current=projectsById.get(lead.projectId);return current?current.title:lead.projectTitle+" (removed project)";}

function campaignLeadCounts(records,projectId,labels=null){
  const matching=records.filter(record=>record.projectId===projectId&&record.attribution?.utm_campaign&&
    (!labels||UTM_FIELDS.every(key=>record.attribution[key]===labels[key])));
  return {total:matching.length,new:matching.filter(record=>record.status==="new").length};
}

// Aggregate once per workspace render instead of scanning all leads per property.
function campaignCountsByProject(records){
  const result=new Map();
  for(const record of records){
    if(!record.projectId||!record.attribution?.utm_campaign)continue;
    const counts=result.get(record.projectId)||{total:0,new:0};
    counts.total++;if(record.status==="new")counts.new++;
    result.set(record.projectId,counts);
  }
  return result;
}
