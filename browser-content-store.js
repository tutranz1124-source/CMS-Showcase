"use strict";
// One atomic localStorage item for properties and site settings. Legacy keys
// remain untouched and are consulted only until the first successful write.
const BROWSER_CONTENT_KEY="form-field.cms.content.v2";
const LEGACY_PROJECT_KEY="form-field.cms.v1";
const LEGACY_SITE_KEY="form-field.cms.site.v1";
function createBrowserContentStore({storage,locks,fresh}){
  let baseline=null;
  function rawState(){
    const combined=storage.getItem(BROWSER_CONTENT_KEY);
    return combined!==null?[combined]:[null,storage.getItem(LEGACY_PROJECT_KEY),storage.getItem(LEGACY_SITE_KEY)];
  }
  function load(){
    const raw=rawState();
    let projects,site;
    if(raw[0]!==null){
      const document=JSON.parse(raw[0]);
      if(!document||document.version!==2||!Array.isArray(document.projects)||!document.site)throw new Error("Invalid combined content document.");
      projects=normalizeProjects(document.projects);site=normalizeSiteSettings(document.site);
    }else{
      projects=raw[1]===null?fresh():normalizeProjects(JSON.parse(raw[1]));
      site=normalizeSiteSettings(raw[2]===null?{}:JSON.parse(raw[2]));
    }
    baseline=JSON.stringify(raw);
    return {projects,site};
  }
  function assertCurrent(){
    if(baseline===null)throw new Error("Browser content could not be loaded. Export or recover the stored data before editing.");
    if(JSON.stringify(rawState())!==baseline)throw new Error("Browser content changed in another tab. Reload before editing.");
  }
  async function commit(projects,site){
    if(!locks?.request)throw new Error("Safe browser writes require Web Locks. Use HTTPS or localhost in a supported browser.");
    const value=JSON.stringify({version:2,projects:normalizeProjects(projects),site:normalizeSiteSettings(site)});
    await locks.request(BROWSER_CONTENT_KEY,{mode:"exclusive"},()=>{
      assertCurrent();
      // A quota or security error leaves the previous single key intact.
      storage.setItem(BROWSER_CONTENT_KEY,value);
      baseline=JSON.stringify([value]);
    });
  }
  return Object.freeze({load,assertCurrent,commit});
}
