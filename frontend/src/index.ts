interface Reading {
  entity_id: string;
  state: string;
  attributes: Record<string, string>;
}
interface Hass {
  states: Record<string, Reading>;
  language: string;
  entities?: Record<string, {device_id?: string}>;
}
interface Config { entity: string; name?: string; rain?: string; rain24?: string; }
const tag = "river-monitor-card";
const metrics = ["temperature","depth","average","difference","relative","flow","level"];
const extra = ["danger","level_mean","level_delta","flow_mean","temp_mean","height","datum",
  ...[1,6,24].flatMap(h=>["level_change_"+h+"h","flow_change_"+h+"h"])];
const labels = {
  fr: ["Température","Profondeur","Moyenne","Écart","Relatif","Débit","Niveau","Profondeur estimée","Estimation locale, sans seuil d’alerte."],
  it: ["Temperatura","Profondità","Media","Scarto","Relativo","Portata","Livello","Profondità stimata","Stima locale, senza soglia di allerta."],
  de: ["Temperatur","Tiefe","Langzeitmittel","Abweichung","Relativ","Abfluss","Pegel","Modellierte Tiefe","Lokale Schätzung, keine Warnschwelle."],
  en: ["Temperature","Depth","Long-term mean","Difference","Relative","Discharge","Level","Modelled depth","Local estimate, not an alert threshold."]
};
function stations(hass: Hass) {
  const groups = new Map<string, Reading>();
  const priority = ["level","depth","flow","temperature"];
  for (const state of Object.values(hass.states)) {
    const {river_monitor_id:id,river_metric:key} = state.attributes;
    if (!id || !priority.includes(key)) continue;
    const prev = groups.get(id);
    if (!prev || priority.indexOf(key) < priority.indexOf(prev.attributes.river_metric)) groups.set(id,state);
  }
  return [...groups.values()];
}

type Graph = HTMLElement & {hass: Hass};
type Helpers = {createCardElement: (config:object)=>Graph};
const host = window as unknown as {
  loadCardHelpers:()=>Promise<Helpers>; customCards?:object[]; customStrategies?:object[]
};

function chartOptions(title:string, ids:string[], days:number, period:string, stats:string[], apex:boolean, rain=false):object[] {
  if (!apex) {
    if (rain) return [
      ...chartOptions(title,[ids[0]],days,period,["change"],false),
      ...chartOptions("m³/s",[ids[1]],days,period,["mean"],false)
    ];
    return [{type:"statistics-graph",title,entities:ids,days_to_show:days,period,
      stat_types:stats,chart_type:stats.includes("change")?"bar":"line"}];
  }
  return [{type:"custom:apexcharts-card",header:{show:true,title},graph_span:days===1?"24h":days+"d",
    ...(period==="day"?{span:{end:"day",offset:"-1d"}}:{}),
    ...(rain?{yaxis:[{id:"rain",min:0},{id:"flow",opposite:true,min:0}]}:{}),
    apex_config:{chart:{height:220,animations:{enabled:false},toolbar:{show:false}}},
    series:ids.flatMap((entity,index)=>(rain?[index?"mean":"change"]:stats).map(stat=>({
      entity,type:stat==="change"?"column":"line",extend_to:false,
      ...(rain?{yaxis_id:index?"flow":"rain"}:{}),
      ...(stats.length>1?{name:stat}:{}),
      color:stat==="min"?"#8c939b":stat==="max"?"#b0a79c":index?"#69a99e":"#72a8c6",
      stroke_width:stat==="mean"?3:1,statistics:{type:stat,period,align:"middle"}
    }))) }];
}

class RiverCard extends HTMLElement {
  private config?: Config;
  private current?: Hass;
  private signature = "";
  private root = this.attachShadow({mode:"open"});
  private dialog: HTMLDialogElement;
  private charts: Graph[] = [];
  private rows:Record<string,Reading> = {};
  private generation = 0;

  constructor() {
    super();
    this.root.innerHTML = `
    <style>
      ha-card{display:block;border-radius:16px;overflow:hidden;box-shadow:none;border:1px solid var(--divider-color)}
      button{cursor:pointer;color:inherit;background:none;border:0;text-align:left;font:inherit}
      .tile{display:grid;grid-template-columns:1fr auto;gap:5px;padding:12px;width:100%;min-height:86px}
      ha-icon{color:#72a8c6;--mdc-icon-size:22px}
      strong{font-size:clamp(21px,2.5vw,29px);font-weight:650;grid-column:1/-1}
      small,.tile span,p{color:var(--secondary-text-color);font-size:12px;line-height:1.4}
      dialog{width:min(520px,92vw);max-height:85dvh;box-sizing:border-box;border:none;border-radius:20px;
        padding:0 14px 14px;color:var(--primary-text-color);background:var(--ha-card-background,var(--card-background-color,#fff))}
      dialog::backdrop{background:rgba(0,0,0,.5)}
      header{position:sticky;top:0;background:inherit;z-index:2;display:flex;align-items:center;justify-content:space-between}
      h2{font-size:21px;margin:14px 0}header button{font-size:26px;padding:8px}
      section{display:grid;grid-template-columns:1fr 1fr;gap:9px}
      section button,article,details{border-radius:15px;border:1px solid var(--divider-color);padding:12px;min-width:0}
      section strong{display:block;font-size:clamp(18px,4vw,25px);margin-top:6px}
      article{grid-column:1/-1;line-height:1.6}
      aside div{display:flex;justify-content:space-between;gap:12px;font-size:13px;padding:7px 0;border-bottom:1px solid var(--divider-color)}
      aside b{white-space:nowrap;font-variant-numeric:tabular-nums}
      section a{grid-column:1/-1;color:var(--primary-color);padding:8px 0}
      summary{cursor:pointer}details{margin-top:10px}details>*:not(summary){display:block;margin-top:10px}
      @media(orientation:landscape) and (min-width:700px) and (max-width:1366px) and (max-height:850px){
        .tile{padding:5px 8px;gap:2px;min-height:54px}strong{font-size:23px}ha-icon{--mdc-icon-size:18px}}
    </style>
    <ha-card><button class="tile"><span></span><ha-icon icon="mdi:water-thermometer"></ha-icon><strong></strong><small></small></button></ha-card>
    <dialog aria-labelledby="station"><header><h2 id="station"></h2><button aria-label="Close / Schliessen">×</button></header>
    <section></section><p></p><details class="references"><summary></summary><aside></aside></details><main></main></dialog>`;
    this.dialog = this.root.querySelector("dialog")!;
    this.root.querySelector<HTMLButtonElement>(".tile")!.onclick = () => {
      this.dialog.showModal();
      this.buildCharts();
    };
    this.dialog.querySelector("button")!.onclick = () => this.dialog.close();
    this.dialog.onclose = () => {
      this.generation++;
      this.charts = [];
      this.dialog.querySelector("main")!.replaceChildren();
    };
  }
  openDetails(onClose:()=>void) {
    this.dialog.addEventListener("close",onClose,{once:true});
    this.dialog.showModal();
    this.buildCharts();
  }
  closeDetails(){this.dialog.close();}
  static getStubConfig(hass: Hass) {
    return {entity:stations(hass)[0]?.entity_id || "sensor.river_monitor_depth"};
  }
  static getConfigForm() {
    return {schema:[
      {name:"entity",required:true,selector:{entity:{domain:"sensor",integration:"river_monitor"}}},
      {name:"name",selector:{text:{}}},
      ...["rain","rain24"].map(name=>({name,selector:{entity:{domain:"sensor"}}}))
    ]};
  }
  getCardSize() { return 2; }
  getGridOptions() { return {columns:6,min_columns:3,rows:2}; }
  setConfig(config:Config) {
    if (!config.entity?.startsWith("sensor.")) throw new Error("Select a River Monitor sensor");
    this.config = config;
    this.render();
  }
  set hass(hass:Hass) {
    this.current = hass;
    for (const chart of this.charts) chart.hass = hass;
    this.render();
  }
  private render() {
    const hass = this.current, config = this.config;
    if (!hass || !config) return;
    const de = hass.language?.startsWith("de");
    const names = labels[this.current?.language?.slice(0,2) as keyof typeof labels] || labels.en;
    const anchor = hass.states[config.entity];
    const id = anchor?.attributes.river_monitor_id;
    const device = hass.entities?.[config.entity]?.device_id;
    const rows:Record<string,Reading> = {};
    for (const state of Object.values(hass.states)) {
      const key = state.attributes.river_metric;
      if ((metrics.includes(key) || extra.includes(key)) && (id ? state.attributes.river_monitor_id===id :
          device && hass.entities?.[state.entity_id]?.device_id===device)) rows[key]=state;
    }
    const signature = JSON.stringify([rows,config,hass.language,config.rain24 && hass.states[config.rain24]]);
    if (signature===this.signature) return;
    this.signature=signature;
    this.rows=rows;
    const attrs = Object.values(rows).find(r=>r.attributes.river_monitor_id)?.attributes;
    const thermometer = attrs?.river_temperature_site;
    const title = config.name || attrs?.river_name || "River Monitor";
    const show = (key:string) => {
      const raw = rows[key]?.state;
      if (!raw?.trim() || !Number.isFinite(Number(raw))) return "—";
      const n = Number(raw);
      const digits = ["level","level_mean","datum"].includes(key)?3:extra.includes(key) && key!=="danger"?1:["flow","temperature"].includes(key)?1:0;
      return (key==="difference" && n>0?"+":"")+n.toLocaleString(de?"de-CH":"en-GB",
        {minimumFractionDigits:digits,maximumFractionDigits:digits})+" "+(rows[key].attributes.unit_of_measurement || "");
    };
    const put = (selector:string,text:string) => {this.root.querySelector(selector)!.textContent=text;};
    put(".tile span",title);
    put("h2",title);
    const available = ["temperature","depth","level","flow"];
    const primary = available.find(k=>rows[k] && show(k)!=="—") || available.find(k=>rows[k]) || "level";
    this.root.querySelector("ha-icon")!.setAttribute("icon",primary==="temperature"?"mdi:water-thermometer":"mdi:waves");
    put(".tile strong",show(primary));
    put(".tile small",!attrs ? (de?"Quelle prüfen":"Check source") :
      names[metrics.indexOf(primary)]+(primary==="temperature" && thermometer?" · "+thermometer:""));
    const section = this.dialog.querySelector("section")!;
    section.replaceChildren();
    const box = (label:string,value:string,entityId:string) => {
      const button = document.createElement("button");
      const small = document.createElement("small");
      small.textContent = label;
      const strong = document.createElement("strong");
      strong.textContent = value;
      button.append(small,strong);
      button.onclick = () => {
        this.dialog.close();
        this.dispatchEvent(new CustomEvent("hass-more-info",{bubbles:true,composed:true,detail:{entityId}}));
      };
      section.append(button);
    };
    for (const key of ["temperature","depth","flow","level"]) {
      if (rows[key]) {
        const name = key==="depth" && attrs?.river_modelled ? names[7] : names[metrics.indexOf(key)];
        const pointNames: Record<string, string[]> = {
          de:["Mittlere Sohle","Tiefster Sohlenpunkt"], en:["Mean bed","Lowest bed point"],
          fr:["Fond moyen","Point le plus bas"], it:["Fondo medio","Punto più basso"]
        };
        const method = attrs?.river_depth_method;
        const site = method==="profile" || method==="profile_low"
          ? (pointNames[hass.language?.slice(0,2)] || pointNames.en)[method==="profile_low"?1:0]
          : attrs?.river_site;
        const suffix = key==="temperature" && thermometer ? thermometer : key==="depth" ? site :
          !rows[key].attributes.river_source ? attrs?.river_label?.split(" · ")[1] : "";
        box(name + (suffix ? " · "+suffix : ""),show(key),rows[key].entity_id);
      }
      if (key==="depth" && rows.average) {
        const comparison = document.createElement("article");
        const change = show("relative")==="—" ? NaN : Number(rows.relative.state)-100;
        const delta = Number.isFinite(change) ? " ("+(change>0?"+":"")+change+" %)" : "";
        comparison.textContent = names[2]+" "+show("average")+" · "+names[3]+" "+show("difference")+delta+" · "+names[4]+" "+show("relative");
        section.append(comparison);
      }
    }
    if (rows.danger && attrs?.river_station) {
      const link = document.createElement("a");
      link.href = "https://www.hydrodaten.admin.ch/de/seen-und-fluesse/stationen-und-daten/"+encodeURIComponent(attrs.river_station);
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = (rows.danger.attributes.friendly_name || "BAFU")+" · "+show("danger")+" ↗";
      section.append(link);
    }
    const details = this.dialog.querySelector<HTMLElement>("aside")!;
    put(".references summary",names[6]+" · "+names[5]+" · Δ 1 / 6 / 24 h");
    details.replaceChildren();
    for (const key of extra.slice(1)) {
      const row = rows[key];
      if (!row) continue;
      const line = document.createElement("div");
      const value = document.createElement("b");
      value.textContent = show(key);
      line.append((row.attributes.friendly_name || key).replace(title+" ",""),value);
      details.append(line);
    }
    details.parentElement!.hidden = !details.childElementCount;
    if (config.rain24 && hass.states[config.rain24]) {
      const rain = hass.states[config.rain24];
      box(de?"Niederschlag · 24 h":"Rain · 24 h",rain.state+" "+(rain.attributes.unit_of_measurement||""),config.rain24);
    }
    put("p",[attrs?.river_label,rows.depth && attrs?.river_modelled ?
      names[8]:""].filter(Boolean).join(" · "));
  }
  private async buildCharts() {
    const current = ++this.generation;
    const main = this.dialog.querySelector("main")!;
    main.replaceChildren();
    const de = this.current?.language?.startsWith("de");
    const names = labels[this.current?.language?.slice(0,2) as keyof typeof labels] || labels.en;
    const apex = !!customElements.get("apexcharts-card");
    const source = (key:string) => this.rows[key]?.attributes.river_source || this.rows[key]?.entity_id;
    const range = ["min","mean","max"];
    try {
      const helpers = await host.loadCardHelpers();
      if (current!==this.generation) return;
      const add = (title:string,ids:string[],days:number,period:string,stats:string[],rain=false) => {
        if (!ids[0]) return;
        const group = document.createElement("details");
        const heading = document.createElement("summary");
        heading.textContent = title;
        group.append(heading);
        main.append(group);
        group.ontoggle = () => {
          if (!group.open || group.childElementCount>1 || current!==this.generation) return;
          if (period==="day" && apex) {
            const hint = document.createElement("p");
            hint.textContent = de ? "Nur abgeschlossene Tage. Nach der Einrichtung werden zuerst Statistiken gesammelt." :
              "Completed days only. New installations need time to collect statistics.";
            group.append(hint);
          }
          for (const options of chartOptions(title,ids.filter(Boolean),days,period,stats,apex,rain)) {
            const chart = helpers.createCardElement(options);
            chart.hass=this.current!;
            group.append(chart);
            this.charts.push(chart);
          }
        };
      };
      add(names[0]+" · 24 h",[source("temperature")],1,"5minute",["mean"]);
      add(names[0]+" · 30 d",[source("temperature")],30,"day",range);
      for (const days of [7,30]) add(names[1]+" · "+days+" d",[source("depth"),source("average")],days,"hour",["mean"]);
      for (const key of ["flow","level"]) add(names[metrics.indexOf(key)]+" · 7 d",[source(key)],7,"day",range);
      if (this.config?.rain && source("flow")) add(de?"Niederschlag und Abfluss · 30 d":"Rain and discharge · 30 d",[this.config.rain,source("flow")],30,"day",["change"],true);
    } catch {
      main.textContent = de?"Verlauf nicht verfügbar":"History unavailable";
    }
  }
}

const mapTag = "river-monitor-map";
const mapLabels:Record<string,string[]> = {
  de:["Messstationen","Karte","Keine Messstationen eingerichtet","Ohne Kartenposition","Schliessen"],
  en:["Monitoring stations","Map","No stations configured","No map position","Close"],
  fr:["Stations de mesure","Carte","Aucune station configurée","Sans position","Fermer"],
  it:["Stazioni di misura","Mappa","Nessuna stazione configurata","Senza posizione","Chiudi"]
};
const wordsFor = (h:Hass) => mapLabels[h.language?.slice(0,2)] || mapLabels.en;
type Position = {x:number;y:number};
type Pin = Position & {entries:Reading[]};

function positionOf(row:Reading):Position | undefined {
  // LV95, same 400 metres per SVG unit as switzerland.svg.
  const x=(Number(row.attributes.river_easting)-2460000)/400;
  const y=(1320000-Number(row.attributes.river_northing))/400;
  return x>=0 && x<=1000 && y>=0 && y<=660 ? {x,y} : undefined;
}
function groupPins(rows:Reading[],width:number) {
  const pins:Pin[]=[];
  for (const row of rows) {
    const p=positionOf(row);
    if (!p) continue;
    const cluster=pins.find(pin=>Math.hypot(p.x-pin.x,p.y-pin.y)*width/1000<42);
    if (cluster) cluster.entries.push(row);
    else pins.push({...p,entries:[row]});
  }
  return pins;
}
const stationName = (row:Reading)=>row.attributes.river_name || row.attributes.river_label || row.entity_id;

class RiverMap extends HTMLElement {
  private root=this.attachShadow({mode:"open"});
  private current?:Hass;
  private selected?:RiverCard;
  private mapTitle="";
  private signature="";
  private observer=new ResizeObserver(()=>this.draw());
  private picker:HTMLDialogElement;
  constructor() {
    super();
    this.root.innerHTML=`
      <style>
        ha-card{display:block;overflow:hidden;color:#edf9ff;background:#102736;border:1px solid var(--divider-color);border-radius:16px}
        header,footer{display:flex;gap:10px;align-items:center;justify-content:space-between;padding:13px 16px}
        header{font-weight:600;font-size:17px}header b{background:#254555;padding:3px 10px;border-radius:20px;font-size:14px}
        footer{font-size:11px;color:#bfdae5;padding-top:4px}
        a{color:inherit}
        .map{position:relative;aspect-ratio:1000/660;background:url("/river-monitor/switzerland.svg?v=1.3.0") center / 100% 100% no-repeat}
        button{font:inherit;cursor:pointer;background:transparent;color:inherit;border:none;padding:0}
        .pin{width:40px;height:44px;position:absolute;transform:translate(-50%,-89%);display:grid;place-items:center;filter:drop-shadow(0 3px 3px #001722aa)}
        .pin b{background:#90eadb;border:2px solid #ecfffb;width:26px;height:26px;display:grid;place-items:center;border-radius:50% 50% 50% 0;transform:rotate(-45deg)}
        .pin span{transform:rotate(45deg);font-size:14px;color:#0c3440;font-weight:bold}
        .pin:focus-visible,.pin:hover{z-index:1}.pin:focus-visible b,.pin:hover b{background:#ffc56a}
        button:focus-visible{outline:2px solid #ffd393;outline-offset:1px}
        dialog{width:min(85vw,400px);max-height:75dvh;border:0;border-radius:18px;padding:16px;background:var(--card-background-color,#fff);color:var(--primary-text-color,#172e40)}
        dialog::backdrop{background:#0008}
        dialog header{padding:0 0 14px}dialog header button{font-size:25px;width:40px}
        .list button,aside button{display:block;text-align:left;width:100%;padding:13px;border-top:1px solid var(--divider-color)}
        small{display:block;font-size:12px;opacity:.8;margin-top:4px}
        aside{padding:0 12px 8px;font-size:14px}
        .details{height:0;overflow:hidden}
        .empty{position:absolute;top:45%;width:100%;text-align:center;background:#102736cf;padding:10px 0}
      </style>
      <ha-card><header><span></span><b></b></header><div class="map"></div>
      <aside></aside><footer><span>LV95</span><a href="https://www.swisstopo.admin.ch/de/landschaftsmodell-swissboundaries3d" target="_blank" rel="noopener noreferrer">© swisstopo · swissBOUNDARIES3D</a></footer></ha-card>
      <dialog aria-labelledby="choose"><header><span id="choose"></span><button>×</button></header><div class="list"></div></dialog>
      <div class="details"></div>`;
    this.picker=this.root.querySelector("dialog")!;
    this.picker.querySelector("button")!.onclick=()=>this.picker.close();
  }
  static getStubConfig(){return {};}
  static getConfigForm(){return {schema:[{name:"title",selector:{text:{}}}]};}
  setConfig(config:{title?:string}){this.mapTitle=config.title || "";this.draw();}
  getCardSize(){return 7;}
  getGridOptions(){return {columns:12,min_columns:6,rows:"auto"};}
  connectedCallback(){this.observer.observe(this);this.draw();}
  disconnectedCallback(){this.observer.disconnect();this.picker.close();this.selected?.closeDetails();}
  set hass(hass:Hass){
    this.current=hass;
    if(this.selected) this.selected.hass=hass;
    this.draw();
  }
  private open(row:Reading) {
    if(!this.current) return;
    this.picker.close();
    const card=document.createElement(tag) as RiverCard;
    this.selected=card;
    this.root.querySelector(".details")!.replaceChildren(card);
    card.setConfig({entity:row.entity_id});
    card.hass=this.current;
    card.openDetails(()=>{
      if(this.selected===card){this.selected=undefined;card.remove();}
    });
  }
  private list(container:Element,rows:Reading[]) {
    container.replaceChildren();
    for(const row of rows) {
      const button=document.createElement("button");
      button.textContent=stationName(row);
      const info=document.createElement("small");
      info.textContent=row.attributes.river_label || row.entity_id;
      button.append(info);
      button.onclick=()=>this.open(row);
      container.append(button);
    }
  }
  private draw(){
    if (!this.current || !this.isConnected) return;
    const map=this.root.querySelector<HTMLElement>(".map")!;
    const width=map.clientWidth;
    if(!width) return;
    const words=wordsFor(this.current);
    const rows=stations(this.current).sort((a,b)=>stationName(a).localeCompare(stationName(b)));
    const key=JSON.stringify([this.mapTitle,width,words,rows.map(r=>[r.entity_id,stationName(r),r.attributes.river_label,positionOf(r)])]);
    if(key===this.signature)return;
    this.signature=key;
    const pins=groupPins(rows,width);
    const missing=rows.filter(r=>!positionOf(r));
    this.root.querySelector("ha-card header span")!.textContent=this.mapTitle || words[0];
    this.root.querySelector("ha-card header b")!.textContent=String(rows.length-missing.length);
    this.picker.querySelector("button")!.setAttribute("aria-label",words[4]);
    this.picker.querySelector("span")!.textContent=words[0];
    map.replaceChildren();
    for(const pin of pins){
      const button=document.createElement("button");
      button.className="pin";
      button.title=pin.entries.map(stationName).join(" · ");
      button.setAttribute("aria-label",button.title);
      button.style.left=pin.x/10+"%";
      button.style.top=pin.y/6.6+"%";
      const shape=document.createElement("b"), count=document.createElement("span");
      count.textContent=pin.entries.length===1?"●":String(pin.entries.length);
      shape.append(count);button.append(shape);
      button.onclick=()=>{
        if(pin.entries.length===1){this.open(pin.entries[0]);return;}
        this.list(this.picker.querySelector(".list")!,pin.entries);
        this.picker.showModal();
      };
      map.append(button);
    }
    if(!rows.length){
      const msg=document.createElement("div");msg.className="empty";msg.textContent=words[2];map.append(msg);
    }
    const other=this.root.querySelector("aside")!;
    this.list(other,missing);
    if(missing.length) other.prepend(words[3]);
    other.hidden=!missing.length;
  }
}
if(!customElements.get(mapTag)){
  customElements.define(mapTag,RiverMap);
  (host.customCards ??= []).push({type:mapTag,name:"River Monitor Map",description:"Swiss monitoring stations",preview:true});
}

class RiverStrategy extends HTMLElement {
  static noEditor = true;
  static getCreateSuggestions() { return {title:"River Monitor",icon:"mdi:waves"}; }
  static async generate(config:{title?:string},hass:Hass) {
    const cards:object[] = stations(hass).map(s=>({type:"custom:"+tag,entity:s.entity_id}));
    if (!cards.length) cards.push({type:"markdown",content:"River Monitor · "+(hass.language?.startsWith("de")?"Messstelle einrichten und neu laden.":"Set up a station and reload.")});
    return {title:config.title || "River Monitor",views:[{title:"River Monitor",path:"overview",cards},
      {title:wordsFor(hass)[1],path:"map",icon:"mdi:map-marker-multiple",cards:[{type:"custom:"+mapTag}]}]};
  }
}
if (!customElements.get(tag)) {
  customElements.define(tag,RiverCard);
  (host.customCards ??= []).push({type:tag,name:"River Monitor",description:"River depth, temperature and discharge",preview:true});
}
const strategy = "ll-strategy-dashboard-river-monitor";
if (!customElements.get(strategy)) {
  customElements.define(strategy,RiverStrategy);
  (host.customStrategies ??= []).push({type:"river-monitor",strategyType:"dashboard",name:"River Monitor",description:"All stations"});
}
export {chartOptions,groupPins,positionOf};
