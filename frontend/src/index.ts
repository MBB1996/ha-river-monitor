// Minimal native web component: no third-party runtime or CDN.
interface State { entity_id: string; state: string; attributes: Record<string, unknown>; }
interface Hass { states: Record<string, State>; formatEntityState?: (state: State) => string; }
interface CardConfig { entity: string; name?: string; }
const DOMAIN = "ha_integration_template";
const NAME = "HA Integration Template";
const TAG = "ha-integration-template-card";
const STRATEGY = "ha-integration-template";
const DOCS = "https://github.com/YOUR_GITHUB_USER/ha-integration-template";
class ReferenceCard extends HTMLElement {
  private config?: CardConfig;
  private currentHass?: Hass;
  private heading: HTMLDivElement;
  private value: HTMLDivElement;
  constructor() {
    super();
    const root = this.attachShadow({mode: "open"});
    const style = document.createElement("style");
    style.textContent = `ha-card{padding:16px;display:block}.heading{font-size:14px;color:var(--secondary-text-color)}.value{font-size:28px;font-weight:600;color:var(--primary-text-color);overflow-wrap:anywhere}`;
    const card = document.createElement("ha-card");
    this.heading = document.createElement("div"); this.heading.className = "heading";
    this.value = document.createElement("div"); this.value.className = "value";
    card.append(this.heading, this.value); root.append(style, card);
  }
  setConfig(config: CardConfig): void {
    if (!config.entity || !config.entity.startsWith("sensor.")) throw new Error("Select a sensor entity.");
    this.config = config; this.render();
  }
  set hass(hass: Hass) { this.currentHass = hass; this.render(); }
  private render(): void {
    if (!this.config || !this.currentHass) return;
    const state = this.currentHass.states[this.config.entity];
    this.heading.textContent = this.config.name || String(state?.attributes.friendly_name ?? this.config.entity);
    this.value.textContent = state ? (this.currentHass.formatEntityState?.(state) ?? `${state.state} ${state.attributes.unit_of_measurement ?? ""}`.trim()) : "—";
  }
  getCardSize() { return 2; }
  getGridOptions() { return {columns: 6, rows: 2, min_rows: 2}; }
  static getConfigForm() { return {schema: [{name:"entity",required:true,selector:{entity:{domain:"sensor"}}},{name:"name",selector:{text:{}}}]}; }
  static getStubConfig(hass: Hass) { return {entity: Object.values(hass.states).find(s=>s.attributes.reference_integration===DOMAIN)?.entity_id ?? Object.keys(hass.states).find(id=>id.startsWith("sensor.")) ?? "sensor.example"}; }
}
class ReferenceStrategy extends HTMLElement {
  static noEditor = true;
  static getCreateSuggestions() { return {title:NAME,icon:"mdi:view-dashboard"}; }
  static async generate(config: {title?:string}, hass: Hass) {
    const cards: object[] = Object.values(hass.states).filter(s=>s.attributes.reference_integration===DOMAIN).map(s=>({type:`custom:${TAG}`,entity:s.entity_id}));
    if (!cards.length) cards.push({type:"markdown",content:"Add the integration and configure a numeric sensor first. Then reload this dashboard."});
    return {title:config.title || NAME,views:[{title:NAME,path:"overview",cards}]};
  }
}
const registry = window as unknown as {customCards?: object[]; customStrategies?: object[]};
if (!customElements.get(TAG)) {
  customElements.define(TAG, ReferenceCard);
  (registry.customCards ??= []).push({type:TAG,name:`${NAME} Card`,description:"Numeric reference sensor",preview:false,documentationURL:DOCS});
}
const strategyTag = `ll-strategy-dashboard-${STRATEGY}`;
if (!customElements.get(strategyTag)) {
  customElements.define(strategyTag, ReferenceStrategy);
  (registry.customStrategies ??= []).push({type:STRATEGY,strategyType:"dashboard",name:NAME,description:"Reference dashboard",documentationURL:DOCS});
}
export {};
