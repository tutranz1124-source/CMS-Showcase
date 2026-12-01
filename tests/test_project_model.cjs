// Run from the repository root: node --test tests/test_project_model.cjs
const {test}=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const context=vm.createContext({URL});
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
