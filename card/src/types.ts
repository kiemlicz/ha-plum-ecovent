// Minimal Home Assistant frontend types used by the card.

export interface HassEntity {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
}

export interface HassEntityRegistryEntry {
  entity_id: string;
  device_id?: string | null;
  platform?: string;
  translation_key?: string | null;
  hidden?: boolean;
}

export interface HassDevice {
  id: string;
  name?: string | null;
  name_by_user?: string | null;
}

export interface Hass {
  states: Record<string, HassEntity>;
  entities: Record<string, HassEntityRegistryEntry>;
  devices: Record<string, HassDevice>;
  language: string;
  themes?: { darkMode?: boolean };
  callService(domain: string, service: string, data?: Record<string, unknown>): Promise<unknown>;
  formatEntityState?(stateObj: HassEntity, state?: string): string;
}

export interface CardConfig {
  type: string;
  device_id?: string;
  title?: string;
  compact?: boolean;
  show_controls?: boolean;
  entities?: Partial<Record<Role, string>>;
}

export const ROLES = {
  intake_temperature: ["sensor", "intake_temperature"],
  supply_temperature: ["sensor", "supply_temperature"],
  extract_temperature: ["sensor", "extract_temperature"],
  exhaust_temperature: ["sensor", "exhaust_temperature"],
  supply_fan: ["sensor", "supply_fan"],
  extract_fan: ["sensor", "extract_fan"],
  supply_flow: ["sensor", "supply_flow"],
  supply_flow_preset: ["sensor", "supply_flow_preset"],
  extract_flow: ["sensor", "extract_flow"],
  extract_flow_preset: ["sensor", "extract_flow_preset"],
  supply_pressure: ["sensor", "supply_pressure"],
  extract_pressure: ["sensor", "extract_pressure"],
  co2: ["sensor", "co2"],
  humidity: ["sensor", "humidity"],
  efficiency: ["sensor", "heat_recovery_efficiency"],
  main_mode: ["sensor", "main_mode"],
  temporary_mode: ["sensor", "temporary_mode"],
  time_left: ["sensor", "temporary_mode_time_left"],
  heat_exchanger_control: ["sensor", "heat_exchanger_control"],
  filter_days: ["sensor", "filter_days_left"],
  bypass: ["binary_sensor", "bypass_open"],
  preheater: ["binary_sensor", "preheater"],
  filter_problem: ["binary_sensor", "filter_change_due"],
  flow_problem: ["binary_sensor", "flow_deficit"],
  co2_problem: ["binary_sensor", "co2_sensor_problem"],
  mode_select: ["select", "main_mode"],
  party: ["button", "party"],
  airing: ["button", "airing"],
  out: ["button", "out"],
  end_temporary: ["button", "end_temporary_mode"],
} as const satisfies Record<string, readonly [string, string]>;

export type Role = keyof typeof ROLES;
export type Entities = Partial<Record<Role, string>>;
