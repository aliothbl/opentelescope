import en from "./en.json";
import es from "./es.json";
import ptBr from "./pt-br.json";

export const LANGS = ["pt-br", "es", "en"] as const;
export type Lang = (typeof LANGS)[number];
export type Key = keyof typeof en;

/** Label in the language switcher and value of `<html lang>` / `hreflang`. */
export const LANG_INFO: Record<Lang, { label: string; name: string; tag: string }> = {
  "pt-br": { label: "PT", name: "Português", tag: "pt-BR" },
  es: { label: "ES", name: "Español", tag: "es" },
  en: { label: "EN", name: "English", tag: "en" },
};

const TEXTS: Record<Lang, Partial<Record<Key, string>>> = { "pt-br": ptBr, es, en };

/** The text of `key` in `lang`, or in English when it is missing. */
export const t = (lang: Lang, key: Key): string => TEXTS[lang][key] || en[key];
