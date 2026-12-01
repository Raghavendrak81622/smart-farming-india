const form = document.querySelector("#farm");
const output = document.querySelector("#results");
const status = document.querySelector("#request-status");
const pinStatus = document.querySelector("#pin-status");
const districtChoice = document.querySelector("#place-choice");
const districtSelect = form.elements.location_index;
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
function disclosure(title, content) {
  return el("details",[el("summary",title),...content],"details");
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
form.elements.pin.addEventListener("input",()=>{
  districtChoice.hidden = true;
  resolvedPin = "";
  pinStatus.textContent = "";
});
form.elements.pin.addEventListener("change",()=>{
  if (form.elements.pin.validity.valid) lookup(form.elements.pin.value).catch(()=>{});
});
async function lookup(pin) {
  if (resolvedPin === pin) return;
  pinStatus.classList.remove("error");
  pinStatus.textContent = "Finding your district…";
  try {
    const result = await api("/api/pins/"+pin);
    if (form.elements.pin.value !== pin) return;
    districtSelect.replaceChildren(...result.locations.map((place,index)=>new Option(place.district+", "+place.state,index)));
    districtChoice.hidden = result.locations.length < 2;
    pinStatus.textContent = result.locations.length > 1 ? "This PIN serves more than one district." : districtSelect.options[0].text;
    resolvedPin = pin;
  } catch (error) {
    if (form.elements.pin.value === pin) {
      pinStatus.textContent = error.message;
      pinStatus.classList.add("error");
    }
    throw error;
  }
}


const costNames = {land:"Land preparation",seed:"Seed",fertilizer:"Fertilizer",protection:"Crop protection",irrigation:"Irrigation",
  labour:"Labour",machinery:"Machinery",harvest:"Harvesting",transport:"Transport",other:"Other expenses"};
const scenarioNames = {conservative:"Conservative",average:"Average",optimistic:"Optimistic"};
const credits = fetch("/assets/photos/credits.json").then(r=>r.ok?r.json():{}).catch(()=>({}));
const currency = amount => amount == null ? "Insufficient data" : money.format(amount);
let plan;
let budgets = {};

function table(headers, rows) {
  return el("div",[el("table",[
    el("thead",[el("tr",headers.map(name=>el("th",name)))]),
    el("tbody",rows.map(row=>el("tr",row.map((v,index)=>el(index===0?"th":"td",v)))))
  ])],"table-wrap");
}
function photo(key, alt, media, crop=false) {
  if (!media[key]) return [];
  const image = el("img");
  Object.assign(image,{src:"/assets/photos/"+key+".webp",alt,loading:"lazy",width:crop?260:160,height:crop?164:116});
  return [el("figure",[image,el("figcaption",[source(media[key].author,media[key].source)," · ",
    ...(media[key].license_url ? [source(media[key].license,media[key].license_url)] : [media[key].license])," · resized"])],crop?"crop-photo":"threat-photo")];
}
function description(name, words) {
  return el("p",[el("strong",name+" "),words],"small");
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
  return reasons.filter(reason=>{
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
  return disclosure("Cultivation guide",[
    note(g.scope || "Reference methods and varieties. Confirm the package for your district and planting system before buying inputs."),
    ...(calendar ? [description("State reference sowing window",calendar.sowing),
      description("State reference harvesting window",calendar.harvest),
      el("p",[source("ICAR crop calendar",calendar.source)],"small")] : []),
    description("Land preparation",g.land),description("Seed per acre",g.seed),
    description("Sowing and spacing",g.sow),
    description("Fertilizer","Use your Soil Health Card and the local variety package to set fertilizer quantities. The screening result does not prescribe rates."),
    description("Irrigation",irrigation),description("Duration",g.duration),
    description("Harvest",g.harvest),
    el("p",[source("Cultivation reference",g.source),...(g.soil_source?[" · ",source("Soil reference",g.soil_source)]:[])],"small")
  ]);
}
function protection(crop,media) {
  return disclosure("Pest and disease protection",[
    note(crop.threat_evidence),
    ...crop.watchlist.map(item=>el("div",[
      el("h4",item.name+" · "+item.kind),...photo(item.image,item.name,media),
      description("Symptoms",item.signs),description("Stage",item.stage),description("Conditions",item.conditions),
      description("Monitoring",item.monitoring),description("Prevention and management",item.ipm),
      el("p",[source("Field guide",item.source)],"small")
    ],"threat")),
    el("h4","Pesticide guidance"),
    note(crop.safety),...(crop.label_reference?[el("p",[source("Archived PPQS label for discussion with your adviser",crop.label_reference)],"small")]:[]),
  ]);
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
function comparison(plan, target) {
  const rows = plan.crops.map(crop=>{
    const budget = budgets[crop.crop] || {};
    return [crop,budget,estimate(crop,budget)];
  });
  const metric = (name, getter) => [name,...rows.map(([c,b,e])=>getter(c,b,e))];
  target.replaceChildren(el("h2","Compare crops"),table(["Measure",...plan.crops.map(c=>c.name)],[
    metric("Suitability",c=>c.suitability.category),
    metric("Crop duration",c=>c.guide.duration),
    metric("Water needs",c=>c.guide.water),
    metric("Average harvest",c=>c.yield.scenarios.average.quintals == null ? "Insufficient data" : value(c.yield.scenarios.average.quintals)+" q"),
    metric("Seed cost",(_,b)=>currency(b.items?.seed)),
    metric("Cultivation cost",(_,__,e)=>currency(e.cost)),
    metric("Average revenue",(_,__,e)=>currency(e.scenarios[1].revenue)),
    metric("Average profit",(_,__,e)=>currency(e.scenarios[1].profit)),
    metric("Main risks",c=>{
      const checks = c.suitability.checks;
      if (["Review","Conflict","Unknown"].includes(checks?.water?.status)) return "Water supply";
      if (["Review","Conflict"].includes(checks?.ph?.status)) return "Soil pH";
      if (["Review","Conflict"].includes(checks?.soil_type?.status)) return "Soil and drainage";
      return c.watchlist[0]?.name || "None listed";
    }),
  ]));
}
function finances(crop, refreshComparison) {
  const budget = budgets[crop.crop] ||= {items:{},use_items:false};
  const breakdown = el("p");
  const figures = el("div");
  const repaint = ()=>{
    const e = estimate(crop,budget);
    breakdown.textContent = (e.subtotal == null ? "No itemised costs entered." : "Subtotal of entered items: "+currency(e.subtotal))+
      " Total used: "+currency(e.cost)+".";
    figures.replaceChildren(table(["Scenario","Yield (q/acre)","Harvest (q)","Expenses","Revenue","Net profit"],
      e.scenarios.map(row=>[scenarioNames[row.key],value(row.quintals_per_acre),value(row.quintals),currency(e.cost),currency(row.revenue),currency(row.profit)])));
    refreshComparison();
  };
  const parts = [el("h3","Harvest, expenses and returns"),
    note(crop.yield.scope+" records · "+crop.yield.years.join(", ")+" · "+crop.yield.basis),
    ...(crop.yield.limitation ? [note(crop.yield.limitation)] : []),
    note("Scenarios use the lowest, average and highest observed annual yields. Price and expenses are held constant across all three."),
    note(marketText(crop.market)),
    ...(crop.market?.source ? [el("p",[source("Official market report",crop.market.source)],"small")] : [])];
  const harvest = crop.yield.scenarios;
  const chart = el("div",Object.entries(harvest).filter(([,row])=>row.quintals!=null).map(([key,row])=>{
    const meter = el("meter");
    Object.assign(meter,{min:0,max:harvest.optimistic.quintals,value:row.quintals});
    meter.setAttribute("aria-label",scenarioNames[key]+" estimated harvest");
    return el("div",[el("span",scenarioNames[key]),meter,el("strong",value(row.quintals)+" q")]);
  }),"harvest-bars");
  parts.push(chart);
  if (crop.price_calculation_available) {
    const priceHint = estimate(crop,budget).defaultPrice;
    parts.push(el("div",[
      amountField("Selling price (₹/quintal)",budget.price,1e6,v=>{budget.price=v;repaint()},priceHint==null?"Enter local price":value(priceHint)),
      amountField("Total costs for your land (₹)",budget.total,1e9,v=>{budget.total=v;repaint()},"Optional override")
    ],"fields two finance-fields"));
    if (priceHint == null) parts.push(note("Enter a confirmed selling price. Unverified or older quotes are excluded from calculations."));
  } else parts.push(note("Insufficient data for revenue. A verified harvest quantity and matching sale product are needed."));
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

async function renderPlan(next) {
  plan = next;
  budgets = structuredClone(next.budgets);
  const media = await credits;
  const farm = next.farm;
  const summary = el("h1","Your farming plan");
  summary.tabIndex=-1;
  const saveStatus=note("");
  saveStatus.setAttribute("role","status");
  const save = el("button","Save plan");
  save.disabled = !next.crops.length;
  save.addEventListener("click",async ()=>{
    save.disabled=true;
    try {await api("/api/plans",{id:next.id,budgets});saveStatus.textContent="Saved on this device."}
    catch(error){saveStatus.textContent=error.message}
    finally{save.disabled=false}
  });
  const compare = el("section",[],"card");
  const refresh = ()=>comparison(next,compare);
  const sections = [el("header",[summary],"page-title"),
    el("section",[el("h2",next.location.district+", "+next.location.state),
      note(next.season+" · "+value(next.acres)+" acres · "+farm.irrigation+" · PIN "+farm.pin),
      note("Soil "+farm.soil_type.toLowerCase()+" · pH "+value(farm.ph)+" · "+["n","p","k"].map(key=>{
        const unit=farm.nutrient_units ? farm.nutrient_units[key] : farm.nutrient_unit==="kg_ha" ? "kg/ha" : null;
        return key.toUpperCase()+" "+value(farm[key])+(unit && unit!=="other" ? " "+unit : " (unit unknown)");
      }).join(" · ")),
      ...soilAnalysis(next),save,saveStatus],"card farm-summary")];
  if (!next.crops.length) sections.push(el("section",[el("h2","Crop recommendations"),note("No supported crops passed the available field checks. Review soil, water access and the local crop package with your KVK.")],"card"));
  else {
    sections.push(el("header",[el("h2","Recommended crops")]));
    for (const crop of next.crops) {
      const s=crop.suitability;
      const alerts = cropAlerts(crop);
      sections.push(el("article",[
        el("div",[...photo(crop.crop,crop.name,media,true),el("div",[
          el("div",[el("h2",crop.name),el("span",s.category+" suitability","tag "+s.category.toLowerCase())],"summary"),
          ...cropReasons(crop).map(note),
          description("Soil",s.soil),description("Season",s.season),
          description("Water",crop.guide.water),description("Duration",crop.guide.duration),
          ...(alerts.length ? [el("div",[el("h3","Before planting"),el("ul",alerts.map(words=>el("li",words)))],"crop-alerts")] : [])
        ])],"crop-overview"),
        cropGuide(crop),protection(crop,media),finances(crop,refresh)
      ],"card"));
    }
    sections.push(compare);
  }
  output.replaceChildren(...sections);
}

const upload = document.querySelector("#soil-upload");
const soilStatus = document.querySelector("#soil-status");
const soilReview = document.querySelector("#soil-review");
const compareButton = document.querySelector("#compare-crops");
const optionalSoil = document.querySelector("#optional-soil");
const microSoil = document.querySelector("#micro-soil");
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

function syncSoilForm() {
  const reviewing = soilPreview !== null;
  compareButton.disabled = importingSoil || reviewing || submittingPlan;
  upload.disabled = submittingPlan;
  for (const {field,unit} of soilControls.values()) {
    field.readOnly = reviewing;
    if (unit) unit.disabled = reviewing;
  }
}

function reportFeedback(message, isError=false) {
  soilStatus.textContent = message;
  soilStatus.classList.toggle("error",isError);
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

function reviewSoilReport(readings) {
  const heading = el("h3","Review extracted soil data");
  heading.id = "soil-review-title";
  const rows = [];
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
    for (const {key,field,unit,exclude} of rows) {
      const control = soilControls.get(key);
      control.field.value = field.value;
      if (control.unit) control.unit.value = field.value ? unit.value : "";
      excludedNutrients.delete(key);
      if (exclude?.checked && field.value) excludedNutrients.add(key);
    }
    closeSoilReview(false);
    syncSoilForm();
    reportFeedback("Soil data confirmed. Complete the remaining farm details before comparing crops.");
    upload.focus();
  });
  cancel.addEventListener("click",()=>{
    closeSoilReview(true);
    upload.value = "";
    syncSoilForm();
    reportFeedback("Enter the soil readings manually.");
    soilControls.get("ph").field.focus();
  });
  soilReview.replaceChildren(heading,note("Check the readings and units against your report before confirming."),
    ...rows.map(entry=>entry.row),el("div",[confirm,cancel],"soil-actions"),reviewStatus);
  soilReview.hidden = false;
  const extracted = rows.filter(({field})=>field.value !== "").length;
  const missing = soilFields.length - extracted;
  reportFeedback(`Extracted ${extracted} of ${soilFields.length} soil readings. ${missing} could not be filled in. Review the values and units below.`);
}

async function handleSoilUpload() {
  const file = upload.files[0];
  if (!file) return;
  const current = ++reportVersion;
  closeSoilReview(true);
  importingSoil = true;
  syncSoilForm();
  reportFeedback("Reading the soil report…");
  try {
    if (file.size > 8*1024*1024) throw Error("The report exceeds the 8 MB upload limit.");
    const {readings} = await api("/api/soil-report",file);
    if (current !== reportVersion) return;
    if (!readings || !soilFields.some(([key])=>readings[key] && typeof readings[key] === "object")) {
      throw Error("The app received an unreadable extraction result. Restart Fieldwise and try again.");
    }
    reviewSoilReport(readings);
  } catch (error) {
    if (current !== reportVersion) return;
    reportFeedback(error.message,true);
    upload.value = "";
  } finally {
    if (current === reportVersion) {
      importingSoil = false;
      syncSoilForm();
    }
  }
}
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
      districtSelect.focus();status.textContent="Choose your district, then compare crops.";return;
    }
    const values=Object.fromEntries(new FormData(form));
    for(const name of ["acres","ph","location_index"]) values[name]=Number(values[name]);
    values.available_water_mm = values.available_water_mm === "" ? null : Number(values.available_water_mm);
    for(const name of coreNutrients) {
      values[name] = values[name] === "" ? null : Number(values[name]);
      const {unit} = soilControls.get(name);
      if (values[name] !== null && !unit.value) {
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

async function savedPage(view) {
  const entries = await api("/api/plans");
  const rows=entries.map(entry=>{
    const open=el("button","Open "+entry.district+" plan");
    open.addEventListener("click",async ()=>{
      open.disabled=true;
      try{await renderPlan(await api("/api/plans/"+entry.id));location.hash="results"}
      catch(error){view.append(note(error.message))}
      finally{open.disabled=false}
    });
    return el("article",[el("h2",entry.district+", "+entry.state),note(entry.season+" · "+value(entry.acres)+" acres"),open],"card");
  });
  view.replaceChildren(el("h1","My Farm Plans"),...rows);
  if(!rows.length)view.append(note("You have no saved plans yet."));
}
async function cropPage(view) {
  const [crops,media]=await Promise.all([api("/api/crops"),credits]);
  view.replaceChildren(el("h1","Crop Information"),...crops.map(crop=>el("article",[
    el("div",[...photo(crop.crop,crop.name,media,true),el("div",[el("h2",crop.name),
      description("Duration",crop.guide.duration),description("Water",crop.guide.water)])],"crop-overview"),
    cropGuide(crop),protection(crop,media)
  ],"card")));
}
function marketPage(view) {
  const pin=el("input");
  Object.assign(pin,{inputMode:"numeric",maxLength:6,pattern:"[1-9][0-9]{5}",required:true,value:plan?.farm.pin||""});
  const district=el("select");
  const choice=el("label",["District",district]);
  choice.hidden=true;
  let resolved="";
  const marketForm=el("form",[el("label",["Indian PIN code",pin]),choice,el("button","Find market prices")],"card stack");
  const results=el("section",[],"card");
  marketForm.addEventListener("submit",async event=>{
    event.preventDefault();
    const button=marketForm.querySelector("button");
    button.disabled=true;
    try{
      const selected=pin.value;
      if(resolved!==selected){
        const districts=(await api("/api/pins/"+selected)).locations;
        district.replaceChildren(...districts.map((p,i)=>new Option(p.district+", "+p.state,i)));
        choice.hidden=districts.length===1;
        resolved=selected;
        if(!choice.hidden){results.replaceChildren(note("Choose the district that serves your farm."));return}
      }
      const rows=await api("/api/market/"+selected+"?location_index="+district.value);
      results.replaceChildren(el("h2","Available quotes"),table(["Crop","Market quote"],rows.map(row=>[row.name,marketText(row.market)])));
    }catch(error){results.replaceChildren(note(error.message))}
    finally{button.disabled=false}
  });
  view.replaceChildren(el("h1","Market Prices"),marketForm,results);
}

async function route() {
  const requested=location.hash.slice(1);
  const pages=["dashboard","plan","results","saved","crops","market"];
  const key=pages.includes(requested) && (requested!=="results" || plan) ? requested : "dashboard";
  for(const page of document.querySelectorAll(".page")) page.hidden=page.id!==key;
  for(const link of document.querySelectorAll(".navigation a")){
    if(link.hash==="#"+(key==="results"?"plan":key))link.setAttribute("aria-current","page");
    else link.removeAttribute("aria-current");
  }
  const view=document.getElementById(key);
  try{
    if(key==="saved")await savedPage(view);
    if(key==="crops")await cropPage(view);
    if(key==="market")marketPage(view);
  }catch(error){view.replaceChildren(note(error.message))}
  if(key==="results")view.querySelector("h1")?.focus();
}
window.addEventListener("hashchange",route);
route();
