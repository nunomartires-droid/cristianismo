"""Site brand name (e.g. NATALMÁTICO / X-MATHS Challenge), editable in Admin.

Source of truth: the `app_name` key in `site_texts` (pt / br / en), which is
also what the public header shows. A small in-process cache lets sync code
(email builders, PDF drawing) read the name without awaiting the DB. The cache
is refreshed at startup, whenever site texts are (re)loaded, and on save.
"""
import re
import html as _html

DEFAULT_PT = "NATALMÁTICO"
DEFAULT_EN = "X-MATHS Challenge"

# Literal default spellings that get swapped for the configured name.
_PT_LITERALS = ["NATALMÁTICO", "NATALMATICO", "Natalmático", "Natalmatico"]
_EN_LITERALS = ["X-MATHS Challenge", "X-MATHS", "X-Maths"]

_cache = {"pt": DEFAULT_PT, "en": DEFAULT_EN, "br": ""}


def _plain(v: str) -> str:
    s = re.sub(r"<[^>]+>", "", v or "")
    s = _html.unescape(s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def set_from_texts(texts: dict) -> None:
    """texts = {key: {pt, en, br}} as produced by routers.texts._load_texts."""
    d = (texts or {}).get("app_name") or {}
    set_values(d.get("pt"), d.get("en"), d.get("br"))


def set_values(pt=None, en=None, br=None) -> None:
    _cache["pt"] = _plain(pt) or DEFAULT_PT
    _cache["en"] = _plain(en) or DEFAULT_EN
    _cache["br"] = _plain(br)


def brand(lang: str = "pt") -> str:
    lg = (lang or "pt").lower()
    if lg == "en":
        return _cache["en"]
    if lg in ("br", "pt-br", "pt_br"):
        return _cache["br"] or _cache["pt"]
    return _cache["pt"]


def apply(text: str, lang: str = "pt", name: str = None) -> str:
    """Replace the default brand spellings in `text` with the configured name
    (or with `name`, used by the Admin preview before saving)."""
    if not text:
        return text
    name = _plain(name) if name else brand(lang)
    lits = _EN_LITERALS if (lang or "pt").lower() == "en" else _PT_LITERALS
    if (lang or "pt").lower() == "en":
        if name == DEFAULT_EN:
            return text
    elif name == DEFAULT_PT:
        return text
    # Single regex pass, longest spelling first, so a new name that contains an
    # old spelling (e.g. "X-MATHS Pro") is never replaced twice.
    pat = "|".join(re.escape(x) for x in sorted(lits, key=len, reverse=True))
    return re.sub(pat, lambda _m: name, text)


def all_names() -> dict:
    return dict(_cache)


def ascii_brand(lang: str = "pt") -> str:
    """Accent-free upper-case name for payment provider descriptions."""
    import unicodedata
    s = unicodedata.normalize("NFKD", brand(lang)).encode("ascii", "ignore").decode()
    return s.upper().strip() or "NATALMATICO"
