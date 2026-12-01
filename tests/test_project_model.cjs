// Run from the repository root: node --test tests/test_project_model.cjs
const {test}=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const context=vm.createContext({URL,URLSearchParams});
for(const file of ["marketing-model.js","project-model.js"]){
  vm.runInContext(fs.readFileSync(path.join(__dirname,"..",file),"utf8"),context);
}
const published={id:"p1",slug:"canopy",status:"published",landingUrl:"./landing-demo.html"};
const draft={id:"p2",slug:"draft",status:"draft"};
const external={id:"p3",slug:"external",status:"published",landingUrl:"https://example.com/"};
const records=[published,draft,external];
test("blank edit slug stays stable while new records generate unique slugs",()=>{
  assert.equal(context.chooseDemoSlug("","Renamed",published,new Set()),"canopy");
  assert.equal(context.chooseDemoSlug("changed","Renamed",published,new Set()),"changed");
  assert.equal(context.chooseDemoSlug("","Đồng Hoa",null,new Set(["dong-hoa"])),"dong-hoa-2");
});
test("unpublished or missing project enquiry requires deliberate reselection",()=>{
  for(const slug of ["missing","draft"])assert.equal(context.resolveEnquiry("#consultation/"+slug,records).unavailable,true);
  assert.equal(context.resolveEnquiry("#consultation",records).unavailable,false);
});
test("campaign context preserves valid project selection",()=>{
  const sample=context.resolveEnquiry("#consultation/canopy?source=sample-campaign",records);
  assert.equal(sample.projectId,"p1");assert.equal(sample.source,"sample-campaign");
  assert.equal(context.resolveEnquiry("#consultation/external?source=sample-campaign",records).source,"project");
});

for(const file of ["site-model.js","lead-model.js"]){
  vm.runInContext(fs.readFileSync(path.join(__dirname,"..",file),"utf8"),context);
}
test("Unicode length follows server code-point limits when loading records",()=>{
  const record={id:"unicode",title:"🏠".repeat(80),location:"Fictional",description:"Demo",status:"published",seoTitle:"🏠".repeat(70)};
  assert.equal(context.normalizeProjects([record])[0].title,record.title);
  assert.throws(()=>context.normalizeProjects([{...record,title:"🏠".repeat(81)}]));
  assert.throws(()=>context.normalizeProjects([{...record,seoTitle:"🏠".repeat(71)}]));
  assert.equal(context.normalizeSiteSettings({brand:"🏠".repeat(60)}).brand,"🏠".repeat(60));
  const lead={id:"l1",createdAt:1,projectId:"unicode",projectTitle:record.title,topic:"Book a viewing",source:"project",status:"new",note:"🏠".repeat(300)};
  assert.equal(context.normalizeLeads([lead])[0].note,lead.note);
  assert.throws(()=>context.normalizeLeads([{...lead,note:"🏠".repeat(301)}]));
});
test("media selection is bounded and legacy records retain auto artwork",()=>{
  const record={id:"p1",title:"Home",location:"Demo",description:"Example",status:"published"};
  assert.equal(context.normalizeProjects([record])[0].coverImage,"auto");
  assert.equal(context.normalizeProjects([{...record,coverImage:"interior",coverAlt:"A room"}])[0].coverAlt,"A room");
  assert.throws(()=>context.normalizeProjects([{...record,coverImage:"https://example.com/image.jpg"}]));
  assert.throws(()=>context.normalizeProjects([{...record,coverAlt:"x".repeat(161)}]));
  assert.equal(context.normalizeSiteSettings({}).heroImage,"hero");
  assert.throws(()=>context.normalizeSiteSettings({heroImage:"auto"}));
});
test("website composition settings default and validate",()=>{
  const original=context.normalizeSiteSettings({});
  assert.equal(original.sectionOrder,"collection-first");
  assert.equal(original.heroPreviews,"show");
  assert.equal(original.collectionArtwork,"show");
  const edited=context.normalizeSiteSettings({sectionOrder:"consultation-first",heroPreviews:"hide",collectionArtwork:"hide",consultationTitle:"Visit us"});
  assert.equal(edited.consultationTitle,"Visit us");
  assert.equal(edited.sectionOrder,"consultation-first");
  assert.throws(()=>context.normalizeSiteSettings({sectionOrder:"unknown"}));
  assert.throws(()=>context.normalizeSiteSettings({heroPreviews:false}));
  assert.throws(()=>context.normalizeSiteSettings({consultationTitle:" "}));
});
test("lead summary and historical title lookup",()=>{
  const counts=context.leadCounts([{status:"new"},{status:"new"},{status:"closed"}]);
  assert.equal(counts.new,2);assert.equal(counts.contacted,0);assert.equal(counts.closed,1);
  const lead={projectId:"p1",projectTitle:"Original"};
  assert.equal(context.leadProjectTitle(lead,new Map([["p1",{title:"Renamed"}]])),"Renamed");
  assert.equal(context.leadProjectTitle(lead,new Map()),"Original (removed project)");
  assert.equal(context.leadProjectTitle({projectTitle:""},new Map()),"General enquiry");
});

test("optional property details preserve old records and validate bounded lists",()=>{
  const result=context.normalizePropertyContent({});
  assert.equal(result.propertyType,"");
  assert.equal(result.gallery.length,0);
  const next=context.normalizePropertyContent({propertyType:"Residential",highlights:[" Garden "],gallery:["hero","interior"]});
  assert.equal(next.highlights[0],"Garden");
  assert.equal(next.gallery.length,2);
  for(const value of [{gallery:["hero","hero"]},{gallery:["auto"]},{propertyType:"Unknown"},{highlights:["x".repeat(101)]}])assert.throws(()=>context.normalizePropertyContent(value));
});

test("tagged enquiry URLs and recorded counts use exact project and campaign labels",()=>{
  const project={id:"p1",slug:"canopy",status:"published",landingUrl:"./landing-demo.html"};
  const labels={utm_source:"demo",utm_medium:"cpc",utm_campaign:"spring"};
  const href=context.campaignEnquiryUrl("https://example.com/CMS-Showcase/?old=1#admin/campaigns",project,labels);
  const url=new URL(href);
  assert.equal(url.pathname,"/CMS-Showcase/");
  assert.equal(url.hash,"#consultation/canopy?source=sample-campaign");
  assert.equal(url.searchParams.get("utm_campaign"),"spring");
  assert.equal(url.searchParams.has("old"),false);
  assert.throws(()=>context.campaignEnquiryUrl(href,{...project,status:"draft"},labels));
  assert.throws(()=>context.campaignEnquiryUrl(href,project,{...labels,utm_source:"bad@example.com"}));
  const records=[{projectId:"p1",status:"new",attribution:labels},{projectId:"p1",status:"closed",attribution:{...labels,utm_medium:"email"}},{projectId:"p2",status:"new",attribution:labels},{projectId:"p1",status:"new",attribution:{}}];
  assert.equal(context.campaignLeadCounts(records,"p1").total,2);
  assert.equal(context.campaignLeadCounts(records,"p1",labels).total,1);
  assert.equal(context.campaignLeadCounts(records,"p1",labels).new,1);
});

test("single-pass campaign counts match per-project counting",()=>{
  const records=[{projectId:"p1",status:"new",attribution:{utm_campaign:"one"}},{projectId:"p1",status:"closed",attribution:{utm_campaign:"two"}},{projectId:"p2",status:"new",attribution:{}},{projectId:"p2",status:"new",attribution:{utm_campaign:"one"}},{projectId:"",status:"new",attribution:{utm_campaign:"one"}}];
  const totals=context.campaignCountsByProject(records);
  for(const id of ["p1","p2"]){assert.equal(totals.get(id).total,context.campaignLeadCounts(records,id).total);assert.equal(totals.get(id).new,context.campaignLeadCounts(records,id).new);}
  assert.equal(totals.has(""),false);assert.equal(totals.has("p3"),false);
});

vm.runInContext(fs.readFileSync(path.join(__dirname,"..","portability-model.js"),"utf8"),context);
test("content export is versioned, includes drafts, and excludes arbitrary fields and credentials",()=>{
  const input=[{id:"p1",title:"Sample",location:"Fictional",description:"Example",status:"draft",secret:"not exported",tracking:"not exported"}];
  const pkg=context.makeContentPackage(input,{brand:"Example",adminToken:"not exported"});
  assert.equal(pkg.format,"form-field.content");assert.equal(pkg.version,1);
  assert.equal(pkg.projects[0].status,"draft");assert.equal(pkg.projects[0].slug,"sample");
  assert.equal(pkg.site.brand,"Example");assert.equal(pkg.requiredMedia.length,0);
  assert.equal(JSON.stringify(pkg).includes("not exported"),false);
  assert.throws(()=>context.makeContentPackage([...input,...input],{}));
});
test("CSV report quotes multiline text and neutralizes formula prefixes",()=>{
  assert.equal(context.csvReportCell('a"b\nc'),'"a""b\nc"');
  for(const value of ["=1+1"," +1","\t@SUM(A1)","\u200b-2","＝1","\rhello"]){
    assert.equal(context.csvReportCell(value)[1],"'");
  }
  const lead={id:"l1",createdAt:0,topic:"Book a viewing",source:"website",status:"new",projectId:"removed",projectTitle:"Old project",note:"=1+1",attribution:{utm_campaign:"demo"}};
  const csv=context.makeEnquiryCsv([lead]);
  assert.equal(csv.charCodeAt(0),0xfeff);
  assert.ok(csv.includes('"1970-01-01T00:00:00.000Z"'));
  assert.ok(csv.includes('"Old project"'));
  assert.ok(csv.includes('"\'=1+1"'));
  assert.ok(context.makeEnquiryCsv([]).includes('"createdAtUtc"'));
});

test("v1 import preview compares IDs, detects changed fields and does not mutate inputs",()=>{
  const old=context.makeContentPackage([
    {id:"p1",title:"First",location:"Fictional",description:"Example",status:"published"},
    {id:"p2",title:"Second",location:"Fictional",description:"Example",status:"draft"}
  ],{});
  const next=JSON.parse(JSON.stringify(old));
  next.projects[0].title="Renamed";
  next.projects[1]={...next.projects[1],id:"p3",slug:"third",title:"Third"};
  next.site.brand="New brand";
  const before=JSON.stringify(old);
  const candidate=context.validateContentPackage(next);
  const result=context.previewContentPackage(candidate,old.projects,old.site);
  assert.deepEqual(JSON.parse(JSON.stringify(result.counts)),{added:1,changed:1,removed:1,unchanged:0});
  assert.equal(result.changes[0].fields[0],"title");assert.equal(result.siteFields[0],"brand");
  assert.equal(result.orderChanged,true);assert.equal(JSON.stringify(old),before);
  assert.equal(context.previewContentPackage(context.validateContentPackage(old),old.projects,old.site).counts.unchanged,2);
});
test("v1 validation rejects wrong versions, unknown or missing fields, invalid identities and duplicate slugs",()=>{
  const source=context.makeContentPackage([{id:"p1",title:"Sample",location:"Fictional",description:"Example",status:"draft"}],{});
  const make=()=>JSON.parse(JSON.stringify(source));
  for(const mutate of [
    x=>x.version=2,x=>x.extra=true,x=>delete x.site.brand,x=>delete x.projects[0].gallery,
    x=>x.projects[0].id="../p1",x=>x.projects[0].slug="",x=>x.projects.push({...x.projects[0],id:"p2"}),
    x=>x.projects.push({...x.projects[0],slug:"different"}),x=>x.projects[0].title="\ud800",
    x=>x.projects[0].landingUrl="javascript:alert(1)",x=>x.requiredMedia=["upload-"+"a".repeat(32)],
    x=>x.projects=Array.from({length:251},()=>x.projects[0])
  ]){const x=make();mutate(x);assert.throws(()=>context.validateContentPackage(x));}
});
test("uploaded media manifest and availability are explicit",()=>{
  const source=context.makeContentPackage([{id:"p1",title:"Sample",location:"Fictional",description:"Example",status:"draft"}],{});
  const raw=JSON.parse(JSON.stringify(source)),key="upload-"+"a".repeat(32);
  raw.projects[0].coverImage=key;raw.requiredMedia=[key];
  assert.throws(()=>context.validateContentPackage(raw),/local edition/);
  context.LOCAL_MODE=true;
  try{
    const candidate=context.validateContentPackage(raw);
    assert.equal(context.previewContentPackage(candidate,source.projects,source.site,[]).missingMedia[0],key);
    assert.equal(context.previewContentPackage(candidate,source.projects,source.site,[key]).missingMedia.length,0);
    raw.requiredMedia=[];assert.throws(()=>context.validateContentPackage(raw),/manifest/);
  }finally{delete context.LOCAL_MODE;}
});

vm.runInContext(fs.readFileSync(path.join(__dirname,"..","browser-content-store.js"),"utf8"),context);
test("combined browser content migrates legacy on write, rejects stale writers and retains state on quota failure",async()=>{
  const map=new Map(),project={id:"p1",title:"Legacy",location:"Fictional",description:"Example",status:"draft"};
  map.set("form-field.cms.v1",JSON.stringify([project]));map.set("form-field.cms.site.v1",JSON.stringify({brand:"Legacy brand"}));
  let fail=false;
  const storage={getItem:key=>map.get(key)??null,setItem:(key,value)=>{if(fail)throw Error("quota");map.set(key,value);}};
  const locks={request:async(key,options,fn)=>fn()};
  const make=()=>context.createBrowserContentStore({storage,locks,fresh:()=>[]});
  const a=make(),b=make(),initial=a.load();b.load();
  assert.equal(initial.projects[0].title,"Legacy");assert.equal(initial.site.brand,"Legacy brand");
  assert.equal(map.has("form-field.cms.content.v2"),false);
  fail=true;await assert.rejects(a.commit(initial.projects,{...initial.site,brand:"Failed"}),/quota/);
  assert.equal(map.has("form-field.cms.content.v2"),false);
  fail=false;await a.commit(initial.projects,{...initial.site,brand:"Saved"});
  assert.equal(make().load().site.brand,"Saved");
  assert.equal(JSON.parse(map.get("form-field.cms.site.v1")).brand,"Legacy brand");
  await assert.rejects(b.commit([],{brand:"Stale"}),/another tab/);
  assert.equal(make().load().projects.length,1);
  const before=map.get("form-field.cms.content.v2");
  fail=true;await assert.rejects(a.commit([],{brand:"Failed replacement"}),/quota/);
  assert.equal(map.get("form-field.cms.content.v2"),before);
  const noLock=context.createBrowserContentStore({storage,locks:null,fresh:()=>[]});noLock.load();
  await assert.rejects(noLock.commit([],{}),/Web Locks/);
});
