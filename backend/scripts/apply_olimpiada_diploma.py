"""Apply the "Olimpíada" diploma template to all 4 tiers × 3 languages.

Background: cream paper, blue double border, golden laurels and the olympiad
emblem at the top (natalmatico/images/571ceb43-...jpg). Six text fields use
the site fonts (Dosis / Lexend) and the theme colours; the tier line is
coloured per tier. The "Diplomas ativos" toggle and thresholds are kept as
they are. The previous config is backed up once to
site_config {_id: "diplomas_v2_backup_pre_olimpiada"}; --restore puts it back.

Usage: python scripts/apply_olimpiada_diploma.py [--restore]
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

from diploma_v2 import default_config, default_overlay, TIERS  # noqa: E402

TEMPLATE = "natalmatico/images/631727b5-4c93-49c9-8541-b0cb5669523e.jpg"
DOC_ID = "diploma_v2"
BACKUP_ID = "diploma_v2_backup_pre_olimpiada"

INK, BLUE, TEXT = "#0E2A47", "#10609F", "#3B4A5C"
TIER_STYLE = {
    "diamond":  {"color": "#10609F", "pt": "DIAMANTE", "br": "DIAMANTE", "en": "DIAMOND"},
    "sapphire": {"color": "#3FA0D8", "pt": "SAFIRA",   "br": "SAFIRA",   "en": "SAPPHIRE"},
    "amethyst": {"color": "#8E5CC2", "pt": "AMETISTA", "br": "AMETISTA", "en": "AMETHYST"},
    "quartz":   {"color": "#F08A1C", "pt": "QUARTZO",  "br": "QUARTZO",  "en": "QUARTZ"},
}


def fields(tier: str, lang: str) -> list:
    t = TIER_STYLE[tier]
    if lang == "en":
        title, level, awarded = "CERTIFICATE", f"{t['en']} LEVEL", "Awarded to"
        line = "for taking part in {quiz}  ·  Time: {tempo_feito}  ·  Ranking: {ranking}"
    else:
        title, level, awarded = "DIPLOMA", f"NÍVEL {t[lang]}", "Atribuído a"
        line = "pela participação em {quiz}  ·  Tempo: {tempo_feito}  ·  Classificação: {ranking}"

    def f(text, font, size, color, y):
        return {"text": text, "font": font, "size": size, "color": color, "x": 0, "y": y, "align": "center"}

    return [
        f(title, "dosis-extrabold", 56, BLUE, 36.5),
        f(level, "lexend-semibold", 15, t["color"], 22.5),
        f(awarded, "lexend", 15, TEXT, 2.5),
        f("{nome}", "dosis-extrabold", 40, INK, -17.5),
        f("{escola}", "lexend", 17, TEXT, -33.5),
        f(line, "lexend", 12, TEXT, -50),
    ]


async def run(restore: bool):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    if restore:
        b = await db.site_config.find_one({"_id": BACKUP_ID})
        if not b:
            print("no backup")
            return
        b.pop("_id", None)
        await db.site_config.replace_one({"_id": DOC_ID}, {**b, "_id": DOC_ID}, upsert=True)
        print("restored")
        return
    cur = await db.site_config.find_one({"_id": DOC_ID})
    if not await db.site_config.find_one({"_id": BACKUP_ID}):
        bk = dict(cur or default_config())
        bk.pop("_id", None)
        await db.site_config.replace_one({"_id": BACKUP_ID}, {**bk, "_id": BACKUP_ID}, upsert=True)
        print("backup stored")
    cfg = dict(cur or default_config())
    cfg.pop("_id", None)
    cfg.setdefault("tiers", {})
    for tier in TIERS:
        cfg["tiers"].setdefault(tier, {})
        for lang in ("pt", "br", "en"):
            prev = (cfg["tiers"][tier].get(lang) or {})
            ov = {**default_overlay(), **(prev.get("overlay") or {})}
            # Signature / OFFICIAL seal sit just above the olive sprig.
            ov["x"], ov["y"] = 0, -72
            cfg["tiers"][tier][lang] = {"template_path": TEMPLATE, "fields": fields(tier, lang), "overlay": ov}
    await db.site_config.replace_one({"_id": DOC_ID}, {**cfg, "_id": DOC_ID}, upsert=True)
    print("olimpiada diploma applied; enabled =", cfg.get("enabled"))


if __name__ == "__main__":
    asyncio.run(run("--restore" in sys.argv))
