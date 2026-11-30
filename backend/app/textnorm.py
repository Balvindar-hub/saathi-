"""Text normalisation shared by the safety layer and the intent parser.
Pure Python: no third-party imports."""
import re
import unicodedata

_DEV_DIGITS = {chr(0x966 + i): str(i) for i in range(10)}


def fold(s: str) -> str:
    """NFC, lowercase, drop nukta/ZWJ, chandrabindu -> anusvara (so 'में'/'मैं', 'साँस'/'सांस' agree)."""
    s = unicodedata.normalize("NFC", s).lower()
    return (
        s.replace("\u093c", "").replace("\u0901", "\u0902")
        .replace("\u200d", "").replace("\u200c", "")
    )


def normalize(text: str) -> str:
    """Lowercase, ASCII digits, punctuation -> spaces. Keeps / : . between digits (150/95, 8:30)."""
    text = fold(text or "")
    out: list[str] = []
    n = len(text)
    for i, ch in enumerate(text):
        if ch in _DEV_DIGITS:
            out.append(_DEV_DIGITS[ch])
        elif ch in "'\u2019`":
            continue  # can't -> cant, I'm -> im
        elif unicodedata.category(ch)[0] in "LNM":
            out.append(ch)
        elif ch in "/:." and 0 < i < n - 1 and text[i - 1].isdigit() and text[i + 1].isdigit():
            out.append(ch)
        else:
            out.append(" ")
    return " ".join("".join(out).split())


_B = r"(?<!\S)"  # token boundaries that also work for Devanagari (\b does not)
_E = r"(?!\S)"


def _fold_pattern(s: str) -> str:
    """Like fold() but WITHOUT lowercasing: lowercasing would turn the regex escape \\S into \\s."""
    s = unicodedata.normalize("NFC", s)
    return (
        s.replace("\u093c", "").replace("\u0901", "\u0902")
        .replace("\u200d", "").replace("\u200c", "")
    )


def rx(pattern: str) -> re.Pattern:
    """Compile a pattern that must match whole whitespace-separated tokens. Write patterns in lowercase."""
    return re.compile(_B + "(?:" + _fold_pattern(pattern) + ")" + _E)
