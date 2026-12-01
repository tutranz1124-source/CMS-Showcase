"use strict";
// Mode is set only by the server-rendered HTML, not by hostname or a failed request.
const LOCAL_MODE=document.querySelector('meta[name="cms-mode"]')?.content==="local";
let csrfToken="";
class ApiError extends Error {
  constructor(status,message){super(message);this.status=status;}
}
async function api(path,method="GET",body,ifMatch){
  if(!LOCAL_MODE||!path.startsWith("/api/"))throw new Error("API unavailable in static mode");
  const headers={Accept:"application/json"};
  if(ifMatch!==undefined)headers["If-Match"]=ifMatch;
  const binary=body instanceof Blob;
  if(body!==undefined)headers["Content-Type"]=binary?"application/octet-stream":"application/json";
  if(csrfToken&&method!=="GET")headers["X-CSRF-Token"]=csrfToken;
  const response=await fetch(path,{method,headers,credentials:"same-origin",cache:"no-store",redirect:"error",...(body===undefined?{}:{body:binary?body:JSON.stringify(body)})});
  if(!response.ok){
    const payload=await response.json().catch(()=>({}));
    throw new ApiError(response.status,typeof payload.detail==="string"?payload.detail:"Request rejected ("+response.status+").");
  }
  return response.status===204?null:response.json();
}
