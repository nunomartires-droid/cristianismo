"""PT -> EN sync + AI translation for the bilingual Home configuration.

Walks settings / side-button / text documents, copies non-logo media assets
PT -> EN, and collects text fields to be AI-translated (Portuguese -> English).
Logo images and language-specific PDFs are preserved on the EN side.
"""
import os
import re
import json
import asyncio

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")

ASSET_HINTS = ("path", "pdf", "image", "music", "audio")

SYSTEM_MSG = (
    "You are a professional PT->EN translator for a Christmas-themed maths quiz "
    "website for children aged 7-12 (brand: NATALMÁTICO / X-MATHS Challenge). "
    "Translate each Portuguese string into natural, concise, friendly English. "
    "Keep it kid-friendly and keep the same tone/length where possible. "
    "PRESERVE exactly: emojis, line breaks, HTML tags, markdown, and any "
    "placeholders like {name}, {n}, %s, <b>...</b>. Do NOT translate brand names, "
    "URLs, emails, or numbers. Do not add quotes or explanations."
)


def _is_asset_key(k: str) -> bool:
    kl = k.lower()
    return any(h in kl for h in ASSET_HINTS)


def _preserve_asset(key: str, parent_key: str) -> bool:
    """Logo images and PDFs are language-specific -> keep the EN value as-is."""
    s = (str(key) + " " + str(parent_key or "")).lower()
    return "logo" in s or "pdf" in s


def collect_translatable(doc: dict, parent_key: str = ""):
    """Mutates `doc` in place: copies non-preserved media assets PT->EN.
    Returns a list of (node, en_key, pt_value) tuples whose EN text must be
    AI-translated and written back into `node[en_key]`.
    """
    items = []

    def walk(node, pkey):
        if isinstance(node, dict):
            for k in list(node.keys()):
                v = node.get(k)
                if isinstance(v, (dict, list)):
                    walk(v, k)
                    continue
                if not isinstance(k, str) or k.endswith("_en"):
                    continue
                if k.endswith("_pt"):
                    en = k[:-3] + "_en"
                    is_asset = _is_asset_key(k)
                elif _is_asset_key(k) and (k + "_en") in node:
                    en = k + "_en"
                    is_asset = True
                else:
                    continue
                if is_asset:
                    if not _preserve_asset(k, pkey) and v not in (None, ""):
                        node[en] = v
                else:
                    if isinstance(v, str) and v.strip():
                        items.append((node, en, v))
        elif isinstance(node, list):
            for it in node:
                walk(it, pkey)

    walk(doc, parent_key)
    return items


def _parse_json_array(text: str, expected: int):
    if not text:
        return [None] * expected
    m = re.search(r"\[.*\]", text, re.DOTALL)
    raw = m.group(0) if m else text
    try:
        arr = json.loads(raw)
        if isinstance(arr, list):
            arr = [str(x) if x is not None else None for x in arr]
            if len(arr) < expected:
                arr += [None] * (expected - len(arr))
            return arr[:expected]
    except Exception:
        pass
    return [None] * expected


async def _translate_chunk(strings):
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id="i18n-sync",
        system_message=SYSTEM_MSG,
    ).with_model("anthropic", "claude-sonnet-4-6")
    prompt = (
        "Translate each Portuguese string in this JSON array to English. "
        "Return ONLY a JSON array of strings, exactly the same length and order, "
        "no extra text.\n\n" + json.dumps(strings, ensure_ascii=False)
    )
    resp = await chat.send_message(UserMessage(text=prompt))
    if not isinstance(resp, str):
        resp = str(resp)
    return _parse_json_array(resp, len(strings))


async def translate_strings(strings):
    """Translate a list of PT strings -> EN, preserving order & length.
    Empty strings are returned unchanged. On failure, falls back to the PT text.
    """
    if not strings:
        return []
    uniq = []
    seen = set()
    for s in strings:
        if isinstance(s, str) and s.strip() and s not in seen:
            seen.add(s)
            uniq.append(s)
    translated = {}
    CHUNK = 50
    for i in range(0, len(uniq), CHUNK):
        chunk = uniq[i:i + CHUNK]
        try:
            arr = await _translate_chunk(chunk)
        except Exception:
            arr = [None] * len(chunk)
        for src, tr in zip(chunk, arr):
            translated[src] = tr if (tr and str(tr).strip()) else src
    out = []
    for s in strings:
        if isinstance(s, str) and s.strip():
            out.append(translated.get(s, s))
        else:
            out.append(s)
    return out
