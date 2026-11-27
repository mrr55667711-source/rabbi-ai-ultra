"""
HTML Decode Engine
------------------
HTML entities (``&amp;``, ``&#2319;``, ``&#x094d;`` ...) থেকে আসল টেক্সটে
রূপান্তর করার সব লজিক এখানে রাখা হয়েছে। bot.py শুধু Telegram handling করে।
"""

from __future__ import annotations

import html
import re
import unicodedata

# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------
_ENTITY_RE = re.compile(r"&(?:#\d{1,7}|#x[0-9a-fA-F]{1,6}|[a-zA-Z][a-zA-Z0-9]{1,31});")
_ESCAPED_RE = re.compile(r"\\(?:u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|U[0-9a-fA-F]{8}|[nrt\"'\\/])")
_PERCENT_RE = re.compile(r"(?:%[0-9a-fA-F]{2})+")

SUPPORTED_MODES = ("auto", "entities", "js", "unicode", "percent", "quotes")


# ---------------------------------------------------------------------------
# Individual decode steps
# ---------------------------------------------------------------------------
def decode_html_entities(text: str) -> str:
    """``&amp;`` ``&#2319;`` ``&#x094d;`` জাতীয় HTML entity ডিকোড করে।

    ``html.unescape`` কখনো double-encoded টেক্সটে অসম্পূর্ণ ফল দেয়,
    তাই যতক্ষণ পরিবর্তন হচ্ছে ততবার চালানো হয় (max 5 pass)।
    """
    previous = None
    for _ in range(5):
        if previous == text:
            break
        previous = text
        text = html.unescape(text)
    return text


def decode_js_escapes(text: str) -> str:
    r"""JavaScript/JSON escape (\n \t \" \u09A4 \x41) ডিকোড করে।"""
    def _replace(match: re.Match) -> str:
        token = match.group(0)
        try:
            return bytes(token, "utf-8").decode("unicode_escape")
        except UnicodeDecodeError:
            return token

    try:
        return _ESCAPED_RE.sub(_replace, text)
    except Exception:  # noqa: BLE001 - malicious input-এ ক্র্যাশ করা যাবে না
        return text


def decode_unicode_escapes(text: str) -> str:
    r"""শুধু ``\uXXXX`` / ``\xXX`` sequence গুলো আলাদাভাবে ডিকোড করে।"""
    def _u(match: re.Match) -> str:
        try:
            return chr(int(match.group(1), 16))
        except ValueError:
            return match.group(0)

    def _x(match: re.Match) -> str:
        try:
            return chr(int(match.group(1), 16))
        except ValueError:
            return match.group(0)

    text = re.sub(r"\\u([0-9a-fA-F]{4})", _u, text)
    text = re.sub(r"\\x([0-9a-fA-F]{2})", _x, text)
    return text


def decode_percent_encoding(text: str) -> str:
    """URL percent-encoding (``%E0%A6%86``) ডিকোড করে।"""
    def _replace(match: re.Match) -> str:
        token = match.group(0)
        try:
            return bytes.fromhex(token.replace("%", "")).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            return token

    return _PERCENT_RE.sub(_replace, text)


def smart_quotes(text: str) -> str:
    """``&quot;`` ``&apos;`` ``&#39;`` জাতীয় quote entity টেক্সটে রূপান্তর করে।"""
    replacements = {
        "&quot;": '"',
        "&#34;": '"',
        "&#x22;": '"',
        "&apos;": "'",
        "&#39;": "'",
        "&#x27;": "'",
        "&ldquo;": "\u201c",
        "&rdquo;": "\u201d",
        "&lsquo;": "\u2018",
        "&rsquo;": "\u2019",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text


# ---------------------------------------------------------------------------
# Auto pipeline
# ---------------------------------------------------------------------------
def decode_auto(text: str) -> tuple[str, list[str]]:
    """সব ধাপ ক্রমান্বয়ে প্রয়োগ করে।

    Returns:
        (decoded_text, applied_steps)
    """
    applied: list[str] = []
    steps = (
        ("html_entities", decode_html_entities),
        ("js_escapes", decode_js_escapes),
        ("percent_encoding", decode_percent_encoding),
    )
    for name, func in steps:
        output = func(text)
        if output != text:
            applied.append(name)
            text = output
    return text, applied


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def decode(text: str, mode: str = "auto") -> tuple[str, list[str]]:
    """ইউজার ইনপুট ডিকোড করে (decoded_text, applied_steps) রিটার্ন করে।

    Raises:
        ValueError: ইনপুট খালি হলে অথবা mode অজানা হলে।
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("টেক্সট খালি রাখা যাবে না।")

    if len(text) > 50_000:
        raise ValueError("টেক্সট অনেক বড় (সর্বোচ্চ ৫০,০০০ অক্ষর)।")

    mode = (mode or "auto").lower()
    if mode not in SUPPORTED_MODES:
        raise ValueError(f"অজানা মোড: {mode}")

    if mode == "auto":
        return decode_auto(text)

    funcs = {
        "entities": decode_html_entities,
        "js": decode_js_escapes,
        "unicode": decode_unicode_escapes,
        "percent": decode_percent_encoding,
        "quotes": smart_quotes,
    }
    decoded = funcs[mode](text)
    applied = [mode] if decoded != text else []
    return decoded, applied


def find_entities(text: str) -> list[str]:
    """ইনপুটে থাকা সব অনন্য HTML entity লিস্ট আকারে দেয়।"""
    seen: list[str] = []
    for token in _ENTITY_RE.findall(text):
        if token not in seen:
            seen.append(token)
    return seen


def describe(text: str) -> dict:
    """ইনপুট টেক্সটের বিশ্লেষণ রিপোর্ট দেয়।"""
    unique_entities = find_entities(text)
    total_matches = len(_ENTITY_RE.findall(text))
    return {
        "length": len(text),
        "lines": text.count("\n") + 1,
        "entity_count": total_matches,
        "unique_entity_count": len(unique_entities),
        "entities": unique_entities[:15],
        "has_js_escape": bool(_ESCAPED_RE.search(text)),
        "has_percent": bool(_PERCENT_RE.search(text)),
        "is_likely_encoded": bool(unique_entities) or bool(_ESCAPED_RE.search(text))
        or bool(_PERCENT_RE.search(text)),
        "char_names": _char_names(text),
    }


def _char_names(text: str, limit: int = 12) -> list[str]:
    """প্রথম কয়েকটি অক্ষরের unicode নাম (debug/verify-এর জন্য)।"""
    names: list[str] = []
    for char in text[:limit]:
        if char.strip() == "" and char not in "\n\t":
            continue
        try:
            names.append(f"U+{ord(char):04X} {unicodedata.name(char, '<?>')}")
        except ValueError:
            names.append(f"U+{ord(char):04X} <control>")
    return names


def to_plain_text(decoded: str) -> str:
    """HTML থেকে শুধু দৃশ্যমান টেক্সট বের করে।

    ক্রম গুরুত্বপূর্ণ: আগে entity ডিকোড করতে হবে, নাহলে ``&lt;b&gt;``
    এখনো লুকানো থাকে এবং ট্যাগ-স্ট্রিপিং regex কোনো ট্যাগ খুঁজে পায় না।
    """
    text = decode_html_entities(decoded)          # step 1: &lt;b&gt; -> <b>
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)      # step 2: এখন সত্যিকারের ট্যাগ strip
    text = decode_html_entities(text)             # step 3: ভিতরের বাকি entity
    text = text.replace("\xa0", " ")              # nbsp -> সাধারণ স্পেস
    return re.sub(r"[ \t]{2,}", " ", text).strip()
