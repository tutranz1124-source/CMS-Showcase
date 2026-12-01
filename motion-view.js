"use strict";
// Shared public presentation only; no data or API dependencies.
function createMotionView(){
  // Progressive enhancement: content is never hidden while waiting for an observer.
  const motionPreference=window.matchMedia("(prefers-reduced-motion: reduce)");
  const revealedSections=new WeakSet();
  let revealObserver=null;
  function refreshMotion(){
    if(revealObserver)revealObserver.disconnect();
    if(motionPreference.matches||!("IntersectionObserver" in window))return;
    if(!revealObserver)revealObserver=new IntersectionObserver(entries=>{
      for(const entry of entries){
        if(!entry.isIntersecting)continue;
        const target=entry.target;
        revealObserver.unobserve(target);
        if(!target.isConnected||revealedSections.has(target))continue;
        revealedSections.add(target);
        // Do not animate content when the visitor already focused a control inside it.
        if(!motionPreference.matches&&!target.contains(document.activeElement))target.classList.add("motion-revealed");
      }
    },{threshold:0.12});
    document.querySelectorAll("#public .habitat-intro, #cards > .property, #public .consultation-layout").forEach(target=>{
      if(!revealedSections.has(target))revealObserver.observe(target);
    });
  }
  motionPreference.addEventListener?.("change",()=>{
    document.querySelectorAll(".motion-revealed").forEach(el=>el.classList.remove("motion-revealed"));
    refreshMotion();
  });
  function scrollPublicAnchor(hash,smooth){
    const target=hash==="#projects"?document.getElementById("projects"):hash.startsWith("#consultation")?document.getElementById("consultation"):null;
    const behavior=smooth&&!motionPreference.matches?"smooth":"instant";
    requestAnimationFrame(()=>{
      if(location.hash!==hash||document.getElementById("public").hidden)return;
      if(target)target.scrollIntoView({behavior,block:"start"});
      else window.scrollTo({top:0,behavior});
    });
  }
  return Object.freeze({refreshMotion,scrollPublicAnchor,motionPreference});
}
