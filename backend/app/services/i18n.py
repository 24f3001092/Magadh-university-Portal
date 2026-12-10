import json
import os

_LOCALES = {}


def _load():
    if _LOCALES:
        return
    base = os.path.join(os.path.dirname(os.path.dirname(__file__)), "locales")
    for lang in ("en", "hi"):
        path = os.path.join(base, f"{lang}.json")
        with open(path, encoding="utf-8") as fh:
            _LOCALES[lang] = json.load(fh)


def translate(key: str, lang: str = "en") -> str:
    _load()
    table = _LOCALES.get(lang) or _LOCALES["en"]
    value = table.get(key)
    if value is None:
        value = _LOCALES["en"].get(key, key)
    return value


def available_languages():
    return ("en", "hi")
