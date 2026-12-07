// Site brand name, editable in Admin → Dashboard ("Nome do site").
// Source: the `app_name` site text (pt / br / en).
export const BRAND_DEFAULTS = { pt: "NATALMÁTICO", en: "X-MATHS Challenge" };

const plain = (v) => {
  if (!v) return "";
  const d = document.createElement("div");
  d.innerHTML = String(v);
  return (d.textContent || "").replace(/\s+/g, " ").trim();
};

export function brandName(texts, lang = "pt") {
  const e = (texts && texts.app_name) || {};
  if (lang === "en") return plain(e.en) || BRAND_DEFAULTS.en;
  if (lang === "br") return plain(e.br) || plain(e.pt) || BRAND_DEFAULTS.pt;
  return plain(e.pt) || BRAND_DEFAULTS.pt;
}
