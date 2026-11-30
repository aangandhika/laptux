"""Translations.

Uses standard gettext `.mo` catalogs when they are installed. When running from
a source checkout (or when `msgfmt` was not available at install time) it reads
the `.po` files directly, so contributors can test a translation without a
build step.
"""

from __future__ import annotations

import gettext
import os

from . import paths

DOMAIN = "lenovo-control"
# Offered in the app, in their own names. English is the default.
# Indonesian, then the world's most spoken languages (Ethnologue 2025) plus Thai,
# one variant each (no Malay next to Indonesian, no British next to US English).
LANGUAGES = {
    "en": "English",
    "id": "Bahasa Indonesia",
    "zh_CN": "中文（简体）",
    "hi": "हिन्दी",
    "es": "Español",
    "fr": "Français",
    "ar": "العربية",
    "bn": "বাংলা",
    "pt": "Português",
    "ru": "Русский",
    "ur": "اردو",
    "de": "Deutsch",
    "ja": "日本語",
    "tr": "Türkçe",
    "vi": "Tiếng Việt",
    "ko": "한국어",
    "th": "ไทย",
}
DEFAULT_LANGUAGE = "en"
RTL_LANGUAGES = {"ar", "fa", "he", "ur"}

_catalog: gettext.NullTranslations = gettext.NullTranslations()
_active_language = "en"


def N_(message: str) -> str:
    """Mark a string for translation without translating it yet."""
    return message


def _(message: str) -> str:
    return _catalog.gettext(message)


def active_language() -> str:
    return _active_language


def is_rtl(language: str | None = None) -> bool:
    return (language or _active_language).split("_")[0] in RTL_LANGUAGES


class _PoTranslations(gettext.NullTranslations):
    def __init__(self, messages: dict[str, str]):
        super().__init__()
        self._messages = messages

    def gettext(self, message: str) -> str:  # noqa: D401
        return self._messages.get(message) or message


def _unquote(text: str) -> str:
    text = text.strip()
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        text = text[1:-1]
    out, i = [], 0
    escapes = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            out.append(escapes.get(text[i + 1], text[i + 1]))
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def parse_po(path: str) -> dict[str, str]:
    """Minimal .po reader (msgid/msgstr, multi-line strings, fuzzy entries skipped)."""
    messages: dict[str, str] = {}
    entry: dict = {"msgid": None, "msgstr": None, "fuzzy": False}
    field = None

    def finish():
        nonlocal entry, field
        if entry["msgid"] and entry["msgstr"] and not entry["fuzzy"]:
            messages[entry["msgid"]] = entry["msgstr"]
        entry = {"msgid": None, "msgstr": None, "fuzzy": False}
        field = None

    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            line = raw.strip()
            if not line:
                continue
            if line.startswith("#"):
                if field == "msgstr":
                    finish()
                if line.startswith("#,") and "fuzzy" in line:
                    entry["fuzzy"] = True
                continue
            if line.startswith("msgid "):
                if field == "msgstr":
                    finish()
                entry["msgid"], field = _unquote(line[6:]), "msgid"
            elif line.startswith("msgstr "):
                entry["msgstr"], field = _unquote(line[7:]), "msgstr"
            elif line.startswith('"') and field in ("msgid", "msgstr"):
                entry[field] = (entry[field] or "") + _unquote(line)
    finish()
    return messages


def _wanted_languages(override: str | None) -> list[str]:
    """Language codes to try, best first.

    `None`/"" means the default (English). "system" follows LANGUAGE/LC_*/LANG.
    """
    if not override:
        return [DEFAULT_LANGUAGE]
    if override != "system":
        aliases = {"zh": "zh_CN", "zh_Hans": "zh_CN", "pt_BR": "pt", "pt_PT": "pt"}
        return [aliases.get(override, override), override.split("_")[0]]
    langs: list[str] = []
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(var)
        if not value:
            continue
        for part in value.split(":"):
            code = part.split(".")[0].split("@")[0]
            if code and code not in ("C", "POSIX"):
                langs.append(code)
                langs.append(code.split("_")[0])
        if var != "LANGUAGE":
            break
    return langs or ["en"]


def _canonical(code: str) -> str:
    """Map locale codes such as id_ID or zh onto the codes in LANGUAGES."""
    if code in LANGUAGES:
        return code
    base = code.split("_")[0]
    return next((key for key in LANGUAGES if key.split("_")[0] == base), code)


def setup(language: str | None = None) -> str:
    """Load the catalog for `language` (a code from LANGUAGES, "system", or None for English).

    Returns the code actually used ("en" when nothing matches).
    """
    global _catalog, _active_language
    for code in _wanted_languages(language):
        if code.startswith("en"):
            break
        try:
            _catalog = gettext.translation(DOMAIN, paths.LOCALEDIR, languages=[code])
            _active_language = _canonical(code)
            return _active_language
        except (OSError, FileNotFoundError):
            pass
        po_file = os.path.join(paths.PO_DIR, f"{code}.po")
        if os.path.exists(po_file):
            _catalog = _PoTranslations(parse_po(po_file))
            _active_language = _canonical(code)
            return _active_language
    _catalog, _active_language = gettext.NullTranslations(), "en"
    return "en"
