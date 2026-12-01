"use strict";
// Read-only derived views. The application owns records, access and editor navigation.
function createBusinessView({byId,node,localMode,canAccess,getRecords,publicPath,editFromBusiness}){
  const campaignForm=byId("campaign-builder");
  let generatedCampaign=null;
  function clearCampaignLink(){
    generatedCampaign=null;byId("campaign-result").hidden=true;byId("campaign-url").value="";
    byId("campaign-test").removeAttribute("href");byId("campaign-matches").textContent="";
  }
  function businessStat(label,value,href){
    const el=node(href?"a":"div",undefined,"stat business-stat");
    if(href)el.href=href;
    el.append(node("strong",String(value)),node("span",label,"muted"));
    return el;
  }
  byId("overview-new").addEventListener("click",()=>editFromBusiness(null));
  function renderBusinessWorkspace(){
    const {items,leads}=getRecords();
    const allowed=canAccess();
    const overview=byId("overview-stats"),recent=byId("overview-recent"),rows=byId("campaign-rows"),stats=byId("campaign-stats");
    for(const el of [overview,recent,rows,stats])el.replaceChildren();
    const select=campaignForm.elements.namedItem("projectId");
    const previous=select.value;
    select.replaceChildren(new Option("Choose a property",""));
    if(!allowed){clearCampaignLink();campaignForm.reset();byId("campaign-feedback").textContent="";return;}
    const published=items.filter(p=>p.status==="published"),linked=items.filter(p=>p.landingUrl),active=linked.filter(p=>p.status==="published");
    const counts=leadCounts(leads),campaignCounts=campaignCountsByProject(leads);
    overview.append(businessStat("Published properties",published.length,"#admin"),businessStat("Draft properties",items.length-published.length,"#admin"),businessStat("Published linked campaigns",active.length,"#admin/campaigns"),businessStat("New enquiries",counts.new,"#admin/leads"));
    const projectsById=new Map(items.map(item=>[item.id,item]));
    for(const lead of [...leads].sort((a,b)=>b.createdAt-a.createdAt).slice(0,5)){
      const entry=node("div",undefined,"overview-recent-entry");
      entry.append(node("strong",lead.topic),node("small",leadProjectTitle(lead,projectsById)+" · "+new Date(lead.createdAt).toLocaleDateString(),"muted"),node("span",lead.status,"muted"));recent.append(entry);
    }
    if(!leads.length)recent.append(node("p","No enquiries yet.","empty-state"));
    stats.append(businessStat("Published links",active.length),businessStat("Draft links",linked.length-active.length),businessStat("Unlinked properties",items.length-linked.length));
    for(const item of items){
      const row=node("article",undefined,"campaign-entry");row.dataset.projectId=item.id;
      const title=node("div",undefined,"campaign-title");
      title.append(node("h3",item.title),node("span",item.status==="draft"?"Draft":item.landingUrl?"Published link":"Not linked","publication "+(item.status==="published"&&item.landingUrl?"published":"draft")));
      const actions=node("div",undefined,"actions");
      const edit=node("button","Edit property","secondary");edit.type="button";edit.setAttribute("aria-label","Edit campaign for "+item.title);edit.addEventListener("click",()=>editFromBusiness(item.id));actions.append(edit);
      if(item.status==="published"&&item.landingUrl){
        const link=node("a","Open campaign","button secondary");link.setAttribute("aria-label","Open campaign: "+item.title);link.href=localMode?publicPath("campaigns",item.slug):item.landingUrl;
        if(!localMode&&item.landingUrl.startsWith("https://")){link.target="_blank";link.rel="noopener noreferrer";}
        actions.append(link);
      }
      const metrics=campaignCounts.get(item.id)||{total:0,new:0};
      row.append(title,node("p",item.landingUrl?(item.landingUrl==="./landing-demo.html"?"Bundled sample landing page":item.landingUrl):"No landing page assigned","muted campaign-destination"),node("p",metrics.total+" tagged enquiries · "+metrics.new+" new","muted"),actions);rows.append(row);
    }
    if(!items.length)rows.append(node("p","Create a property to link its campaign.","empty-state"));
    for(const item of active)select.add(new Option(item.title,item.id));
    if(active.some(item=>item.id===previous))select.value=previous;
    campaignForm.querySelector('button[type="submit"]').disabled=active.length===0;
    if(generatedCampaign){
      const item=active.find(item=>item.id===generatedCampaign.projectId);
      if(!item||item.slug!==generatedCampaign.slug||item.landingUrl!==generatedCampaign.landingUrl||select.value!==item.id)clearCampaignLink();
      else updateCampaignMatches();
    }
  }
  function updateCampaignMatches(){
    if(!generatedCampaign)return;
    const {leads}=getRecords();
    const counts=campaignLeadCounts(leads,generatedCampaign.projectId,generatedCampaign.labels);
    byId("campaign-matches").textContent=counts.total+" saved enquiries with this project and all three matching labels · "+counts.new+" new";
  }
  campaignForm.addEventListener("input",()=>{clearCampaignLink();byId("campaign-feedback").textContent="";});
  campaignForm.addEventListener("change",()=>{clearCampaignLink();byId("campaign-feedback").textContent="";});
  campaignForm.addEventListener("submit",event=>{
    event.preventDefault();if(!canAccess())return;
    const data=Object.fromEntries(new FormData(campaignForm));
    const item=getRecords().items.find(p=>p.id===data.projectId);
    const labels=Object.fromEntries(UTM_FIELDS.map(key=>[key,data[key].trim()]));
    try{
      const url=campaignEnquiryUrl(location.href,item,labels);
      generatedCampaign={projectId:item.id,slug:item.slug,landingUrl:item.landingUrl,labels};
      byId("campaign-url").value=url;byId("campaign-test").href=url;byId("campaign-result").hidden=false;updateCampaignMatches();
      byId("campaign-feedback").textContent="Link generated. No advertising service contacted.";
    }catch(error){clearCampaignLink();byId("campaign-feedback").textContent=error.message;}
  });
  byId("campaign-copy").addEventListener("click",async()=>{
    const input=byId("campaign-url");if(!generatedCampaign)return;
    try{await navigator.clipboard.writeText(input.value);byId("campaign-feedback").textContent="Link copied.";}
    catch{input.focus();input.select();byId("campaign-feedback").textContent="Select and copy the URL manually.";}
  });
  return Object.freeze({render:renderBusinessWorkspace});
}
