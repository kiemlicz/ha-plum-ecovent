import { ROLES, type Entities, type Hass, type Role } from "./types";

export const PLATFORM = "plum_ecovent";

/** Devices that have entities of this integration. */
export function findDevices(hass: Hass): string[] {
  const ids = new Set<string>();
  for (const entry of Object.values(hass.entities ?? {})) {
    if (entry.platform === PLATFORM && entry.device_id) ids.add(entry.device_id);
  }
  return [...ids];
}

/** Map card roles to entity ids by device and translation key; overrides win. */
export function discover(hass: Hass, deviceId: string | undefined, overrides: Entities = {}): Entities {
  const found: Entities = {};
  for (const entry of Object.values(hass.entities ?? {})) {
    if (entry.platform !== PLATFORM || (deviceId && entry.device_id !== deviceId) || !entry.translation_key) continue;
    const domain = entry.entity_id.split(".")[0];
    for (const [role, [roleDomain, key]] of Object.entries(ROLES) as [Role, readonly [string, string]][]) {
      if (roleDomain === domain && key === entry.translation_key && !found[role]) found[role] = entry.entity_id;
    }
  }
  return { ...found, ...overrides };
}

export function numberState(hass: Hass, entityId: string | undefined): number | undefined {
  const raw = entityId ? hass.states[entityId]?.state : undefined;
  if (raw === undefined || raw === "unavailable" || raw === "unknown" || raw === "") return undefined;
  const value = Number(raw);
  return Number.isFinite(value) ? value : undefined;
}

/** Seconds per dash cycle: faster with more air, bounded for readability. */
export function flowDuration(flow: number | undefined): number {
  if (!flow || flow <= 0) return 0;
  return Math.min(6, Math.max(0.4, 120 / flow));
}

export type Co2Level = "good" | "fair" | "poor" | "bad";

export function co2Level(ppm: number): Co2Level {
  if (ppm < 800) return "good";
  if (ppm < 1000) return "fair";
  if (ppm < 1400) return "poor";
  return "bad";
}
