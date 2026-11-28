let forecastChart, mainMap, hotspotMap, zoneCache=[];
const $=id=>document.getElementById(id);
const fmt=n=>Number(n).toFixed(1);
const api=async(path,options={})=>{const r=await fetch(path,{headers:{"Content-Type":"application/json"},...options});const d=await r.json();if(!r.ok)throw new Error(d.error||"Request failed");return d};
function toast(msg){const el=$("toast");el.textContent=msg;el.classList.add("show");setTimeout(()=>el.classList.remove("show"),2800)}
function riskClass(r){return "risk-"+r.toLowerCase()}
function setClock(){$("clock").textContent=new Date().toLocaleTimeString("en-IN",{hour12:false})}
function initChart(){const ctx=$("forecastChart");forecastChart=new Chart(ctx,{type:"line",data:{labels:["Now","+1h","+2h","+3h","+4h","+5h","+6h"],datasets:[{label:"PM2.5",data:[null,0,0,0,0,0,0],borderColor:"#52e0d0",backgroundColor:"rgba(82,224,208,.12)",fill:true,tension:.38,pointRadius:3,pointBackgroundColor:"#52e0d0",borderWidth:2}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{grid:{color:"rgba(100,130,150,.09)"},ticks:{color:"#71879b",font:{size:9}}},y:{grid:{color:"rgba(100,130,150,.09)"},ticks:{color:"#71879b",font:{size:9}},beginAtZero:true}}}})}
function initMap(id) {
    if (!window.L) return null;

    const map = L.map(id, {
        zoomControl: false,
        scrollWheelZoom: false
    }).setView([19.145, 72.99], 12);

    // OpenStreetMap tiles - no CARTO API key required
    L.tileLayer(
        "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
            attribution:
                '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a> contributors',
            maxZoom: 19,
            minZoom: 5
        }
    ).addTo(map);

    L.control.zoom({
        position: "bottomright"
    }).addTo(map);

    return map;
}
function paintMarkers(map,zones){if(!map)return;map.eachLayer(l=>{if(l instanceof L.CircleMarker)map.removeLayer(l)});zones.forEach(z=>{const color=z.risk==="Critical"||z.risk==="High"?"#ff6d79":z.risk==="Moderate"?"#f2b75d":"#59d6a1";L.circleMarker([z.lat,z.lon],{radius:9,color,fillColor:color,fillOpacity:.7,weight:2}).addTo(map).bindPopup(`<b>${z.zone}</b><br>PM2.5: ${z.pm25} µg/m³<br>Risk: ${z.risk}`)})}
function renderSources(items){$("sourceBars").innerHTML=items.map(x=>`<div><div class="source-row-head"><span>${x.source}</span><b>${x.share}%</b></div><div class="bar-track"><div class="bar-fill" style="width:${x.share}%"></div></div></div>`).join("")}
function renderIncidents(items,target){$(target).innerHTML=items.length?items.slice(0,target==="incidentPreview"?4:40).map(i=>`<div class="incident-item"><div class="incident-symbol">!</div><div><b>${i.title}</b><small>${i.zone} · ${i.severity} · ${new Date(i.created_at).toLocaleString()}</small><small>${i.detail}</small></div></div>`).join(""):'<div class="empty-state">No incidents in the queue.</div>'}
async function loadOverview(){const d=await api("/api/overview");$("kpiPm25").innerHTML=`${fmt(d.avg_pm25)}<small>µg/m³</small>`;$("kpiPm10").innerHTML=`${fmt(d.avg_pm10)}<small>µg/m³</small>`;$("kpiRisk").innerHTML=`${d.high_risk_zones}<small>zones</small>`;$("kpiIncidents").innerHTML=`${d.open_incidents}<small>events</small>`;zoneCache=d.zones;paintMarkers(mainMap,d.zones);if(d.zones.length){const s=await api("/api/source-analysis?zone="+encodeURIComponent(d.zones[0].zone));renderSources(s.indicators)}const inc=await api("/api/incidents");renderIncidents(inc,"incidentPreview");$("actionZone").innerHTML=d.zones.map(z=>`<option>${z.zone}</option>`).join("");}
async function loadForecast(){const zone=$("actionZone").value||"Airoli Industrial Belt";const d=await api("/api/forecast?zone="+encodeURIComponent(zone));forecastChart.data.datasets[0].data=[null,...d.pm25];forecastChart.update();$("modelMeta").textContent=`${d.model_label} · Holdout MAE ${d.model_mae} · ${d.risk.toUpperCase()} RISK`;toast("Six-hour forecast refreshed")}
async function loadHotspots(){const d=await api("/api/hotspots");zoneCache=d;paintMarkers(hotspotMap,d);$("hotspotRows").innerHTML=d.map(z=>`<tr><td>${z.zone}</td><td>${fmt(z.pm25)} µg/m³</td><td>${fmt(z.pm10)} µg/m³</td><td><span class="risk-pill ${riskClass(z.risk)}">${z.risk}</span></td><td>${z.source_indicators[0]?.source||"—"}</td><td><button class="small-action" onclick="selectZone('${z.zone.replace(/'/g,"\\'")}')">Analyze</button></td></tr>`).join("");}
async function loadActions(){const a=await api("/api/interventions");$("interventionList").innerHTML=a.length?a.map(x=>`<div class="action-card"><div class="action-card-top"><b>${x.action}</b><span class="risk-pill ${riskClass(x.priority)}">${x.status}</span></div><p>${x.zone} · ${x.reason}</p><small>CREATED ${new Date(x.created_at).toLocaleString()}</small>${x.status==="Planned"?`<div style="margin-top:10px"><button class="small-action" onclick="completeAction(${x.id})">Mark completed & verify</button></div>`:`<p>Demo before: ${x.before_pm25} → after: ${x.after_pm25} µg/m³</p>`}</div>`).join(""):'<div class="empty-state">No interventions created yet. Add an action to begin the workflow.</div>';const done=a.filter(x=>x.status==="Completed");$("completedCount").textContent=done.length;$("avgImpact").textContent=done.length?fmt(done.reduce((s,x)=>s+(x.before_pm25-x.after_pm25)/Math.max(x.before_pm25,1)*100,0)/done.length)+"%":"—";}
async function loadIncidents(){const d=await api("/api/incidents");renderIncidents(d,"incidentFull")}
window.selectZone=async z=>{ $("actionZone").value=z;const s=await api("/api/source-analysis?zone="+encodeURIComponent(z));renderSources(s.indicators);toast("Source indicators loaded for "+z);document.querySelector('[data-target="overview"]').click()};
window.completeAction=async id=>{try{const d=await api(`/api/interventions/${id}/complete`,{method:"PATCH"});toast(`Demo follow-up recorded: ${d.change_percent}% change (simulated)`);await loadActions()}catch(e){toast(e.message)}};
document.querySelectorAll(".nav-item").forEach(b=>b.addEventListener("click",()=>{document.querySelectorAll(".nav-item").forEach(x=>x.classList.remove("active"));b.classList.add("active");document.querySelectorAll(".content-section").forEach(x=>x.classList.remove("active"));$(b.dataset.target).classList.add("active");$("pageHeading").innerHTML=b.textContent.trim()+` <span class="live-dot"></span>`;setTimeout(()=>{if(b.dataset.target==="hotspots"&&hotspotMap)hotspotMap.invalidateSize()},100)}));
document.querySelectorAll("[data-go]").forEach(b=>b.addEventListener("click",()=>document.querySelector(`[data-target="${b.dataset.go}"]`).click()));
$("refreshBtn").onclick=async()=>{try{await loadOverview();await loadHotspots();await loadActions();toast("Intelligence workspace refreshed")}catch(e){toast(e.message)}};
$("forecastBtn").onclick=()=>loadForecast().catch(e=>toast(e.message));
$("hotspotRefresh").onclick=()=>loadHotspots().then(()=>toast("Hotspot register refreshed")).catch(e=>toast(e.message));
$("scanBtn").onclick=async()=>{try{const z=$("actionZone").value||"Airoli Industrial Belt";const d=await api("/api/scan",{method:"POST",body:JSON.stringify({zone:z})});toast(d.message);await loadOverview();await loadHotspots();await loadIncidents();await loadForecast()}catch(e){toast(e.message)}};
$("createAction").onclick=async()=>{try{const d=await api("/api/interventions",{method:"POST",body:JSON.stringify({zone:$("actionZone").value,action:$("actionType").value})});toast(d.message);await loadActions()}catch(e){toast(e.message)}};
async function boot(){setClock();setInterval(setClock,1000);initChart();mainMap=initMap("map");hotspotMap=initMap("hotspotMap");try{await loadOverview();await loadHotspots();await loadActions();await loadIncidents();await loadForecast()}catch(e){toast("Could not load app data: "+e.message)}}
boot();
