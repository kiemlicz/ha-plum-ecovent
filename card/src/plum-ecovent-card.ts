import { LitElement, css, html, nothing, svg, type PropertyValues, type TemplateResult } from "lit";

import { co2Level, discover, findDevices, flowDuration, numberState } from "./discovery";
import "./editor";
import { t, type Key } from "./i18n";
import type { CardConfig, Entities, Hass, Role } from "./types";

const VERSION = "0.1.0";
const RUNNING_OFF = new Set(["off", "pause", "unavailable", "unknown"]);
const PROBLEMS: [Role, Key][] = [
  ["filter_problem", "problem_filter"],
  ["flow_problem", "problem_flow"],
  ["co2_problem", "problem_co2"],
];

// Air streams through the core; fresh air top, stale air bottom, crossing in the exchanger.
const PATH_FRESH = "M 4 64 H 120 L 200 120 L 280 64 H 396";
const PATH_STALE = "M 396 176 H 280 L 200 120 L 120 176 H 4";
const PATH_BYPASS = "M 120 64 C 150 18, 250 18, 280 64";

export class PlumEcoventCard extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
  };

  declare hass: Hass;
  declare _config: CardConfig;
  private _entities: Entities = {};

  static getConfigElement(): HTMLElement {
    return document.createElement("plum-ecovent-card-editor");
  }

  static getStubConfig(hass: Hass): Partial<CardConfig> {
    return { device_id: findDevices(hass)[0] };
  }

  setConfig(config: CardConfig): void {
    if (!config) throw new Error("Invalid configuration");
    this._config = { show_controls: false, compact: false, ...config };
  }

  getCardSize(): number {
    return this._config?.compact ? 5 : 7;
  }

  // no rows: sections view sizes the card to its content (controls make it taller)
  getGridOptions(): Record<string, number> {
    return { columns: 12, min_columns: 6 };
  }

  protected willUpdate(changed: PropertyValues): void {
    if ((changed.has("hass") || changed.has("_config")) && this.hass && this._config) {
      const deviceId = this._config.device_id ?? findDevices(this.hass)[0];
      this._entities = discover(this.hass, deviceId, this._config.entities ?? {});
    }
  }

  private _t(key: Key): string {
    return t(this.hass?.language, key);
  }

  private _state(role: Role): string | undefined {
    const id = this._entities[role];
    return id ? this.hass.states[id]?.state : undefined;
  }

  private _num(role: Role): number | undefined {
    return numberState(this.hass, this._entities[role]);
  }

  /** Translated state via the frontend, which knows the integration's translations. */
  private _label(role: Role): string {
    const id = this._entities[role];
    const stateObj = id ? this.hass.states[id] : undefined;
    if (!stateObj) return "—";
    return this.hass.formatEntityState ? this.hass.formatEntityState(stateObj) : stateObj.state;
  }

  private _fmt(role: Role, digits = 0, unit = ""): string {
    const value = this._num(role);
    return value === undefined ? "—" : `${value.toFixed(digits)}${unit}`;
  }

  private _moreInfo(role: Role): void {
    const entityId = this._entities[role];
    if (!entityId) return;
    this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
  }

  private _press(role: Role): void {
    const entityId = this._entities[role];
    if (entityId) void this.hass.callService("button", "press", { entity_id: entityId });
  }

  private _selectMode(option: string): void {
    const entityId = this._entities.mode_select;
    if (entityId) void this.hass.callService("select", "select_option", { entity_id: entityId, option });
  }

  protected render(): TemplateResult | typeof nothing {
    if (!this.hass || !this._config) return nothing;
    if (!this._entities.supply_temperature && !this._entities.main_mode) {
      return html`<ha-card><div class="empty">${this._t("no_device")}</div></ha-card>`;
    }
    const compact = !!this._config.compact;
    return html`
      <ha-card>
        ${this._config.title ? html`<div class="title">${this._config.title}</div>` : nothing} ${this._header()}
        ${this._diagram(compact)} ${this._footer()} ${this._config.show_controls ? this._controls() : nothing}
      </ha-card>
    `;
  }

  private _header(): TemplateResult {
    const co2 = this._num("co2");
    const temporary = this._state("temporary_mode");
    const timeLeft = this._num("time_left");
    return html`
      <div class="header">
        <button class="chip" @click=${() => this._moreInfo("main_mode")}>
          <ha-icon icon="mdi:hvac"></ha-icon>${this._label("main_mode")}
        </button>
        ${temporary && temporary !== "off" && temporary !== "unavailable"
          ? html`<button class="chip accent" @click=${() => this._moreInfo("temporary_mode")}>
              <ha-icon icon="mdi:timer-outline"></ha-icon>${this._label("temporary_mode")}${timeLeft !== undefined
                ? html` · ${this._label("time_left")}`
                : nothing}
            </button>`
          : nothing}
        <span class="spacer"></span>
        ${co2 !== undefined
          ? html`<button class="chip co2 ${co2Level(co2)}" @click=${() => this._moreInfo("co2")}>
              CO₂ ${co2.toFixed(0)} ppm
            </button>`
          : this._entities.humidity
            ? html`<button class="chip" @click=${() => this._moreInfo("humidity")}>${this._fmt("humidity", 0, " %")}</button>`
            : nothing}
      </div>
    `;
  }

  private _value(role: Role, text: string, x: number, y: number, cls = "value"): TemplateResult {
    return svg`<text class=${cls} x=${x} y=${y} @click=${() => this._moreInfo(role)}>${text}</text>`;
  }

  private _port(
    x: number,
    y: number,
    anchor: "start" | "end",
    label: string,
    temp: Role,
    lines: [Role, string][],
  ): TemplateResult {
    return svg`
      <g text-anchor=${anchor}>
        <text class="label" x=${x} y=${y}>${label}</text>
        ${this._value(temp, this._fmt(temp, 1, " °C"), x, y + 19, "temp")}
        ${lines.map(([role, text], i) => this._value(role, text, x, y + 35 + i * 14))}
      </g>
    `;
  }

  private _diagram(compact: boolean): TemplateResult {
    const mode = this._state("main_mode") ?? "unknown";
    const running = !RUNNING_OFF.has(mode);
    const supplyFlow = this._num("supply_flow");
    const extractFlow = this._num("extract_flow");
    const freshDur = running ? flowDuration(supplyFlow) : 0;
    const staleDur = running ? flowDuration(extractFlow) : 0;
    const bypassOpen = this._state("bypass") === "on";
    const preheater = this._state("preheater") === "on";
    const supplyFan = this._num("supply_fan") ?? 0;
    const extractFan = this._num("extract_fan") ?? 0;
    const flowText = (current: Role, preset: Role) =>
      `${this._fmt(current, 0)} / ${this._fmt(preset, 0)} m³/h`;

    const supplyLines: [Role, string][] = [[ "supply_flow", flowText("supply_flow", "supply_flow_preset") ]];
    const extractLines: [Role, string][] = [[ "extract_flow", flowText("extract_flow", "extract_flow_preset") ]];
    if (!compact) {
      supplyLines.push(["supply_fan", `⟳ ${this._fmt("supply_fan", 0, " %")}`]);
      extractLines.push(["extract_fan", `⟳ ${this._fmt("extract_fan", 0, " %")}`]);
      if (this._entities.supply_pressure) supplyLines.push(["supply_pressure", this._fmt("supply_pressure", 1, " Pa")]);
      if (this._entities.extract_pressure) extractLines.push(["extract_pressure", this._fmt("extract_pressure", 1, " Pa")]);
    }
    // ports sit above (y -52) and below (to y ~270) the housing
    const height = compact ? 300 : 326;

    return html`
      <svg class="diagram" viewBox="0 -56 400 ${height}" role="img" aria-label="recuperator">
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto">
            <path d="M 0 0 L 10 5 L 0 10 z" class="arrowhead"></path>
          </marker>
        </defs>
        <rect class="housing" x="100" y="34" width="200" height="172" rx="14"></rect>
        <path class="duct" d=${PATH_FRESH}></path>
        <path class="duct" d=${PATH_STALE}></path>
        <path class="duct bypass ${bypassOpen ? "open" : ""}" d=${PATH_BYPASS}></path>
        <path class="air fresh" d=${PATH_FRESH} style="animation-duration:${freshDur || 1}s"
          data-moving=${freshDur ? "yes" : "no"} marker-end="url(#arrow)"></path>
        <path class="air stale" d=${PATH_STALE} style="animation-duration:${staleDur || 1}s"
          data-moving=${staleDur ? "yes" : "no"} marker-end="url(#arrow)"></path>
        ${bypassOpen
          ? svg`<path class="air bypass-air" d=${PATH_BYPASS} style="animation-duration:${freshDur || 1}s"
              data-moving=${freshDur ? "yes" : "no"}></path>`
          : nothing}
        <polygon class="core" points="160,120 180,84 220,84 240,120 220,156 180,156"
          @click=${() => this._moreInfo("efficiency")}></polygon>
        <text class="core-label" x="200" y="116" text-anchor="middle">${this._t("efficiency")}</text>
        <text class="core-value" x="200" y="134" text-anchor="middle" @click=${() => this._moreInfo("efficiency")}>
          ${this._fmt("efficiency", 0, " %")}
        </text>
        <g class="fan" transform="translate(316 64)" @click=${() => this._moreInfo("supply_fan")}>
          <circle r="11"></circle>
          <path class="blades ${running && supplyFan > 0 ? "spin" : ""}"
            style="animation-duration:${Math.max(0.3, 3 - supplyFan / 40)}s"
            d="M0 -8 Q4 -2 0 0 Q-4 -2 0 -8 M8 0 Q2 4 0 0 Q2 -4 8 0 M0 8 Q-4 2 0 0 Q4 2 0 8 M-8 0 Q-2 -4 0 0 Q-2 4 -8 0">
          </path>
        </g>
        <g class="fan" transform="translate(84 176)" @click=${() => this._moreInfo("extract_fan")}>
          <circle r="11"></circle>
          <path class="blades ${running && extractFan > 0 ? "spin" : ""}"
            style="animation-duration:${Math.max(0.3, 3 - extractFan / 40)}s"
            d="M0 -8 Q4 -2 0 0 Q-4 -2 0 -8 M8 0 Q2 4 0 0 Q2 -4 8 0 M0 8 Q-4 2 0 0 Q4 2 0 8 M-8 0 Q-2 -4 0 0 Q-2 4 -8 0">
          </path>
        </g>
        ${this._entities.preheater
          ? svg`<g class="heater ${preheater ? "on" : ""}" @click=${() => this._moreInfo("preheater")}>
              <rect x="56" y="55" width="22" height="18" rx="3"></rect>
              <path d="M61 69 q2 -4 0 -8 M67 69 q2 -4 0 -8 M73 69 q2 -4 0 -8"></path>
            </g>`
          : nothing}
        ${this._port(4, -40, "start", this._t("outdoor"), "intake_temperature", [])}
        ${this._port(396, -40, "end", this._t("supply"), "supply_temperature", supplyLines)}
        ${this._port(396, 200, "end", this._t("extract"), "extract_temperature", extractLines)}
        ${this._port(4, 200, "start", this._t("exhaust"), "exhaust_temperature", [])}
        ${bypassOpen ? svg`<text class="tag" x="200" y="26" text-anchor="middle">${this._t("bypass")}</text>` : nothing}
        <text class="mode" x="200" y="196" text-anchor="middle" @click=${() => this._moreInfo("heat_exchanger_control")}>
          ${this._label("heat_exchanger_control")}
        </text>
      </svg>
    `;
  }

  private _footer(): TemplateResult {
    const days = this._num("filter_days");
    const problems = PROBLEMS.filter(([role]) => this._state(role) === "on");
    return html`
      <div class="footer">
        ${days !== undefined
          ? html`<button class="chip ${days < 7 ? "warn" : ""}" @click=${() => this._moreInfo("filter_days")}>
              <ha-icon icon="mdi:air-filter"></ha-icon>${this._t("filter")}: ${days} ${this._t("days")}
            </button>`
          : nothing}
        ${problems.map(
          ([role, key]) =>
            html`<button class="chip problem" @click=${() => this._moreInfo(role)}>
              <ha-icon icon="mdi:alert-circle-outline"></ha-icon>${this._t(key)}
            </button>`,
        )}
      </div>
    `;
  }

  private _controls(): TemplateResult {
    const selectId = this._entities.mode_select;
    const select = selectId ? this.hass.states[selectId] : undefined;
    const options = (select?.attributes.options as string[] | undefined) ?? [];
    return html`
      <div class="controls">
        <div class="row">
          ${options.map(
            (option) =>
              html`<button
                class="mode-button ${select?.state === option ? "active" : ""}"
                @click=${() => this._selectMode(option)}
              >
                ${select && this.hass.formatEntityState ? this.hass.formatEntityState(select, option) : option}
              </button>`,
          )}
        </div>
        <div class="row">
          ${(["party", "airing", "out", "end_temporary"] as Role[])
            .filter((role) => this._entities[role])
            .map(
              (role) =>
                html`<button class="mode-button" @click=${() => this._press(role)}>
                  ${this._t(role === "end_temporary" ? "end" : (role as Key))}
                </button>`,
            )}
        </div>
      </div>
    `;
  }

  static styles = css`
    :host {
      --pe-fresh: var(--plum-ecovent-fresh-color, #3b82c4);
      --pe-supply: var(--plum-ecovent-supply-color, #2e9d5b);
      --pe-extract: var(--plum-ecovent-extract-color, #e08a1e);
      --pe-exhaust: var(--plum-ecovent-exhaust-color, #8d6e63);
      --pe-duct: var(--divider-color, rgba(127, 127, 127, 0.25));
    }
    ha-card {
      padding: 12px 12px 8px;
    }
    .title {
      font-size: 1.2em;
      font-weight: 500;
      padding: 0 4px 6px;
    }
    .empty {
      padding: 16px;
      color: var(--secondary-text-color);
    }
    .header,
    .footer,
    .row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }
    .spacer {
      flex: 1;
    }
    .chip,
    .mode-button {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      border: 1px solid var(--divider-color);
      border-radius: 16px;
      padding: 3px 10px;
      background: var(--card-background-color, transparent);
      color: var(--primary-text-color);
      font: inherit;
      font-size: 0.85em;
      cursor: pointer;
    }
    .chip ha-icon {
      --mdc-icon-size: 16px;
    }
    .chip.accent {
      border-color: var(--accent-color);
    }
    .chip.co2.good {
      background: color-mix(in srgb, var(--success-color, #43a047) 18%, transparent);
    }
    .chip.co2.fair {
      background: color-mix(in srgb, var(--warning-color, #ffa600) 18%, transparent);
    }
    .chip.co2.poor {
      background: color-mix(in srgb, var(--warning-color, #ffa600) 38%, transparent);
    }
    .chip.co2.bad,
    .chip.problem {
      background: color-mix(in srgb, var(--error-color, #db4437) 25%, transparent);
    }
    .chip.warn {
      background: color-mix(in srgb, var(--warning-color, #ffa600) 30%, transparent);
    }
    .mode-button.active {
      background: var(--primary-color);
      color: var(--text-primary-color, #fff);
      border-color: var(--primary-color);
    }
    .controls {
      display: grid;
      gap: 6px;
      margin-top: 6px;
    }
    .diagram {
      width: 100%;
      display: block;
      margin: 4px 0;
      overflow: visible;
    }
    .housing {
      fill: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
      stroke: var(--divider-color);
      stroke-width: 1.5;
    }
    .duct {
      fill: none;
      stroke: var(--pe-duct);
      stroke-width: 14;
      stroke-linejoin: round;
    }
    .duct.bypass {
      stroke-width: 8;
      stroke-dasharray: 3 4;
    }
    .duct.bypass.open {
      stroke: color-mix(in srgb, var(--pe-fresh) 45%, transparent);
      stroke-dasharray: none;
    }
    .air {
      fill: none;
      stroke-width: 3;
      stroke-linecap: round;
      stroke-dasharray: 6 10;
      animation: flow linear infinite;
    }
    .air[data-moving="no"] {
      animation-play-state: paused;
      opacity: 0.45;
    }
    .air.fresh {
      stroke: var(--pe-fresh);
    }
    .air.stale {
      stroke: var(--pe-extract);
    }
    .air.bypass-air {
      stroke: var(--pe-fresh);
    }
    .arrowhead {
      fill: var(--secondary-text-color);
    }
    @keyframes flow {
      to {
        stroke-dashoffset: -32;
      }
    }
    .core {
      fill: var(--card-background-color, #fff);
      stroke: var(--primary-text-color);
      stroke-opacity: 0.5;
      stroke-width: 1.5;
      cursor: pointer;
    }
    .core-label,
    .label,
    .tag,
    .mode {
      fill: var(--secondary-text-color);
      font-size: 11px;
    }
    .core-value {
      fill: var(--primary-text-color);
      font-size: 15px;
      font-weight: 600;
      cursor: pointer;
    }
    .mode {
      cursor: pointer;
    }
    .temp {
      fill: var(--primary-text-color);
      font-size: 17px;
      font-weight: 600;
      cursor: pointer;
    }
    .value {
      fill: var(--primary-text-color);
      font-size: 12px;
      cursor: pointer;
    }
    .fan {
      cursor: pointer;
    }
    .fan circle {
      fill: var(--card-background-color, #fff);
      stroke: var(--secondary-text-color);
    }
    .blades {
      fill: var(--secondary-text-color);
      transform-box: fill-box;
      transform-origin: center;
    }
    .blades.spin {
      animation: spin linear infinite;
    }
    @keyframes spin {
      to {
        transform: rotate(360deg);
      }
    }
    .heater {
      cursor: pointer;
    }
    .heater rect {
      fill: var(--card-background-color, #fff);
      stroke: var(--secondary-text-color);
    }
    .heater path {
      fill: none;
      stroke: var(--secondary-text-color);
      stroke-width: 1.5;
    }
    .heater.on rect {
      fill: color-mix(in srgb, var(--error-color, #db4437) 30%, transparent);
      stroke: var(--error-color, #db4437);
      filter: drop-shadow(0 0 4px var(--error-color, #db4437));
    }
    .heater.on path {
      stroke: var(--error-color, #db4437);
    }
    @media (prefers-reduced-motion: reduce) {
      .air,
      .blades.spin {
        animation: none;
      }
    }
  `;
}

if (!customElements.get("plum-ecovent-card")) {
  customElements.define("plum-ecovent-card", PlumEcoventCard);
  const w = window as unknown as { customCards?: Record<string, unknown>[] };
  w.customCards = w.customCards ?? [];
  w.customCards.push({
    type: "plum-ecovent-card",
    name: "Plum ecoVENT",
    description: "Recuperator diagram for the Plum ecoVENT (ecoNET300) integration",
    preview: true,
    documentationURL: "https://github.com/kiemlicz/ha-plum-ecovent",
  });
  console.info(`%c PLUM-ECOVENT-CARD %c ${VERSION} `, "background:#2e9d5b;color:#fff", "");
}
