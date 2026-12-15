const form = document.querySelector("#farm");
const output = document.querySelector("#results");
const status = document.querySelector("#request-status");
const pinStatus = document.querySelector("#pin-status");
const locationPanel = document.querySelector("#location-panel");
const districtChoice = document.querySelector("#place-choice");
const districtSelect = form.elements.location_index;
const steps = [...form.querySelectorAll("fieldset")];
const stepper = form.querySelector(".stepper");
const stepButtons = [...stepper.querySelectorAll("button")];
const backButton = form.querySelector("#step-back");
const nextButton = form.querySelector("#step-next");
const submitButton = form.querySelector("#compare-crops") || form.querySelector('button[type="submit"]');
let currentStep = 0;
let soilFormReady = false;

function revealInvalidControl(control) {
  const details = control?.closest("details");
  if (details) details.open = true;
}

function showStep(index, focus=false) {
  currentStep=index;
  steps.forEach((section,i)=>section.hidden=i!==index);
  stepButtons.forEach((button,i)=>{
    const state = i < index ? "completed" : i === index ? "active" : "upcoming";
    button.dataset.state = state;
    const stateLabel = button.querySelector(".step-state");
    if (stateLabel) stateLabel.textContent = state[0].toUpperCase() + state.slice(1);
    if(i===index)button.setAttribute("aria-current","step");
    else button.removeAttribute("aria-current");
  });
  backButton.hidden=index===0;
  nextButton.hidden=index===steps.length-1;
  submitButton.hidden=index!==steps.length-1;
  if (soilFormReady) syncSoilForm();
  if(focus)steps[index].querySelector('button,input:not([type="file"]),select')?.focus({preventScroll:true});
}
function validateStep(index) {
  const invalid=[...steps[index].querySelectorAll("input,select")].find(input=>!input.validity.valid);
  if(invalid){showStep(index);revealInvalidControl(invalid);invalid.reportValidity();return false}
  return true;
}
function moveStep(index) {
  if(index>currentStep)for(let i=0;i<index;i++)if(!validateStep(i))return;
  showStep(index,true);
}
stepButtons.forEach((button,i)=>button.addEventListener("click",()=>moveStep(i)));
backButton.addEventListener("click",()=>moveStep(currentStep-1));
nextButton.addEventListener("click",()=>moveStep(currentStep+1));
form.addEventListener("invalid",event=>{
  const first=[...form.querySelectorAll("input,select")].find(input=>!input.validity.valid);
  if(event.target===first){
    const i=steps.findIndex(section=>section.contains(first));
    if(i>=0)showStep(i);
    revealInvalidControl(first);
  }
},true);
form.addEventListener("keydown",event=>{
  if(event.key==="Enter" && currentStep<steps.length-1 && event.target.matches('input:not([type="file"])')){
    event.preventDefault();moveStep(currentStep+1);
  }
});
stepper.hidden=false;
showStep(0);
document.querySelector(".skip-link").addEventListener("click",event=>{
  event.preventDefault();document.querySelector("#content").focus();
});

const fmt = new Intl.NumberFormat("en-IN",{maximumFractionDigits:2});
const money = new Intl.NumberFormat("en-IN",{style:"currency",currency:"INR",maximumFractionDigits:0});
const shortDate = new Intl.DateTimeFormat("en-IN",{dateStyle:"medium",timeZone:"Asia/Kolkata"});
const value = entry => entry == null ? "Insufficient data" : fmt.format(entry);
const date = entry => shortDate.format(new Date(entry + "T00:00:00+05:30"));

function el(tag, content, css) {
  const element = document.createElement(tag);
  if (typeof content === "string") element.textContent = content;
  else if (content) element.append(...content);
  if (css) element.className = css;
  return element;
}
const note = words => el("p",words,"small");
function source(words, url) {
  const anchor = el("a",words);
  anchor.href = url;
  anchor.target = "_blank";
  anchor.rel = "noopener";
  return anchor;
}
function svgIcon(paths, css="") {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  if (css) svg.setAttribute("class", css);
  for (const d of paths) {
    const path = document.createElementNS(ns, "path");
    path.setAttribute("d", d);
    svg.append(path);
  }
  return svg;
}
const ICONS = {
  pin: ["M12 21s-6-5.3-6-10a6 6 0 1 1 12 0c0 4.7-6 10-6 10Zm0-7.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z"],
  area: ["M4 5a1 1 0 0 1 1-1h14a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5Zm0 6h16M11 4v16"],
  season: ["M12 3v2.5M12 18.5V21M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M3 12h2.5M18.5 12H21M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z"],
  water: ["M12 3.5s5.5 6.3 5.5 10.5a5.5 5.5 0 1 1-11 0C6.5 9.8 12 3.5 12 3.5Z"],
  soil: ["M12 3 3 7.5 12 12l9-4.5L12 3ZM3 12l9 4.5 9-4.5M3 16.5 12 21l9-4.5"],
  sprout: ["M12 21V11m0 5C5 16 3 11 3 5c6 0 9 4 9 11Zm0-5C12 5 15 2 21 2c0 6-3 9-9 9Z"],
  shield: ["M12 3 4.5 6v5.5c0 4.9 3.2 8.9 7.5 10 4.3-1.1 7.5-5.1 7.5-10V6L12 3Z", "M9.5 12l1.8 1.8 3.5-3.8"],
  check: ["M5 12.5 9.5 17 19 7.5"],
  info: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm0-10v5m0-8h.01"],
  warning: ["M10.3 4.3 2.8 17.3A2 2 0 0 0 4.5 20h15a2 2 0 0 0 1.7-2.7L13.7 4.3a2 2 0 0 0-3.4 0ZM12 9.5v4.5m0 3h.01"],
  chart: ["M4 19V5m0 14h16M8 15v-4m4 4V8m4 7v-2"],
  bookmark: ["M6 3h12v18l-6-4-6 4V3Z"],
  receipt: ["M6 3h12v18l-3-2-3 2-3-2-3 2V3Z", "M9 8h6M9 12h6M9 16h4"],
  trend: ["M3 17l6-6 4 4 8-8", "M16 7h5v5"],
  rupee: ["M7 5h10M7 9h10M7 13l7 7M7 13h4a4 4 0 0 0 0-8"],
};
function disclosure(title, content, iconName=null) {
  const label = iconName
    ? [el("span", [svgIcon(ICONS[iconName])], "summary-icon"), el("span", title)]
    : title;
  return el("details",[el("summary", label),...content],"details");
}
async function api(path, body) {
  const response = await fetch(path,body instanceof File ? {method:"POST",body} : body ? {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)} : undefined);
  const data = await response.json().catch(()=>({detail:"The request could not be completed. Try again."}));
  if (!response.ok) {
    throw Error(Array.isArray(data.detail) ? data.detail.map(item=>item.loc.at(-1)+" "+item.msg).join(". ") : data.detail);
  }
  return data;
}

let resolvedPin = "";
function setPinStatus(state, message) {
  if (locationPanel) locationPanel.dataset.state = state;
  pinStatus.classList.toggle("error", state === "error");
  pinStatus.textContent = message;
}
form.elements.pin.addEventListener("input",()=>{
  districtChoice.hidden = true;
  resolvedPin = "";
  setPinStatus("idle", "Enter your 6-digit Indian PIN code to detect your district.");
});
form.elements.pin.addEventListener("change",()=>{
  if (form.elements.pin.validity.valid) lookup(form.elements.pin.value).catch(()=>{});
});
async function lookup(pin) {
  if (resolvedPin === pin) return;
  setPinStatus("loading", "Finding your district…");
  try {
    const result = await api("/api/pins/"+pin);
    if (form.elements.pin.value !== pin) return;
    districtSelect.replaceChildren(...result.locations.map((place,index)=>new Option(place.district+", "+place.state,index)));
    districtChoice.hidden = result.locations.length < 2;
    if (result.locations.length > 1) setPinStatus("multi", "This PIN serves more than one district. Choose yours below.");
    else setPinStatus("resolved", districtSelect.options[0].text);
    resolvedPin = pin;
  } catch (error) {
    if (form.elements.pin.value === pin) setPinStatus("error", error.message);
    throw error;
  }
}

const costNames = {land:"Land preparation",seed:"Seed",fertilizer:"Fertilizer",protection:"Crop protection",irrigation:"Irrigation",
  labour:"Labour",machinery:"Machinery",harvest:"Harvesting",transport:"Transport",other:"Other expenses"};
const scenarioNames = {conservative:"Conservative",average:"Average",optimistic:"Optimistic"};
const MEDIA_VERSION = "20261214a";
const credits = fetch("/assets/photos/credits.json?v=" + MEDIA_VERSION, {cache: "no-cache"}).then(r=>r.ok?r.json():{}).catch(()=>({}));
const currency = amount => amount == null ? "Insufficient data" : money.format(amount);
let plan;
let budgets = {};

function table(headers, rows, selectedCol = -1) {
  return el("div",[el("table",[
    el("thead",[el("tr",headers.map((name,index)=>el("th",name,index===selectedCol?"is-selected-col":"")))]),
    el("tbody",rows.map(row=>el("tr",row.map((v,index)=>el(index===0?"th":"td",v,index===selectedCol?"is-selected-col":"")))))
  ])],"table-wrap");
}
function photo(key, alt, media, crop=false, threatPlaceholder=false) {
  const mediaKey = crop && media[key + "-field"] ? key + "-field" : key;
  if (!media[mediaKey]) {
    if (!crop && !threatPlaceholder) return [];
    if (!crop) {
      return [el("figure", [
        el("div", [svgIcon(ICONS.shield), el("span", "Field photograph unavailable")], "threat-photo-empty"),
      ], "threat-photo threat-photo-placeholder")];
    }
    return [el("figure", [
      el("div", [svgIcon(ICONS.sprout), el("span", "Photo unavailable")], "crop-photo-empty"),
    ], "crop-photo crop-photo-placeholder")];
  }
  const version = media[mediaKey].v || MEDIA_VERSION;
  const image = el("img");
  Object.assign(image,{src:"/assets/photos/"+mediaKey+".webp?v="+encodeURIComponent(version),alt,loading:"lazy",width:crop?360:160,height:crop?240:116});
  return [el("figure",[image,el("figcaption",[source(media[mediaKey].author,media[mediaKey].source)," · ",
    ...(media[mediaKey].license_url ? [source(media[mediaKey].license,media[mediaKey].license_url)] : [media[mediaKey].license])," · resized"])],crop?"crop-photo":"threat-photo")];
}
function description(name, words) {
  return el("p",[el("strong",name+" "),words],"small");
}
function guideItem(name, words) {
  return el("div", [el("span", name, "guide-label"), el("p", words, "guide-value")], "guide-item");
}

function soilAnalysis(plan) {
  const organicCarbon = plan.crops.map(crop=>crop.suitability.checks?.oc)
    .find(check=>check?.status === "Review" || check?.status === "Supported");
  return [description("Soil test",plan.soil_note),
    ...(organicCarbon ? [note(organicCarbon.explanation)] : [])];
}

function cropAlerts(crop) {
  const {checks, cautions} = crop.suitability;
  if (!checks) {
    // Older saved plans store field warnings as text instead of check results.
    return (cautions || []).filter(words=>/^(The soil pH|Sandy soil|Check field drainage|The stated water supply|Check that water|The same crop)/.test(words));
  }
  const shownInSummary = ["n","p","k","oc","ph","soil_type","season","water"];
  return Object.entries(checks)
    .filter(([key, check])=>!shownInSummary.includes(key) &&
      (check.status === "Conflict" || (check.status === "Review" && ["rotation","horizon"].includes(key))))
    .map(([, check])=>check.explanation);
}

function cropReasons(crop) {
  const {checks, reasons, soil, season} = crop.suitability;
  const explained = [soil,season,crop.guide.water];
  return (reasons || []).filter(reason=>{
    if (explained.some(summary=>summary?.includes(reason))) return false;
    if (reason.startsWith("Low available nitrogen")) return true;
    return !["n","p","k","oc"].some(key=>checks?.[key]?.explanation === reason);
  });
}

function cropGuide(crop) {
  const g = crop.guide;
  const calendar = crop.suitability?.calendar;
  const waterPrefix = g.water + " ";
  const irrigation = crop.suitability && g.irrigation.startsWith(waterPrefix)
    ? g.irrigation.slice(waterPrefix.length) : g.irrigation;
  const cards = [
    ...(calendar ? [
      guideItem("State reference sowing window", calendar.sowing),
      guideItem("State reference harvesting window", calendar.harvest),
    ] : []),
    guideItem("Land preparation", g.land),
    guideItem("Seed per acre", g.seed),
    guideItem("Sowing and spacing", g.sow),
    guideItem("Fertilizer", "Use your Soil Health Card and the local variety package to set fertilizer quantities. The screening result does not prescribe rates."),
    guideItem("Irrigation", irrigation),
    guideItem("Duration", g.duration),
    guideItem("Harvest", g.harvest),
  ];
  const refs = el("p", [
    source("Cultivation reference", g.source),
    ...(calendar ? [" · ", source("ICAR crop calendar", calendar.source)] : []),
    ...(g.soil_source ? [" · ", source("Soil reference", g.soil_source)] : []),
  ], "small guide-sources");
  return disclosure("Cultivation guide", [
    note(g.scope || "Reference methods and varieties. Confirm the package for your district and planting system before buying inputs."),
    el("div", cards, "guide-grid"),
    refs,
  ], "sprout");
}
function protection(crop,media,threatPlaceholder=false) {
  return disclosure("Pest and disease protection",[
    note(crop.threat_evidence),
    el("div", crop.watchlist.map(item=>el("div",[
      el("div", [el("h4",item.name), el("span", item.kind, "threat-kind")], "threat-head"),
      ...photo(item.image,item.name,media,false,threatPlaceholder),
      description("Symptoms",item.signs),
      ...(item.stage ? [description("Stage",item.stage)] : []),
      ...(item.conditions ? [description("Conditions",item.conditions)] : []),
      description("Monitoring",item.monitoring),
      description("Prevention and management",item.ipm),
      el("p",[source("Field guide",item.source)],"small")
    ],"threat")), "threat-grid"),
    el("div", [
      el("h4","Pesticide guidance"),
      note(crop.safety),
      ...(crop.label_reference?[el("p",[source("Archived PPQS label for discussion with your adviser",crop.label_reference)],"small")]:[]),
    ], "safety-box"),
  ], "shield");
}
function marketText(quote) {
  if (!quote) return "No matching local or state quote.";
  const amount = quote.verified ? currency(quote.price)+"/quintal" : value(quote.price)+" reported, unit unavailable";
  return quote.scope+" · "+quote.market+" · "+quote.commodity+" · "+quote.variety+" · "+quote.grade+" · "+date(quote.date)+" · "+amount+(quoteIsOld(quote)?" · older than 30 days":"");
}
function quoteIsOld(quote) {
  const day = 24*60*60*1000;
  const indiaOffset = 330*60*1000;
  const quoteDay = new Date(quote.date+"T00:00:00+05:30").getTime();
  const today = Math.floor((Date.now()+indiaOffset)/day)*day-indiaOffset;
  return quote.stale || today-quoteDay > 30*day;
}
function estimate(crop, budget = {}) {
  const quote = crop.market;
  const defaultPrice = quote?.verified && !quoteIsOld(quote) ? quote.price : null;
  const price = budget.price ?? defaultPrice;
  const entries = Object.values(budget.items || {});
  const subtotal = entries.length ? entries.reduce((total,v)=>total+v,0) : null;
  const cost = budget.total ?? (budget.use_items && subtotal != null ? subtotal : crop.estimated_cost);
  const scenarios = Object.entries(crop.yield.scenarios).map(([key,harvest])=>{
    const revenue = crop.price_calculation_available && price != null && harvest.quintals != null ? price*harvest.quintals : null;
    return {key, ...harvest, revenue, profit: revenue != null && cost != null ? revenue-cost : null};
  });
  return {price, defaultPrice, cost, subtotal, scenarios};
}
function amountField(label, amount, max, onChange, placeholder="") {
  const input = el("input");
  Object.assign(input,{type:"number",min:0,max,step:"any",value:amount??"",placeholder});
  input.addEventListener("input",()=>onChange(input.value!=="" && input.validity.valid ? Number(input.value) : null));
  return el("label",[label,input]);
}
function profitStatus(amount) {
  if (amount == null) return {state: "unavailable", label: "Insufficient data", text: "Insufficient data"};
  if (amount > 0) return {state: "positive", label: "Surplus", text: "+" + currency(amount)};
  if (amount < 0) return {state: "negative", label: "Loss", text: "−" + currency(Math.abs(amount))};
  return {state: "neutral", label: "Break-even", text: currency(0)};
}
function profitCell(amount) {
  const p = profitStatus(amount);
  if (p.state === "unavailable") return [el("span", "Insufficient data", "profit-pill unavailable")];
  return [el("span", [el("strong", p.text), " ", el("small", p.label)], "profit-pill " + p.state)];
}
function marketBox(quote) {
  if (!quote) {
    return el("div", [
      el("span", "Market quote", "sub-eyebrow"),
      el("p", "No matching local or state quote.", "small"),
    ], "market-quote-box is-empty");
  }
  const old = quoteIsOld(quote);
  const amount = quote.verified ? currency(quote.price)+"/quintal" : value(quote.price)+" reported, unit unavailable";
  const badges = [
    el("span", quote.scope + " quote", "quote-tag"),
    ...(quote.verified ? [] : [el("span", "Unverified unit", "quote-tag warn")]),
    ...(old ? [el("span", "Older than 30 days", "quote-tag warn")] : []),
  ];
  return el("div", [
    el("div", [el("span", "Market quote", "sub-eyebrow"), el("div", badges, "quote-tags")], "market-quote-head"),
    el("p", [el("strong", amount), " · ", quote.market], "market-quote-main"),
    el("p", [quote.commodity, quote.variety, quote.grade].filter(Boolean).join(" · ") + " · " + date(quote.date), "small"),
    ...(quote.source ? [el("p", [source("Official market report", quote.source)], "small")] : []),
  ], "market-quote-box");
}
function harvestBox(crop) {
  const harvest = crop.yield.scenarios;
  const entries = Object.entries(harvest);
  const availableEntries = entries.filter(([, row]) => row?.quintals != null);
  const maxQ = Math.max(...availableEntries.map(([, row]) => row.quintals), 0);
  const ariaSummary = entries.map(([key, row]) => `${scenarioNames[key]}: ${row?.quintals != null ? value(row.quintals) + " quintals" : "Insufficient data"}`).join(", ");
  const bars = availableEntries.length
    ? (() => {
        const container = el("div", availableEntries.map(([key, row]) => {
          const q = row.quintals;
          const pct = maxQ > 0 ? Math.max(0, Math.min(100, (q / maxQ) * 100)) : 0;
          const fill = el("div", [], "bar-fill " + key);
          fill.style.width = pct.toFixed(1) + "%";
          const track = el("div", [fill], "bar-track");
          return el("div", [
            el("div", [el("strong", scenarioNames[key]), el("span", row?.quintals_per_acre != null ? value(row.quintals_per_acre) + " q/acre" : "Insufficient data", "small")], "bar-meta"),
            track,
            el("div", [el("strong", value(q) + " q"), el("span", row?.quintals_per_acre != null ? value(row.quintals_per_acre) + " q/ac" : "", "bar-sub-rate")], "bar-value-wrap"),
          ], "harvest-bar-row");
        }), "harvest-bars-bento");
        container.setAttribute("role", "img");
        container.setAttribute("aria-label", "Estimated harvest scenarios: " + ariaSummary);
        return container;
      })()
    : el("p", "Insufficient data for a verified harvest quantity.", "harvest-empty-note");
  const yearsText = crop.yield.years?.length ? crop.yield.years.join(", ") + " · " : "";
  return el("div", [
    el("div", [el("span", [svgIcon(ICONS.chart)], "mini-icon"), el("div", [
      el("h4", "Harvest estimation"),
      el("p", crop.yield.scope + " records · " + yearsText + crop.yield.basis, "small"),
    ])], "harvest-head"),
    ...(crop.yield.limitation ? [note(crop.yield.limitation)] : []),
    note("Scenarios use the lowest, average and highest observed annual yields. Price and expenses are held constant across all three."),
    bars,
  ], "harvest-bento");
}
function comparison(plan, target, selectedKey=null) {
  const rows = plan.crops.map(crop=>{
    const budget = budgets[crop.crop] || {};
    return [crop,budget,estimate(crop,budget)];
  });
  const selectedCol = selectedKey ? plan.crops.findIndex(c => c.crop === selectedKey) + 1 : 0;
  const metric = (name, getter) => [name,...rows.map(([c,b,e])=>getter(c,b,e))];
  target.className = "card comparison-card";
  target.replaceChildren(
    el("div", [
      el("p", "SIDE-BY-SIDE OVERVIEW", "eyebrow"),
      el("h2", "Compare crops"),
      note("Metrics reflect the scenarios and any selling price or expense adjustments entered for each crop."),
    ], "comparison-head"),
    table(["Measure",...plan.crops.map(c => c.crop === selectedKey ? [c.name, " ", el("span", "Selected", "col-selected-tag")] : c.name)],[
      metric("Suitability",c=>[el("span", c.suitability.category, "tag " + c.suitability.category.toLowerCase())]),
      metric("Crop duration",c=>c.guide.duration),
      metric("Water needs",c=>c.guide.water),
      metric("Average harvest",c=>c.yield.scenarios.average.quintals == null ? "Insufficient data" : value(c.yield.scenarios.average.quintals)+" q"),
      metric("Seed cost",(_,b)=>currency(b.items?.seed)),
      metric("Cultivation cost",(_,__,e)=>currency(e.cost)),
      metric("Average revenue",(_,__,e)=>currency(e.scenarios[1].revenue)),
      metric("Average profit",(_,__,e)=>profitCell(e.scenarios[1].profit)),
      metric("Main risks",c=>{
        const checks = c.suitability.checks;
        if (!checks) return c.suitability.cautions?.[0] || c.watchlist[0]?.name || "Confirm field conditions";
        if (["Review","Conflict","Unknown"].includes(checks?.water?.status)) return "Water supply";
        if (["Review","Conflict"].includes(checks?.ph?.status)) return "Soil pH";
        if (["Review","Conflict"].includes(checks?.soil_type?.status)) return "Soil and drainage";
        return c.watchlist[0]?.name || "None listed";
      }),
    ], selectedCol > 0 ? selectedCol : -1)
  );
}
function finances(crop, onBudgetChange) {
  const budget = budgets[crop.crop] ||= {items:{},use_items:false};
  const breakdown = el("p", "", "small");
  const figures = el("div");
  const repaint = ()=>{
    const e = estimate(crop,budget);
    breakdown.textContent = (e.subtotal == null ? "No itemised costs entered." : "Subtotal of entered items: "+currency(e.subtotal))+
      " Total used: "+currency(e.cost)+".";
    const average=e.scenarios.find(row=>row.key==="average");
    const avgProfit = profitStatus(average?.profit);
    const kpiData = [
      {label: "Estimated average harvest", val: average?.quintals == null ? "Insufficient data" : value(average.quintals)+" q", sub: average?.quintals_per_acre != null ? value(average.quintals_per_acre)+" q/acre" : "", cls: "kpi-harvest", icon: "sprout"},
      {label: "Cultivation expenses", val: currency(e.cost), sub: budget.total != null ? "Manual total" : budget.use_items && e.subtotal != null ? "From breakdown" : crop.estimated_cost != null ? "CACP benchmark" : "Not entered", cls: "kpi-expenses", icon: "receipt"},
      {label: "Gross revenue", val: currency(average?.revenue), sub: !crop.price_calculation_available ? "Harvest or product basis needed" : e.price != null ? currency(e.price)+"/quintal" : "Price needed", cls: "kpi-revenue", icon: "trend"},
      {label: "Estimated net profit", val: avgProfit.text, sub: avgProfit.state === "unavailable" ? (crop.price_calculation_available ? "Price or cost needed" : "Harvest or product basis needed") : "", cls: "kpi-profit metric-profit is-" + avgProfit.state, icon: "rupee", badge: avgProfit.state === "unavailable" ? null : avgProfit.label},
    ];
    const metrics=el("div", kpiData.map(k => el("div", [
      el("div", [el("span", k.label, "metric-label"), el("span", [svgIcon(ICONS[k.icon])], "kpi-icon")], "kpi-top"),
      el("strong", k.val),
      ...(k.badge
        ? [el("span", k.badge, "kpi-status-pill is-" + avgProfit.state)]
        : k.sub ? [el("span", k.sub, "metric-sub")] : []),
    ], "metric " + k.cls)), "finance-kpis");
    figures.replaceChildren(metrics,table(["Scenario","Yield (q/acre)","Harvest (q)","Expenses","Revenue","Net profit"],
      e.scenarios.map(row=>[scenarioNames[row.key],value(row.quintals_per_acre),value(row.quintals),currency(e.cost),currency(row.revenue),profitCell(row.profit)])));
    onBudgetChange(crop.crop);
  };
  const controlsBox = crop.price_calculation_available
    ? (() => {
        const priceHint = estimate(crop,budget).defaultPrice;
        return el("div", [
          el("div",[
            amountField("Selling price (₹/quintal)",budget.price,1e6,v=>{budget.price=v;repaint()},priceHint==null?"Enter local price":value(priceHint)),
            amountField("Total costs for your land (₹)",budget.total,1e9,v=>{budget.total=v;repaint()},"Optional override")
          ],"fields two finance-fields"),
          ...(priceHint == null ? [note("Enter a confirmed selling price. Unverified or older quotes are excluded from calculations.")] : []),
        ], "finance-controls-box");
      })()
    : el("div", [note("Insufficient data for revenue. A verified harvest quantity and matching sale product are needed.")], "finance-controls-box is-note");
  const parts = [
    el("div", [el("span", [svgIcon(ICONS.chart)], "summary-icon"), el("h3","Harvest, expenses and returns")], "section-heading"),
    el("div", [harvestBox(crop), el("div", [marketBox(crop.market), controlsBox], "economics-side-stack")], "economics-top-grid"),
  ];
  const use = el("input");
  use.type="checkbox"; use.checked=budget.use_items;
  use.addEventListener("change",()=>{budget.use_items=use.checked;repaint()});
  parts.push(disclosure("Cultivation expense breakdown",[
    note("Enter costs in rupees for the whole area. Missing items are counted as zero only if you mark the breakdown complete."),
    el("div",Object.entries(costNames).map(([key,label])=>amountField(label+" (₹)",budget.items[key],1e9,v=>{
      if(v==null) delete budget.items[key];else budget.items[key]=v;
      repaint();
    })),"fields three"),
    el("label",[use," Use this complete breakdown as the total"],"choice"),
    breakdown,
  ]));
  if (crop.estimated_cost != null) parts.push(el("p",[
    "Default expense uses the average harvest × the national "+currency(crop.cost_rate)+"/quintal benchmark for 2024–25, covering paid costs and family labour. A complete breakdown or total replaces it. ",
    source("CACP benchmark",crop.cost_source)],"small"));
  else parts.push(note("A matching cultivation cost benchmark is unavailable. Enter your own total or complete breakdown."));
  parts.push(figures);
  repaint();
  return el("section",parts,"section");
}
function suitabilityPanel(crop) {
  const s = crop.suitability;
  const alerts = cropAlerts(crop);
  let favourable;
  let attention;
  let severe;
  if (s.checks) {
    favourable = cropReasons(crop);
    const conflictItems = Object.values(s.checks)
      .filter(entry => entry.status === "Conflict")
      .map(entry => entry.explanation);
    severe = [...new Set([...alerts, ...conflictItems])];
    const severeSet = new Set(severe);
    attention = (s.cautions || []).filter(text => !severeSet.has(text));
  } else {
    favourable = s.reasons || [];
    const isSevere = text => /outside the screening range|may be inadequate for this crop/i.test(text);
    const severeLegacy = (s.cautions || []).filter(isSevere);
    severe = [...new Set([...alerts, ...severeLegacy])];
    const severeSet = new Set(severe);
    attention = (s.cautions || []).filter(text => !severeSet.has(text));
  }
  const block = (title, items, fallback, iconName, css) => el("div", [
    el("div", [el("span", [svgIcon(ICONS[iconName])], "suit-icon"), el("h4", title)], "suit-head"),
    ...(items.length
      ? [el("ul", items.map(text => el("li", text)), "suit-list")]
      : [el("p", fallback, "small")]),
  ], "suit-box " + css);
  return el("div", [
    block("Favourable conditions", favourable, "No specific favourable signals recorded.", "check", "suit-favourable"),
    block("Conditions requiring attention", attention, "No additional soil or season cautions flagged.", "info", "suit-attention"),
    block("Before planting & risks", severe, "No severe screening limits triggered; confirm field conditions and watchlists below.", "warning", severe.length ? "suit-risks has-risks" : "suit-risks"),
  ], "suitability-grid");
}
function renderCropDetail(crop, media, onBudgetChange) {
  const s = crop.suitability;
  const alerts = cropAlerts(crop);
  const specCards = [
    ["Duration", crop.guide.duration],
    ["Water", crop.guide.water],
    ["Soil fit", s.soil],
    ["Season", s.season],
  ].map(([label, val]) => el("div", [el("span", label, "spec-label"), el("p", val, "spec-val")], "crop-spec-tile"));
  return el("article", [
    el("div", [
      el("p", "SELECTED CROP ANALYSIS", "eyebrow"),
      el("div", [
        ...photo(crop.crop, crop.name, media, true),
        el("div", [
          el("div", [el("h2", crop.name), el("span", s.category + " suitability", "tag " + s.category.toLowerCase())], "summary"),
          el("div", specCards, "crop-specs-grid"),
          ...(alerts.length ? [el("div", [el("h3", "Before planting"), el("ul", alerts.map(words => el("li", words)))], "crop-alerts")] : []),
        ], "crop-header-copy"),
      ], "crop-overview"),
    ], "detail-overview-wrap"),
    suitabilityPanel(crop),
    finances(crop, onBudgetChange),
    el("div", [cropGuide(crop), protection(crop, media)], "crop-guides-stack"),
  ], "card crop-result-card analysis-panel");
}

function nutrientUnitFor(farm, key) {
  if (farm.nutrient_units) {
    const unit = farm.nutrient_units[key];
    return unit && unit !== "other" ? unit : null;
  }
  return farm.nutrient_unit === "kg_ha" ? "kg/ha" : null;
}

function summarizeNutrientUnits(farm) {
  if (!farm.nutrient_units) {
    return farm.nutrient_unit === "kg_ha"
      ? {label: "Available N, P & K (kg/ha)", warn: false}
      : {label: "Other or unknown units", warn: true};
  }
  const entered = ["n", "p", "k"].filter(key => farm[key] != null);
  if (!entered.length) return {label: "NPK readings not entered", warn: true};
  const units = entered.map(key => nutrientUnitFor(farm, key));
  if (units.every(unit => unit === "kg/ha")) return {label: "Available N, P & K (kg/ha)", warn: false};
  if (units.some(unit => unit === "kg/ha")) return {label: "Mixed / partial units", warn: true};
  return {label: "Other or unknown units", warn: true};
}

async function renderPlan(next) {
  plan = next;
  budgets = structuredClone(next.budgets || {});
  const media = await credits;
  const farm = next.farm;
  const summary = el("h1","Your farming plan");
  summary.tabIndex=-1;
  const saveStatus=note("");
  saveStatus.setAttribute("role","status");
  const save = el("button", [svgIcon(ICONS.bookmark), el("span", "Save plan")], "save-plan-btn");
  save.disabled = !next.crops.length;
  save.addEventListener("click",async ()=>{
    save.disabled=true;
    saveStatus.classList.remove("error");
    try {await api("/api/plans",{id:next.id,budgets});saveStatus.textContent="Saved on this device."}
    catch(error){saveStatus.classList.add("error");saveStatus.textContent=error.message}
    finally{save.disabled=false}
  });
  const farmMeta = [
    ["Location", next.location.district + ", " + next.location.state, "PIN " + farm.pin, "pin"],
    ["Land area", value(next.acres) + " acres", "", "area"],
    ["Season", next.season, "", "season"],
    ["Irrigation", farm.irrigation, "", "water"],
    ["Soil type", farm.soil_type, "", "soil"],
    ...(farm.previous_crop ? [["Previous crop", farm.previous_crop, "", "sprout"]] : []),
    ...(farm.available_water_mm != null ? [["Water reserve", value(farm.available_water_mm) + " mm", "Cycle supply", "water"]] : []),
  ].map(([label, val, sub, icon]) => el("div", [
    el("span", [svgIcon(ICONS[icon])], "meta-icon"),
    el("div", [el("span", label, "meta-label"), el("strong", val), ...(sub ? [el("span", sub, "meta-sub")] : [])], "meta-copy"),
  ], "farm-meta-tile"));

  const unitSummary = summarizeNutrientUnits(farm);
  const organicCarbonCheck = next.crops.map(crop => crop.suitability?.checks?.oc)
    .find(check => check?.status === "Review" || check?.status === "Supported");
  const soilWarn = unitSummary.warn ||
    /^(Review low|Nutrient suitability is incomplete)/i.test(next.soil_note || "") ||
    organicCarbonCheck?.status === "Review";

  const soilTiles = [
    ["pH", value(farm.ph), "Acidity", "Scale 0–14", "ph"],
    ...(["n", "p", "k"].map(key => {
      const label = key === "n" ? "Nitrogen" : key === "p" ? "Phosphorus" : "Potassium";
      const val = farm[key];
      const unit = nutrientUnitFor(farm, key);
      const unitHint = val == null ? "Not provided" : unit ? unit : "Unit unknown";
      return [key.toUpperCase(), val == null ? "—" : value(val), label, unitHint, key];
    })),
  ].map(([abbr, val, name, unitHint, cls]) => el("div", [
    el("div", [el("span", abbr, "soil-abbr"), el("span", name, "soil-name")], "soil-tile-head"),
    el("strong", val),
    el("span", unitHint, "soil-unit-tag"),
  ], "soil-mini-tile soil-" + cls));

  const extraSoilEntries = Object.entries(farm.additional_soil || {});
  const extraSoilRow = extraSoilEntries.length
    ? el("div", extraSoilEntries.map(([key, reading]) =>
        el("span", `${key.toUpperCase()}: ${value(reading.value)}${reading.unit ? " " + reading.unit : " (unit unknown)"}`, "soil-extra-pill")
      ), "soil-extra-grid")
    : null;
  const excludedNote = farm.screening_excluded?.length
    ? note("Excluded from nutrient screening: " + farm.screening_excluded.map(k => k.toUpperCase()).join(", ") + ".")
    : null;

  const overviewSection = el("section", [
    el("div", [el("p", "FARM OVERVIEW", "eyebrow"), el("h2", next.location.district + ", " + next.location.state)], "compact-card-head"),
    el("div", farmMeta, "farm-meta-grid"),
  ], "card farm-summary");

  const soilProfileSection = el("section", [
    el("div", [
      el("div", [el("p", "SOIL PROFILE", "eyebrow"), el("h2", "Soil readings")]),
      el("span", unitSummary.label, "unit-pill" + (unitSummary.warn ? " is-other" : "")),
    ], "soil-profile-head"),
    el("div", soilTiles, "soil-profile-grid"),
    ...(extraSoilRow ? [extraSoilRow] : []),
    el("div", [
      el("span", [svgIcon(ICONS[soilWarn ? "warning" : "info"])], "soil-note-icon"),
      el("div", soilAnalysis(next)),
    ], "soil-note-banner" + (soilWarn ? " is-warn" : "")),
    ...(excludedNote ? [excludedNote] : []),
  ], "card soil-profile-card");

  const sections = [
    el("header",[
      el("div", [el("p", "RECOMMENDATIONS & ECONOMICS", "eyebrow"), summary]),
      el("div", [save, saveStatus], "save-plan-bar"),
    ],"page-title results-topbar"),
    el("div", [overviewSection, soilProfileSection], "results-overview-grid"),
  ];
  if (!next.crops.length) {
    sections.push(el("section",[el("h2","Crop recommendations"),note("No supported crops passed the available field checks. Review soil, water access and the local crop package with your KVK.")],"card"));
  } else {
    let selectedKey = next.crops[0].crop;
    const compare = el("section",[],"card comparison-card");
    const detailHost = el("div", [], "selected-analysis-host");
    detailHost.id = "selected-crop-analysis";
    const cardRefs = new Map();

    const refreshProfitFor = cropKey => {
      const ref = cardRefs.get(cropKey);
      const cropObj = next.crops.find(c => c.crop === cropKey);
      if (!ref || !cropObj) return;
      const e = estimate(cropObj, budgets[cropKey] || {});
      const avgProfit = profitStatus(e.scenarios.find(r => r.key === "average")?.profit);
      ref.profitValue.textContent = avgProfit.text;
      ref.profitBadge.textContent = avgProfit.state === "unavailable" ? "" : avgProfit.label;
      ref.profitBadge.hidden = avgProfit.state === "unavailable";
      ref.profitWrap.className = "grid-profit-pill is-" + avgProfit.state;
    };

    const onBudgetChange = cropKey => {
      refreshProfitFor(cropKey);
      comparison(next, compare, selectedKey);
    };

    const selectCrop = (cropKey, userTriggered=false) => {
      selectedKey = cropKey;
      for (const [k, ref] of cardRefs) {
        const active = k === selectedKey;
        ref.card.classList.toggle("is-selected", active);
        ref.btn.setAttribute("aria-pressed", active ? "true" : "false");
        ref.btn.textContent = active ? "Selected for analysis ✓" : "View Analysis →";
      }
      const selectedCrop = next.crops.find(c => c.crop === selectedKey);
      if (selectedCrop) {
        detailHost.replaceChildren(renderCropDetail(selectedCrop, media, onBudgetChange));
      }
      comparison(next, compare, selectedKey);
      if (userTriggered) {
        const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
        detailHost.scrollIntoView({behavior: reduced ? "auto" : "smooth", block: "start"});
      }
    };

    const gridCards = next.crops.map(crop => {
      const s = crop.suitability;
      const e = estimate(crop, budgets[crop.crop] || {});
      const avgHarvest = crop.yield.scenarios.average.quintals == null ? "Insufficient data" : value(crop.yield.scenarios.average.quintals) + " q";
      const avgProfit = profitStatus(e.scenarios.find(r => r.key === "average")?.profit);
      const profitValue = el("strong", avgProfit.text);
      const profitBadge = el("span", avgProfit.state === "unavailable" ? "" : avgProfit.label, "grid-profit-tag");
      profitBadge.hidden = avgProfit.state === "unavailable";
      const profitWrap = el("div", [profitValue, profitBadge], "grid-profit-pill is-" + avgProfit.state);
      const btn = el("button", "View Analysis →", "view-analysis-btn");
      btn.type = "button";
      btn.setAttribute("aria-pressed", "false");
      btn.addEventListener("click", () => selectCrop(crop.crop, true));

      const card = el("article", [
        ...photo(crop.crop, crop.name, media, true),
        el("div", [
          el("div", [el("h3", crop.name), el("span", s.category, "tag " + s.category.toLowerCase())], "grid-card-head"),
          el("dl", [
            el("div", [el("dt", "Avg. harvest"), el("dd", avgHarvest)], "grid-stat"),
            el("div", [el("dt", "Duration"), el("dd", crop.guide.duration)], "grid-stat"),
            el("div", [el("dt", "Est. net profit"), el("dd", [profitWrap])], "grid-stat grid-stat-profit"),
          ], "grid-stats"),
          btn,
        ], "grid-card-body"),
      ], "card crop-summary-card");
      card.dataset.crop = crop.crop;
      cardRefs.set(crop.crop, {card, btn, profitValue, profitBadge, profitWrap});
      return card;
    });

    sections.push(
      el("header",[el("h2","Recommended crops"),note("Select a crop to view its detailed suitability, harvest scenarios, financial estimates and cultivation guide.")],"results-section-head"),
      el("div", gridCards, "crop-cards-grid"),
      compare,
      detailHost,
    );
    selectCrop(selectedKey, false);
  }
  if (next.excluded_crops?.length) {
    const excludedItems = next.excluded_crops.map(item => el("li", [
      el("strong", item.name + ": "),
      (item.reasons || []).join(" ") || "Excluded by agronomic screening.",
    ]));
    const excludedCard = disclosure(`Crops excluded by field checks (${next.excluded_crops.length})`, [
      note("These regional crops triggered a major soil, pH, water, or climate conflict for your inputs."),
      el("ul", excludedItems, "excluded-crops-list"),
    ], "warning");
    excludedCard.classList.add("excluded-crops-details");
    sections.push(excludedCard);
  }
  output.replaceChildren(...sections);
  const recent=document.querySelector("#dashboard-plan");
  const open=el("a","View current plan ↗","action");open.href="#results";
  recent.replaceChildren(el("section",[el("div",[el("p","CURRENT SESSION PLAN","eyebrow"),el("h2",next.location.district+", "+next.location.state),note(next.season+" · "+value(next.acres)+" acres")]),open],"card dashboard-plan-card"));
  recent.hidden=false;
}

const upload = document.querySelector("#soil-upload");
const dropZone = document.querySelector("#drop-zone");
const browseSoil = document.querySelector("#browse-soil");
const soilFeedback = document.querySelector("#soil-feedback");
const soilStateBadge = document.querySelector("#soil-state-badge");
const soilFileMeta = document.querySelector("#soil-file-meta");
const soilStatus = document.querySelector("#soil-status");
const soilReview = document.querySelector("#soil-review");
const compareButton = document.querySelector("#compare-crops") || submitButton;
const optionalSoil = document.querySelector("#optional-soil");
const microSoil = document.querySelector("#micro-soil");
const nutrientKeys = ["ph", "n", "p", "k"];
const massUnits = ["kg/ha","mg/kg","ppm","%"];
const soilFields = [
  ["ph","Soil pH",[]], ["n","Nitrogen (N)",massUnits], ["p","Phosphorus (P)",massUnits], ["k","Potassium (K)",massUnits],
  ["ec","Electrical conductivity (EC)",["dS/m","mS/cm"]], ["oc","Organic carbon (OC)",massUnits],
  ["s","Sulphur (S)",massUnits], ["ca","Calcium (Ca)",[...massUnits,"cmol(+)/kg","meq/100g"]],
  ["mg","Magnesium (Mg)",[...massUnits,"cmol(+)/kg","meq/100g"]], ["cec","Cation exchange capacity (CEC)",["cmol(+)/kg","meq/100g"]],
  ["zn","Zinc (Zn)",massUnits], ["fe","Iron (Fe)",massUnits], ["mn","Manganese (Mn)",massUnits],
  ["cu","Copper (Cu)",massUnits], ["b","Boron (B)",massUnits], ["mo","Molybdenum (Mo)",massUnits],
];
const coreNutrients = ["n","p","k"];
const soilControls = new Map();
const excludedNutrients = new Set();
let reportVersion = 0;
let importingSoil = false;
let submittingPlan = false;
let soilPreview = null;
const allowedMimeTypes = new Set(["application/pdf", "image/png", "image/jpeg", "image/webp"]);
const allowedExtPattern = /\.(pdf|png|jpe?g|webp)$/i;

function formatFileSize(bytes) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return Math.round(bytes / 1024) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}
function isAllowedSoilFile(file) {
  return file.type ? allowedMimeTypes.has(file.type) : allowedExtPattern.test(file.name);
}
function setSoilFeedback(state, badge, message, file=null) {
  if (soilFeedback) soilFeedback.dataset.state = state;
  if (soilStateBadge) soilStateBadge.textContent = badge;
  if (soilFileMeta) {
    if (file) {
      soilFileMeta.textContent = file.name + " · " + formatFileSize(file.size);
      soilFileMeta.hidden = false;
    } else {
      soilFileMeta.textContent = "";
      soilFileMeta.hidden = true;
    }
  }
  soilStatus.textContent = message;
  soilStatus.classList.toggle("error", state === "error");
}
function setExtractedFields(fields) {
  const extractedSet = new Set(fields);
  for (const key of nutrientKeys) {
    const pill = form.querySelector(`[data-extracted="${key}"]`);
    const card = pill?.closest(".nutrient-card");
    const active = extractedSet.has(key);
    if (pill) pill.hidden = !active;
    if (card) card.classList.toggle("is-extracted", active);
  }
}

function soilUnit(label, units) {
  const select = el("select");
  select.setAttribute("aria-label",label+" unit");
  select.add(new Option("Choose unit",""));
  for (const unit of units) select.add(new Option(unit,unit));
  select.add(new Option("Unknown","unknown"));
  return select;
}

for (const [index,[key,label,units]] of soilFields.entries()) {
  const field = form.elements[key] || el("input");
  const unit = units.length ? soilUnit(label,units) : null;
  if (index >= 4) {
    Object.assign(field,{type:"number",min:0,max:100000,step:"any"});
    const group = el("div",[el("label",[label,field]),unit],"soil-reading");
    (index < 10 ? optionalSoil : microSoil).append(group);
  } else if (unit) {
    field.closest(".soil-reading").append(unit);
  }
  soilControls.set(key,{field,unit});
}
soilFormReady = true;

for (const key of nutrientKeys) {
  form.elements[key].addEventListener("input", () => {
    const pill = form.querySelector(`[data-extracted="${key}"]`);
    const card = pill?.closest(".nutrient-card");
    if (pill) pill.hidden = true;
    if (card) card.classList.remove("is-extracted");
  });
}

function syncSoilForm() {
  const reviewing = soilPreview !== null;
  compareButton.disabled = importingSoil || reviewing || submittingPlan;
  if (nextButton) nextButton.disabled = currentStep === 1 && (importingSoil || reviewing);
  upload.disabled = submittingPlan;
  for (const {field,unit} of soilControls.values()) {
    field.readOnly = reviewing;
    if (unit) unit.disabled = reviewing;
  }
}

function closeSoilReview(restore) {
  if (soilPreview && restore) {
    for (const [key,original] of soilPreview) {
      const {field,unit} = soilControls.get(key);
      field.value = original.value;
      if (unit) unit.value = original.unit;
    }
  }
  soilPreview = null;
  soilReview.replaceChildren();
  soilReview.hidden = true;
}

function reviewSoilReport(readings, file=null) {
  const heading = el("h3","Review extracted soil data");
  heading.id = "soil-review-title";
  const rows = [];
  const extractedCore = [];
  soilPreview = new Map();
  for (const [key,label,units] of soilFields) {
    const reading = readings[key];
    if (!reading) continue;
    const control = soilControls.get(key);
    soilPreview.set(key,{value:control.field.value,unit:control.unit?.value});
    const field = el("input");
    Object.assign(field,{type:"number",min:0,max:control.field.max,step:"any",value:reading.value ?? ""});
    const unit = units.length ? soilUnit(label,units) : null;
    const unitSupported = units.includes(reading.unit);
    if (unit) unit.value = unitSupported ? reading.unit : "";
    control.field.value = field.value;
    if (control.unit) control.unit.value = unit.value;
    if (field.value !== "" && nutrientKeys.includes(key)) extractedCore.push(key);
    const row = el("div",[el("label",[label,field])],"soil-review-row");
    if (unit) row.append(el("label",["Unit",unit]));
    const warning = reading.warning || (unit && !unitSupported ? "Select the unit shown on the report." : "");
    if (warning) row.append(el("p",warning,"small soil-warning"));
    let exclude = null;
    if (reading.screening_excluded && coreNutrients.includes(key)) {
      exclude = el("input");
      Object.assign(exclude,{type:"checkbox",checked:true});
      row.append(el("label",[exclude,"Exclude this reading from nutrient screening"],"choice soil-warning"));
    }
    rows.push({key,field,unit,row,exclude});
  }
  setExtractedFields(extractedCore);
  const confirm = el("button","Confirm Soil Data");
  confirm.type = "button";
  const cancel = el("button","Use manual entry","quote-button");
  cancel.type = "button";
  const reviewStatus = note("");
  reviewStatus.setAttribute("role","status");
  confirm.addEventListener("click",()=>{
    for (const {field,unit} of rows) {
      if (!field.reportValidity()) return;
      if (field.value && unit && !unit.value) {
        reviewStatus.textContent = "Choose the unit shown on the report, or choose Unknown.";
        unit.focus();
        return;
      }
    }
    const confirmedCore = [];
    for (const {key,field,unit,exclude} of rows) {
      const control = soilControls.get(key);
      control.field.value = field.value;
      if (control.unit) control.unit.value = field.value ? unit.value : "";
      excludedNutrients.delete(key);
      if (exclude?.checked && field.value) excludedNutrients.add(key);
      if (field.value !== "" && nutrientKeys.includes(key)) confirmedCore.push(key);
    }
    setExtractedFields(confirmedCore);
    closeSoilReview(false);
    syncSoilForm();
    setSoilFeedback("completed", "Data confirmed", "Soil data confirmed. Complete the remaining farm details before comparing crops.", file);
    upload.focus();
  });
  cancel.addEventListener("click",()=>{
    closeSoilReview(true);
    upload.value = "";
    setExtractedFields([]);
    syncSoilForm();
    setSoilFeedback("idle", "Manual entry", "Enter the soil readings manually.");
    soilControls.get("ph").field.focus();
  });
  soilReview.replaceChildren(heading,note("Check the readings and units against your report before confirming."),
    ...rows.map(entry=>entry.row),el("div",[confirm,cancel],"soil-actions"),reviewStatus);
  soilReview.hidden = false;
  const extracted = rows.filter(({field})=>field.value !== "").length;
  const missing = soilFields.length - extracted;
  setSoilFeedback(
    extracted === soilFields.length ? "completed" : "partial",
    extracted === soilFields.length ? "Extraction completed" : "Review extracted data",
    `Extracted ${extracted} of ${soilFields.length} soil readings. ${missing} could not be filled in. Review the values and units below.`,
    file
  );
}

async function handleSoilUpload() {
  const file = upload.files[0];
  if (!file) {
    setExtractedFields([]);
    setSoilFeedback("idle", "No file selected", "Optional — upload a PDF or clear soil-report image (up to 8 MB), or enter readings manually below.");
    return;
  }
  const current = ++reportVersion;
  closeSoilReview(true);
  setExtractedFields([]);
  if (!isAllowedSoilFile(file)) {
    setSoilFeedback("error", "Invalid file", "Choose a PDF, PNG, JPEG or WebP file.", file);
    upload.value = "";
    return;
  }
  importingSoil = true;
  syncSoilForm();
  setSoilFeedback("extracting", "Extracting soil readings", "Reading the soil report…", file);
  try {
    if (file.size > 8*1024*1024) throw Error("The report exceeds the 8 MB upload limit.");
    const {readings} = await api("/api/soil-report",file);
    if (current !== reportVersion) return;
    if (!readings || !soilFields.some(([key])=>readings[key] && typeof readings[key] === "object")) {
      throw Error("The app received an unreadable extraction result. Restart Fieldwise and try again.");
    }
    reviewSoilReport(readings, file);
  } catch (error) {
    if (current !== reportVersion) return;
    setSoilFeedback("error", "Extraction failed", error.message, file);
    upload.value = "";
  } finally {
    if (current === reportVersion) {
      importingSoil = false;
      syncSoilForm();
    }
  }
}

browseSoil?.addEventListener("click", () => upload.click());
for(const type of ["dragenter","dragover"])dropZone.addEventListener(type,event=>{event.preventDefault();dropZone.classList.add("is-dragging")});
for(const type of ["dragleave","drop"])dropZone.addEventListener(type,event=>{event.preventDefault();dropZone.classList.remove("is-dragging")});
dropZone.addEventListener("drop",event=>{
  const file=event.dataTransfer.files[0];
  if(!file)return;
  if(!isAllowedSoilFile(file)){
    setSoilFeedback("error", "Invalid file", "Choose a PDF, PNG, JPEG or WebP file.", file);
    return;
  }
  const transfer=new DataTransfer();transfer.items.add(file);upload.files=transfer.files;
  upload.dispatchEvent(new Event("change"));
});
upload.addEventListener("change",handleSoilUpload);

function soilPayload() {
  const measuredUnit = unit => unit.value && unit.value !== "unknown" ? unit.value : null;
  const nutrient_units = Object.fromEntries(coreNutrients.map(key=>[key,measuredUnit(soilControls.get(key).unit)]));
  const additional_soil = {};
  for (const [key] of soilFields.slice(4)) {
    const {field,unit} = soilControls.get(key);
    if (field.value) additional_soil[key] = {value:Number(field.value),unit:measuredUnit(unit)};
  }
  return {nutrient_units,additional_soil,screening_excluded:[...excludedNutrients]};
}

form.addEventListener("submit",async event=>{
  event.preventDefault();
  if (importingSoil || soilPreview || submittingPlan) return;
  submittingPlan=true;
  syncSoilForm();
  status.textContent="Checking your farm details…";
  status.classList.remove("error");
  try {
    const pin=form.elements.pin.value;
    const lookedUp=resolvedPin===pin;
    await lookup(pin);
    if (!lookedUp && !districtChoice.hidden) {
      showStep(0);districtSelect.focus();status.textContent="Choose your district, then compare crops.";return;
    }
    const values=Object.fromEntries(new FormData(form));
    for(const name of ["acres","ph","location_index"]) values[name]=Number(values[name]);
    values.available_water_mm = values.available_water_mm === "" ? null : Number(values.available_water_mm);
    for(const name of coreNutrients) {
      values[name] = values[name] === "" ? null : Number(values[name]);
      const {unit} = soilControls.get(name);
      if (values[name] !== null && !unit.value) {
        showStep(1);
        unit.focus();
        throw Error("Choose a reporting unit for "+name.toUpperCase()+", or choose Unknown.");
      }
    }
    Object.assign(values,soilPayload());
    await renderPlan(await api("/api/recommend",values));
    status.textContent="";
    location.hash="results";
  } catch(error) {status.classList.add("error");status.textContent=error.message}
  finally {submittingPlan=false;syncSoilForm()}
});

function formatSavedDate(timestamp) {
  if (!timestamp) return "";
  const parsed = new Date(timestamp);
  return Number.isNaN(parsed.getTime()) ? "" : shortDate.format(parsed);
}

async function savedPage(view, isCurrent = () => true) {
  const intro = el("header", [
    el("p", "FIELDWISE / YOUR WORKSPACE", "eyebrow"),
    el("h1", "Every harvest has a plan."),
    el("p", "Revisit your farming decisions and prepare for your next season.", "saved-subtitle"),
  ], "page-title saved-intro");

  const ctaLink = el("a", [el("span", "Create Farming Plan"), el("span", "→")], "action saved-create-btn");
  ctaLink.href = "#plan";
  const ctaArt = svgIcon([
    "M12 21V11",
    "M12 16C5 16 3 11 3 5c6 0 9 4 9 11Z",
    "M12 11C12 5 15 2 21 2c0 6-3 9-9 9Z",
  ], "saved-cta-art");
  const ctaCard = el("section", [
    el("div", [
      el("p", "NEW SEASON", "eyebrow"),
      el("h2", "Ready for another harvest?"),
      el("p", "Use your soil report, PIN code and land area to compare crops and estimate returns.", "saved-cta-copy"),
      ctaLink,
    ], "saved-cta-body"),
    ctaArt,
  ], "card saved-cta-card");

  const loadingCard = el("section", [
    el("span", [svgIcon(ICONS.bookmark)], "saved-state-icon"),
    el("h2", "Loading saved farming plans…"),
    note("Fetching plans stored on this device."),
  ], "card saved-state-card");

  view.replaceChildren(intro, loadingCard);

  let entries;
  try {
    entries = await api("/api/plans");
    if (!isCurrent()) return;
  } catch (error) {
    if (!isCurrent()) return;
    const retry = el("button", "Try again", "secondary");
    retry.type = "button";
    retry.addEventListener("click", () => savedPage(view, isCurrent));
    const fallbackLink = el("a", "Create Farming Plan →", "action");
    fallbackLink.href = "#plan";
    const errCard = el("section", [
      el("span", [svgIcon(ICONS.warning)], "saved-state-icon is-error"),
      el("h2", "Could not load saved plans"),
      el("p", error.message, "small error"),
      el("div", [retry, fallbackLink], "saved-state-actions"),
    ], "card saved-state-card is-error");
    view.replaceChildren(intro, errCard);
    return;
  }

  const countCard = el("section", [
    el("div", [
      el("span", "Saved farm plans", "saved-count-label"),
      el("span", [svgIcon(ICONS.bookmark)], "saved-count-icon"),
    ], "saved-count-top"),
    el("strong", String(entries.length), "saved-count-num"),
    el("p", entries.length === 1 ? "1 plan stored locally on this device." : entries.length + " plans stored locally on this device.", "small"),
  ], "card saved-count-card");

  const overviewGrid = el("div", [countCard, ctaCard], "saved-overview-grid");

  if (!entries.length) {
    const emptyLink = el("a", [el("span", "Create Farming Plan"), el("span", "→")], "action saved-empty-btn");
    emptyLink.href = "#plan";
    const emptyCard = el("section", [
      el("span", [svgIcon(ICONS.sprout)], "saved-empty-art"),
      el("h2", "Your next harvest starts here."),
      note("Saved farming plans will appear here once you generate recommendations and save a plan."),
      emptyLink,
    ], "card saved-state-card saved-empty-card");
    view.replaceChildren(intro, overviewGrid, emptyCard);
    return;
  }

  const openStatus = el("div", [], "saved-open-status");
  openStatus.setAttribute("role", "alert");
  openStatus.hidden = true;
  let openingPlan = false;
  const openButtons = [];

  const rows = entries.map(entry => {
    const savedDate = formatSavedDate(entry.created_at);
    const metaTiles = [
      ["Land area", value(entry.acres) + " acres", "area"],
      ["Farming season", entry.season, "season"],
      ...(entry.irrigation ? [["Irrigation", entry.irrigation, "water"]] : []),
      ...(entry.soil_type ? [["Soil type", entry.soil_type, "soil"]] : []),
      ...(savedDate ? [["Saved on", savedDate, "bookmark"]] : []),
    ].map(([label, val, icon]) => el("div", [
      el("span", [svgIcon(ICONS[icon])], "saved-meta-icon"),
      el("div", [el("span", label, "saved-meta-label"), el("strong", val)], "saved-meta-copy"),
    ], "saved-meta-tile"));

    const open = el("button", [el("span", "Open Farming Plan"), el("span", "→")], "saved-open-btn");
    open.type = "button";
    openButtons.push(open);
    open.addEventListener("click", async () => {
      if (openingPlan) return;
      openingPlan = true;
      openStatus.hidden = true;
      openStatus.replaceChildren();
      for (const b of openButtons) b.disabled = true;
      open.replaceChildren(el("span", "Opening plan…"));
      try {
        await renderPlan(await api("/api/plans/" + entry.id));
        location.hash = "results";
      } catch (error) {
        openStatus.replaceChildren(
          el("span", [svgIcon(ICONS.warning)], "saved-err-icon"),
          el("p", error.message, "small error")
        );
        openStatus.hidden = false;
      } finally {
        openingPlan = false;
        for (const b of openButtons) b.disabled = false;
        open.replaceChildren(el("span", "Open Farming Plan"), el("span", "→"));
      }
    });

    return el("article", [
      el("div", [
        el("div", [
          el("span", [svgIcon(ICONS.pin)], "saved-loc-icon"),
          el("div", [
            el("h3", entry.district),
            el("p", entry.state, "saved-state-name"),
          ], "saved-loc-copy"),
        ], "saved-loc-wrap"),
        el("span", [svgIcon(ICONS.bookmark), el("span", "Saved")], "saved-badge"),
      ], "saved-card-head"),
      el("div", metaTiles, "saved-meta-grid"),
      open,
    ], "card saved-plan-card");
  });

  view.replaceChildren(intro, overviewGrid, openStatus, el("div", rows, "saved-grid"));
}

const CROP_ENCYCLOPEDIA_META = {
  rice: {botanical: "Oryza sativa", group: "Cereal"},
  wheat: {botanical: "Triticum aestivum", group: "Cereal"},
  maize: {botanical: "Zea mays ssp. mays", group: "Cereal"},
  ragi: {botanical: "Eleusine coracana ssp. coracana", group: "Cereal"},
  jowar: {botanical: "Sorghum bicolor", group: "Cereal"},
  bajra: {botanical: "Pennisetum glaucum", group: "Cereal"},
  barley: {botanical: "Hordeum vulgare", group: "Cereal"},
  chickpea: {botanical: "Cicer arietinum", group: "Pulse"},
  pigeonpeas: {botanical: "Cajanus cajan", group: "Pulse"},
  mungbean: {botanical: "Vigna radiata", group: "Pulse"},
  blackgram: {botanical: "Vigna mungo", group: "Pulse"},
  cowpea: {botanical: "Vigna unguiculata", group: "Pulse"},
  lentil: {botanical: "Lens culinaris", group: "Pulse"},
  fieldpea: {botanical: "Pisum sativum", group: "Pulse"},
  groundnut: {botanical: "Arachis hypogaea", group: "Oilseed"},
  soybean: {botanical: "Glycine max", group: "Oilseed"},
  sunflower: {botanical: "Helianthus annuus", group: "Oilseed"},
  mustard: {botanical: "Brassica juncea", group: "Oilseed"},
  sesame: {botanical: "Sesamum indicum", group: "Oilseed"},
  castor: {botanical: "Ricinus communis", group: "Oilseed"},
  cotton: {botanical: "Gossypium hirsutum", group: "Commercial"},
  sugarcane: {botanical: "Saccharum officinarum", group: "Commercial"},
  jute: {botanical: "Corchorus capsularis", group: "Commercial"},
  tobacco: {botanical: "Nicotiana tabacum", group: "Commercial"},
  tomato: {botanical: "Lycopersicon esculentum", group: "Vegetable"},
  onion: {botanical: "Allium cepa", group: "Vegetable"},
  potato: {botanical: "Solanum tuberosum", group: "Vegetable"},
  chilli: {botanical: "Capsicum annuum", group: "Vegetable"},
  brinjal: {botanical: "Solanum melongena", group: "Vegetable"},
  mango: {botanical: "Mangifera indica", group: "Fruit"},
  banana: {botanical: "Musa sp.", group: "Fruit"},
  papaya: {botanical: "Carica papaya", group: "Fruit"},
  pomegranate: {botanical: "Punica granatum", group: "Fruit"},
  coconut: {botanical: "Cocos nucifera", group: "Plantation"},
};

function renderEncyclopediaDetail(crop, media) {
  const meta = CROP_ENCYCLOPEDIA_META[crop.crop];
  const g = crop.guide;
  const reqCards = [
    ["Growing duration", g.duration, "season"],
    ["Water requirements", g.water, "water"],
    ...(g.soil ? [["Soil & field fit", g.soil, "soil"]] : []),
  ].map(([label, text, icon]) => el("div", [
    el("div", [el("span", [svgIcon(ICONS[icon])], "enc-req-icon"), el("span", label, "enc-req-label")], "enc-req-head"),
    el("p", text, "enc-req-val"),
  ], "enc-req-card"));

  const seenUrls = new Set();
  const refItems = [];
  const addRef = (label, url) => {
    if (!url || seenUrls.has(url)) return;
    seenUrls.add(url);
    refItems.push(el("li", [source(label + " ↗", url)]));
  };
  addRef("Cultivation package reference", g.source);
  addRef("Soil reference", g.soil_source);
  for (const item of crop.watchlist) addRef(item.name + " field guide", item.source);
  if (crop.label_reference) addRef("Archived PPQS pesticide label", crop.label_reference);

  return el("article", [
    el("p", "SELECTED CROP ENTRY", "eyebrow"),
    el("div", [
      ...photo(crop.crop, crop.name, media, true),
      el("div", [
        el("div", [
          el("div", [
            el("h2", crop.name),
            ...(meta?.botanical ? [el("p", [el("em", meta.botanical)], "enc-detail-botanical")] : []),
          ]),
          ...(meta?.group ? [el("span", meta.group, "enc-group-pill")] : []),
        ], "enc-detail-head"),
        el("div", reqCards, "enc-reqs-grid"),
      ], "enc-detail-copy"),
    ], "enc-detail-overview"),
    el("div", [cropGuide(crop), protection(crop, media, true)], "enc-guides-stack"),
    ...(refItems.length ? [el("section", [
      el("h3", "Agricultural references"),
      el("ul", refItems, "enc-ref-list"),
    ], "enc-references-box")] : []),
  ], "card enc-detail-panel");
}

async function cropPage(view, isCurrent = () => true) {
  const [crops,media]=await Promise.all([api("/api/crops"),credits]);
  if (!isCurrent()) return;
  const guideCount = crops.filter(c => c.guide).length;
  const threatCount = crops.reduce((total, c) => total + (c.watchlist?.length || 0), 0);

  const intro = el("header", [
    el("p", "FIELDWISE / EXPLORE", "eyebrow"),
    el("h1", "Know what you grow."),
    el("p", "Explore cultivation practices, growing requirements and crop protection.", "enc-subtitle"),
  ], "page-title enc-intro");

  const overviewStrip = el("div", [
    el("article", [
      el("span", [svgIcon(ICONS.sprout)], "enc-stat-icon"),
      el("div", [el("strong", String(crops.length)), el("span", "Supported crops", "enc-stat-title"), el("p", "Cultivated crops from the Fieldwise library.", "small")]),
    ], "card enc-stat-card enc-stat-crops"),
    el("article", [
      el("span", [svgIcon(ICONS.area)], "enc-stat-icon"),
      el("div", [el("strong", guideCount + " guides"), el("span", "Cultivation guides", "enc-stat-title"), el("p", "Land preparation, seed rates, sowing, irrigation and harvest.", "small")]),
    ], "card enc-stat-card enc-stat-guides"),
    el("article", [
      el("span", [svgIcon(ICONS.shield)], "enc-stat-icon"),
      el("div", [el("strong", threatCount + " watchlists"), el("span", "Crop protection", "enc-stat-title"), el("p", "Pest and disease symptoms, field monitoring and safety guidance.", "small")]),
    ], "card enc-stat-card enc-stat-protection"),
  ], "enc-overview-strip");

  if (!crops.length) {
    view.replaceChildren(intro, overviewStrip, el("p", "No crop information is currently available.", "empty-state"));
    return;
  }

  let selectedKey = crops[0].crop;
  const detailHost = el("div", [], "enc-detail-host");
  detailHost.id = "selected-crop-encyclopedia";
  const cardRefs = new Map();

  const selectCrop = (cropKey, userTriggered=false) => {
    selectedKey = cropKey;
    for (const [key, ref] of cardRefs) {
      const active = key === selectedKey;
      ref.card.classList.toggle("is-selected", active);
      ref.btn.setAttribute("aria-pressed", active ? "true" : "false");
      ref.btn.textContent = active ? "Exploring crop ✓" : "Explore Crop →";
    }
    const chosen = crops.find(c => c.crop === selectedKey);
    if (chosen) detailHost.replaceChildren(renderEncyclopediaDetail(chosen, media));
    if (userTriggered) {
      const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
      detailHost.scrollIntoView({behavior: reduced ? "auto" : "smooth", block: "start"});
    }
  };

  const gallery = el("div", crops.map(crop => {
    const meta = CROP_ENCYCLOPEDIA_META[crop.crop];
    const btn = el("button", "Explore Crop →", "enc-explore-btn");
    btn.type = "button";
    btn.setAttribute("aria-pressed", "false");
    btn.addEventListener("click", () => selectCrop(crop.crop, true));

    const card = el("article", [
      ...photo(crop.crop, crop.name, media, true),
      el("div", [
        el("div", [
          el("div", [
            el("h3", crop.name),
            ...(meta?.botanical ? [el("p", [el("em", meta.botanical)], "enc-botanical")] : []),
          ]),
          ...(meta?.group ? [el("span", meta.group, "enc-group-pill")] : []),
        ], "enc-card-head"),
        el("dl", [
          el("div", [el("dt", "Duration"), el("dd", crop.guide.duration)], "enc-card-stat"),
          el("div", [el("dt", "Water"), el("dd", crop.guide.water)], "enc-card-stat"),
        ], "enc-card-stats"),
        btn,
      ], "enc-card-body"),
    ], "card enc-card");
    card.dataset.crop = crop.crop;
    cardRefs.set(crop.crop, {card, btn});
    return card;
  }), "enc-gallery");

  selectCrop(selectedKey, false);
  view.replaceChildren(intro, overviewStrip, gallery, detailHost);
}

function marketPage(view) {
  const pin = el("input");
  Object.assign(pin, {
    id: "market-pin",
    inputMode: "numeric",
    maxLength: 6,
    pattern: "[1-9][0-9]{5}",
    placeholder: "e.g. 560001",
    autocomplete: "postal-code",
    required: true,
    value: plan?.farm.pin || "",
  });
  pin.setAttribute("aria-describedby", "market-loc-status");
  const district = el("select");
  district.id = "market-district";
  const choice = el("label", ["District", district], "mkt-district-field");
  choice.hidden = true;
  let resolved = "";

  const submitBtn = el("button", [el("span", "Find market prices"), el("span", "→")], "mkt-search-btn");
  submitBtn.type = "submit";

  const statusIcon = el("span", [svgIcon(ICONS.pin)], "mkt-loc-icon");
  const statusText = el("p", pin.value
    ? "PIN " + pin.value + " pre-filled from your plan. Click Find market prices to inspect quotes."
    : "Enter a 6-digit Indian PIN code to look up your district and available quotes.", "small");
  statusText.id = "market-loc-status";
  statusText.setAttribute("role", "status");
  const locPanel = el("div", [statusIcon, statusText], "mkt-location-panel");
  locPanel.dataset.state = "idle";

  const pinField = el("label", ["Indian PIN code", pin], "mkt-pin-field");
  const searchRow = el("div", [pinField, choice, submitBtn], "mkt-search-row");
  const marketForm = el("form", [searchRow, locPanel], "card mkt-search-card");
  const results = el("section", [], "mkt-results-region");

  const setSearchState = (state, message, iconName="pin") => {
    locPanel.dataset.state = state;
    statusIcon.replaceChildren(svgIcon(ICONS[iconName] || ICONS.pin));
    statusText.textContent = message;
    statusText.classList.toggle("error", state === "error");
  };

  const renderIdle = () => {
    results.replaceChildren(el("div", [
      el("span", [svgIcon(ICONS.chart)], "mkt-empty-icon"),
      el("h2", "Search archived mandi quotes"),
      note("Enter a 6-digit Indian PIN code above to inspect available district and state commodity quotes."),
    ], "card mkt-state-card"));
  };

  pin.addEventListener("input", () => {
    resolved = "";
    choice.hidden = true;
    district.replaceChildren();
    setSearchState("idle", "Enter a 6-digit Indian PIN code to look up your district and available quotes.");
    renderIdle();
  });

  district.addEventListener("change", () => {
    const place = district.options[district.selectedIndex]?.text;
    if (resolved && place) {
      setSearchState("multi", place + " selected (PIN " + resolved + "). Click Find market prices to load quotes.");
    }
  });

  const buildBadges = q => {
    const old = quoteIsOld(q);
    return el("div", [
      el("span", q.scope + " quote", "mkt-badge " + (q.scope === "District" ? "is-district" : "is-state")),
      el("span", q.verified ? "Verified unit" : "Unit unverified", "mkt-badge " + (q.verified ? "is-verified" : "is-warn")),
      el("span", old ? "Older than 30 days" : "Within 30 days", "mkt-badge " + (old ? "is-warn" : "is-fresh")),
    ], "mkt-badge-row");
  };

  const renderQuotes = (rows, placeName, selectedPin) => {
    const available = rows.filter(r => r.market);
    const availableCount = available.length;
    const districtCount = available.filter(r => r.market.scope === "District").length;
    const stateCount = available.filter(r => r.market.scope === "State").length;
    const olderCount = available.filter(r => quoteIsOld(r.market)).length;
    const verifiedCount = available.filter(r => r.market.verified).length;
    const unverifiedCount = availableCount - verifiedCount;
    const missingCount = rows.length - availableCount;

    const overviewCards = [
      {label: "Available crop quotes", val: String(availableCount), sub: "of " + rows.length + " supported crops", cls: "mkt-kpi-available", icon: "chart"},
      {label: "District-level quotes", val: String(districtCount), sub: "Local APMC markets", cls: "mkt-kpi-district", icon: "pin"},
      {label: "State-level quotes", val: String(stateCount), sub: "Statewide fallback", cls: "mkt-kpi-state", icon: "area"},
      {label: "Quotes older than 30 days", val: String(olderCount), sub: "Archived historical records", cls: "mkt-kpi-older", icon: "warning"},
    ].map(k => el("article", [
      el("div", [el("span", k.label, "mkt-kpi-label"), el("span", [svgIcon(ICONS[k.icon])], "mkt-kpi-icon")], "mkt-kpi-top"),
      el("strong", k.val),
      el("span", k.sub, "mkt-kpi-sub"),
    ], "card mkt-kpi-card " + k.cls));

    const overviewStrip = el("div", overviewCards, "mkt-overview-grid");

    const qualityNotes = [];
    if (!availableCount) {
      qualityNotes.push("No district or state archive quotes matched this location across the " + rows.length + " crops.");
    } else {
      if (verifiedCount === 0) {
        qualityNotes.push("All " + availableCount + " returned quotes lack a verified reporting unit; reported amounts are shown without ₹/quintal confirmation.");
      } else if (unverifiedCount > 0) {
        qualityNotes.push(verifiedCount + " quote(s) report confirmed ₹/quintal units; " + unverifiedCount + " quote(s) have unverified reporting units.");
      } else {
        qualityNotes.push("All " + verifiedCount + " returned quotes report verified ₹/quintal units.");
      }
      if (olderCount === availableCount) {
        qualityNotes.push("All " + availableCount + " quotes are archived records older than 30 days — confirm current prices locally before selling.");
      } else if (olderCount > 0) {
        qualityNotes.push(olderCount + " of " + availableCount + " quotes are older than 30 days (archived evidence, not live prices).");
      } else {
        qualityNotes.push("All " + availableCount + " archived quotes are dated within 30 days; verify prevailing mandi rates locally.");
      }
      if (missingCount > 0) {
        qualityNotes.push(missingCount + " crop(s) had no matching district or state quote.");
      }
    }

    const hasWarnings = availableCount === 0 || unverifiedCount > 0 || olderCount > 0 || missingCount > 0;
    const qualityCard = el("section", [
      el("div", [
        el("span", [svgIcon(ICONS[hasWarnings ? "warning" : "info"])], "mkt-quality-icon"),
        el("div", [
          el("h3", "Market data quality & scope"),
          el("ul", qualityNotes.map(t => el("li", t)), "mkt-quality-list"),
        ]),
      ], "mkt-quality-inner"),
    ], "card mkt-quality-card" + (hasWarnings ? " is-warn" : ""));

    if (!availableCount) {
      results.replaceChildren(
        overviewStrip,
        qualityCard,
        el("section", [
          el("span", [svgIcon(ICONS.info)], "mkt-empty-icon"),
          el("h2", "No available market quotes"),
          note("No matching local district or state archive quotes were found for " + placeName + " (PIN " + selectedPin + ")."),
        ], "card mkt-state-card")
      );
      return;
    }

    const tableRows = rows.map(row => {
      const q = row.market;
      if (!q) {
        return [
          [el("strong", row.name, "mkt-crop-name")],
          [el("span", "Insufficient data", "mkt-price-unavail")],
          [el("span", "No matching local or state quote", "small")],
          ["—"],
          [el("span", "Missing quote", "mkt-badge is-muted")],
        ];
      }
      const priceNode = q.verified
        ? [el("strong", currency(q.price), "mkt-price-val"), el("span", " /quintal", "mkt-price-unit")]
        : [el("strong", value(q.price), "mkt-price-val"), el("span", " " + (q.unit || "reported · unit unverified"), "mkt-price-unit is-unverified")];
      const marketCell = [
        el("strong", q.market, "mkt-market-name"),
        el("span", q.scope + " scope", "mkt-market-scope"),
      ];
      const commodityCell = [
        el("span", q.commodity, "mkt-commodity-name"),
        el("span", [q.variety, q.grade].filter(Boolean).join(" · "), "mkt-commodity-meta"),
      ];
      const statusCell = [
        el("span", date(q.date), "mkt-quote-date"),
        buildBadges(q),
        ...(q.source ? [el("p", [source("Official market report ↗", q.source)], "small mkt-source-link")] : []),
      ];
      return [
        [el("strong", row.name, "mkt-crop-name")],
        priceNode,
        marketCell,
        commodityCell,
        statusCell,
      ];
    });

    const desktopTable = table(
      ["Crop", "Reported price", "Market & scope", "Commodity / variety / grade", "Quote date & status"],
      tableRows
    );
    desktopTable.classList.add("mkt-desktop-table");

    const mobileCards = el("div", rows.map(row => {
      const q = row.market;
      if (!q) {
        return el("article", [
          el("div", [el("h3", row.name), el("span", "Insufficient data", "mkt-badge is-muted")], "mkt-mcard-head"),
          note("No matching local district or state quote."),
        ], "mkt-mobile-card is-empty");
      }
      return el("article", [
        el("div", [
          el("h3", row.name),
          el("div", q.verified
            ? [el("strong", currency(q.price), "mkt-price-val"), el("span", "/quintal", "mkt-price-unit")]
            : [el("strong", value(q.price), "mkt-price-val"), el("span", q.unit || "unit unverified", "mkt-price-unit is-unverified")], "mkt-mcard-price"),
        ], "mkt-mcard-head"),
        el("dl", [
          el("div", [el("dt", "Market"), el("dd", q.market + " (" + q.scope + ")")], "mkt-mcard-row"),
          el("div", [el("dt", "Commodity"), el("dd", [q.commodity, q.variety, q.grade].filter(Boolean).join(" · "))], "mkt-mcard-row"),
          el("div", [el("dt", "Quote date"), el("dd", date(q.date))], "mkt-mcard-row"),
        ], "mkt-mcard-meta"),
        buildBadges(q),
        ...(q.source ? [el("p", [source("Official market report ↗", q.source)], "small mkt-source-link")] : []),
      ], "mkt-mobile-card");
    }), "mkt-mobile-list");

    const tableSection = el("section", [
      el("div", [
        el("div", [
          el("p", "ARCHIVE EVIDENCE · " + placeName.toUpperCase(), "eyebrow"),
          el("h2", "Available commodity quotes"),
        ]),
        note("Check quote dates and reporting units before using a price. Archived figures are not live mandi rates."),
      ], "mkt-table-head"),
      desktopTable,
      mobileCards,
    ], "card mkt-table-card");

    results.replaceChildren(overviewStrip, qualityCard, tableSection);
  };

  marketForm.addEventListener("submit", async event => {
    event.preventDefault();
    if (submitBtn.disabled) return;
    submitBtn.disabled = true;
    const selected = pin.value.trim();
    let stage = "pin";
    setSearchState("loading", "Looking up PIN " + selected + "…");
    results.replaceChildren(el("div", [el("p", "Loading archived market quotes…", "small")], "card mkt-state-card"));
    try {
      if (resolved !== selected) {
        const districts = (await api("/api/pins/" + selected)).locations;
        if (pin.value.trim() !== selected) return;
        district.replaceChildren(...districts.map((p, i) => new Option(p.district + ", " + p.state, i)));
        choice.hidden = districts.length === 1;
        resolved = selected;
        if (!choice.hidden) {
          setSearchState("multi", districts.length + " districts serve PIN " + selected + ". Choose your district and search again.");
          results.replaceChildren(el("div", [
            el("span", [svgIcon(ICONS.pin)], "mkt-empty-icon"),
            el("h2", "Select your district"),
            note("PIN " + selected + " covers multiple districts. Choose yours in the dropdown above and click Find market prices."),
          ], "card mkt-state-card"));
          district.focus();
          return;
        }
      }
      stage = "market";
      const placeName = district.options[district.selectedIndex]?.text || ("PIN " + selected);
      setSearchState("loading", "Fetching archived quotes for " + placeName + "…");
      const rows = await api("/api/market/" + selected + "?location_index=" + district.value);
      if (pin.value.trim() !== selected) return;
      setSearchState("resolved", placeName + " · PIN " + selected);
      renderQuotes(rows, placeName, selected);
    } catch (error) {
      if (pin.value.trim() !== selected) return;
      if (stage === "pin") {
        setSearchState("error", error.message, "warning");
        renderIdle();
      } else {
        const placeName = district.options[district.selectedIndex]?.text || ("PIN " + selected);
        setSearchState("error", "Could not load quotes for " + placeName + ".", "warning");
        const retryBtn = el("button", "Try again", "secondary");
        retryBtn.type = "button";
        retryBtn.addEventListener("click", () => marketForm.requestSubmit());
        results.replaceChildren(el("div", [
          el("span", [svgIcon(ICONS.warning)], "mkt-empty-icon is-error"),
          el("h2", "Could not load market quotes"),
          el("p", error.message, "small error"),
          retryBtn,
        ], "card mkt-state-card is-error"));
      }
    } finally {
      submitBtn.disabled = false;
    }
  });

  renderIdle();
  const intro = el("header", [
    el("p", "FIELDWISE / MARKET INTELLIGENCE", "eyebrow"),
    el("h1", "Know your market."),
    el("p", "Explore agricultural market quotes and make informed selling decisions.", "mkt-subtitle"),
  ], "page-title mkt-intro");
  view.replaceChildren(intro, marketForm, results);
}

let activeRouteSeq = 0;
async function route() {
  const seq = ++activeRouteSeq;
  const isCurrent = () => seq === activeRouteSeq;
  const requested=location.hash.slice(1);
  const pages=["dashboard","plan","results","saved","crops","market"];
  const key=pages.includes(requested) && (requested!=="results" || plan) ? requested : "dashboard";
  for(const page of document.querySelectorAll(".page")) page.hidden=page.id!==key;
  for(const link of document.querySelectorAll(".navigation a")){
    if(link.hash==="#"+(key==="results"?"plan":key))link.setAttribute("aria-current","page");
    else link.removeAttribute("aria-current");
  }
  const view=document.getElementById(key);
  window.scrollTo(0,0);
  if(key==="saved"||key==="crops")view.replaceChildren(el("p","Loading…","empty-state"));
  try{
    if(key==="saved")await savedPage(view, isCurrent);
    if(key==="crops")await cropPage(view, isCurrent);
    if(key==="market")marketPage(view);
  }catch(error){
    if(isCurrent())view.replaceChildren(note(error.message));
  }
  if(key==="results"&&isCurrent())view.querySelector("h1")?.focus();
}
window.addEventListener("hashchange",route);
route();
