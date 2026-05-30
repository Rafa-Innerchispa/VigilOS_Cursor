export type AppLang = "es" | "en";

const LANG_KEY = "vigilos_lang";

export function loadLang(): AppLang {
  const v = localStorage.getItem(LANG_KEY);
  return v === "en" ? "en" : "es";
}

export function saveLang(lang: AppLang): void {
  localStorage.setItem(LANG_KEY, lang);
  window.dispatchEvent(new CustomEvent("vigilos-lang-change", { detail: lang }));
}

/** Ecuador (GMT-5) */
export function formatFechaGuayaquil(iso: string | Date): string {
  const d = typeof iso === "string" ? new Date(iso) : iso;
  return d.toLocaleString("es-EC", {
    timeZone: "America/Guayaquil",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

export const PAISES: string[] = [
  "Ecuador",
  "Colombia",
  "Perú",
  "Venezuela",
  "Argentina",
  "Chile",
  "Bolivia",
  "Brasil",
  "Paraguay",
  "Uruguay",
  "México",
  "Estados Unidos",
  "España",
  "Francia",
  "Alemania",
  "Italia",
  "Reino Unido",
  "Canadá",
  "China",
  "Japón",
  "India",
  "Cuba",
  "República Dominicana",
  "Panamá",
  "Costa Rica",
  "Honduras",
  "Guatemala",
  "El Salvador",
  "Nicaragua",
  "Puerto Rico",
  "Portugal",
  "Rusia",
  "Ucrania",
  "Australia",
  "Otros",
];

export function filtrarPaises(query: string): string[] {
  const q = query.trim().toLowerCase();
  if (!q) return PAISES.slice(0, 12);
  return PAISES.filter((p) => p.toLowerCase().includes(q)).slice(0, 15);
}
