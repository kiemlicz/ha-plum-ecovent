const EN = {
  outdoor: "Outdoor air",
  supply: "Supply",
  extract: "Extract",
  exhaust: "Exhaust",
  efficiency: "Recovery",
  bypass: "Bypass open",
  preheater: "Preheater",
  filter: "Filter",
  days: "d",
  left: "left",
  problem_filter: "Change filters",
  problem_flow: "Air flow deficit",
  problem_co2: "CO2 sensor",
  party: "Party",
  airing: "Airing",
  out: "Out",
  end: "End",
  no_device: "Pick a Plum ecoVENT device in the card editor",
  device: "Device",
  title: "Title",
  compact: "Compact layout",
  show_controls: "Show controls",
  entities: "Entity overrides (role: entity_id)",
};

const PL: typeof EN = {
  outdoor: "Czerpnia",
  supply: "Nawiew",
  extract: "Wyciąg",
  exhaust: "Wyrzutnia",
  efficiency: "Odzysk",
  bypass: "Bypass otwarty",
  preheater: "Nagrzewnica",
  filter: "Filtry",
  days: "dni",
  left: "pozostało",
  problem_filter: "Wymień filtry",
  problem_flow: "Niedobór przepływu",
  problem_co2: "Czujnik CO2",
  party: "Party",
  airing: "Wietrzenie",
  out: "Wyjście",
  end: "Zakończ",
  no_device: "Wybierz urządzenie Plum ecoVENT w edytorze karty",
  device: "Urządzenie",
  title: "Tytuł",
  compact: "Układ kompaktowy",
  show_controls: "Pokaż sterowanie",
  entities: "Nadpisania encji (rola: entity_id)",
};

export type Key = keyof typeof EN;

export function t(language: string | undefined, key: Key): string {
  return (language?.startsWith("pl") ? PL : EN)[key];
}
