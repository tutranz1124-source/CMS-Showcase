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
      typeof item.projectId!=="string"||item.projectId.length>100||typeof item.projectTitle!=="string"||item.projectTitle.length>80||
      Boolean(item.projectId)!==Boolean(item.projectTitle)||typeof item.note!=="string"||item.note.length>300)throw new Error("Invalid lead");
    ids.add(item.id);
    return {id:item.id,createdAt:item.createdAt,topic:item.topic,source:item.source,status:item.status,projectId:item.projectId,projectTitle:item.projectTitle,note:item.note,attribution:normalizeAttribution(item.attribution)};
  });
}

function makeDemoLead({id,createdAt,topic,source,projectId,attribution},projects){
  const project=projectId?projects.find(p=>p.id===projectId&&p.status==="published"):null;
  if(projectId&&!project)throw new Error("Project is unavailable");
  return normalizeLeads([{id,createdAt,topic,source,status:"new",projectId:project?.id||"",projectTitle:project?.title||"",note:"",attribution}])[0];
}
