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
