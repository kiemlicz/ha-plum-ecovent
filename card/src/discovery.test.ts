import { describe, expect, it } from "vitest";

import { co2Level, discover, findDevices, flowDuration, numberState } from "./discovery";
import type { Hass } from "./types";

function hass(): Hass {
  const entities = {
    "sensor.vent_supply": { entity_id: "sensor.vent_supply", device_id: "d1", platform: "plum_ecovent", translation_key: "supply_temperature" },
    "sensor.vent_mode": { entity_id: "sensor.vent_mode", device_id: "d1", platform: "plum_ecovent", translation_key: "main_mode" },
    "select.vent_mode": { entity_id: "select.vent_mode", device_id: "d1", platform: "plum_ecovent", translation_key: "main_mode" },
    "sensor.other_supply": { entity_id: "sensor.other_supply", device_id: "d2", platform: "plum_ecovent", translation_key: "supply_temperature" },
    "sensor.foreign": { entity_id: "sensor.foreign", device_id: "d3", platform: "other", translation_key: "supply_temperature" },
  };
  return {
    entities,
    devices: {},
    states: {
      "sensor.vent_supply": { entity_id: "sensor.vent_supply", state: "16.5", attributes: {} },
      "sensor.vent_mode": { entity_id: "sensor.vent_mode", state: "unavailable", attributes: {} },
    },
    language: "en",
    callService: async () => undefined,
  };
}

describe("discovery", () => {
  it("lists devices of the integration", () => {
    expect(findDevices(hass()).sort()).toEqual(["d1", "d2"]);
  });

  it("maps roles by domain and translation key on one device", () => {
    const found = discover(hass(), "d1");
    expect(found.supply_temperature).toBe("sensor.vent_supply");
    expect(found.main_mode).toBe("sensor.vent_mode");
    expect(found.mode_select).toBe("select.vent_mode");
    expect(found.co2).toBeUndefined();
  });

  it("lets overrides win", () => {
    expect(discover(hass(), "d1", { co2: "sensor.room_co2" }).co2).toBe("sensor.room_co2");
  });

  it("parses numeric states", () => {
    const h = hass();
    expect(numberState(h, "sensor.vent_supply")).toBe(16.5);
    expect(numberState(h, "sensor.vent_mode")).toBeUndefined();
    expect(numberState(h, undefined)).toBeUndefined();
  });

  it("scales the animation with the air flow", () => {
    expect(flowDuration(0)).toBe(0);
    expect(flowDuration(undefined)).toBe(0);
    expect(flowDuration(100)).toBeCloseTo(1.2);
    expect(flowDuration(10)).toBe(6);
    expect(flowDuration(1000)).toBe(0.4);
  });

  it("grades CO2", () => {
    expect([600, 900, 1200, 1500].map(co2Level)).toEqual(["good", "fair", "poor", "bad"]);
  });
});
