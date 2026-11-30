"""Rule-based intent parser for en / hi / mr / Hinglish. Pure Python, no LLM.
Order of precedence: reminder (if a time was heard) > BP > sugar > took-medicine > list > unknown."""
import re
from dataclasses import dataclass, field

from .textnorm import normalize, rx


@dataclass
class Intent:
    name: str
    data: dict = field(default_factory=dict)


# ---- vocabulary -----------------------------------------------------------------------------
_MED = rx(
    r"(?:medicine|medication|meds?|pills?|tablets?|capsules?|dawa|dawai|dava|davai|goli|gholi|golya|"
    r"aushadh|aushad|ausadh)\w*|दवा\S*|गोली\S*|गोळ\S*|औषध\S*|टैबलेट\S*|कैप्सूल\S*"
)
_TAKE = rx(
    r"took|taken|had|ate|swallowed|li|liya|le\s+li\w*|le\s+liya|le\s+chuk[ai]|kha\s+li\w*|khaa\s+li\w*|"
    r"kha\s+liya|khayi|ghetl\w*|ghetal\w*|khall\w*|"
    r"ली|लिया|ले\s+ली\S*|ले\s+लिया|ले\s+चुका|ले\s+चुकी|खा\s+ली\S*|खा\s+लिया|खाई|खाया|"
    r"घेतल\S*|घेतले\S*|खाल्ल\S*"
)
_TAKE_ANY = rx(r"take|lena|leta|leti|ghet\w*|ghyay\w*|घेत\S*|घ्या\S*|लेना|लेता|लेती")
_NEG = rx(r"not|didnt|dont|havent|never|no|nahi|nahin|nhi|nahee|नहीं|नही|नाही|नाहीं")
_BPW = rx(r"bp|b\s+p|blood\s+pressure|pressure|बीपी|बी\s+पी|ब्लड\s+प्रेशर|प्रेशर|रक्तदाब|रक्तचाप|raktdab\w*|raktachap\w*")
_SUGARW = rx(r"sugar|shugar|glucose|sakhar\w*|shakkar\w*|शुगर|साखर\S*|शक्कर|ग्लूकोज")
_REMW = rx(
    r"remind\w*|reminder|alarm|(?:yaad|yad)\s+dila\w*|याद\s+दिला\S*|आठवण\S*|athvan\w*|aathvan\w*|aathavan\w*|smaran\w*"
)

_BP_PAIR = re.compile(r"(?<!\d)(\d{2,3})(?:\s*/\s*|\s+(?:by|over|upon|on|bata|batta|bay|baay|bai|var|war|par|per|and|aur|ani|"
                      r"बाय|बटा|बटे|ऑन|वर|पर|ओवर|और|आणि)\s+|\s+)(\d{2,3})(?!\d)")
_SLASH_PAIR = re.compile(r"(?<!\d)(\d{2,3})/(\d{2,3})(?!\d)")
_NUM = re.compile(r"(?<!\d)(\d{2,3})(?!\d)")
_TIME = re.compile(r"(?<![\d:.])(\d{1,2})(?:[:.](\d{2}))?(?![\d:.])")

_AM = {"am", "a", "subah", "subha", "morning", "savere", "सुबह", "सवेरे", "सकाळी", "पहाटे", "pahate", "sakali", "sakal"}
_PM = {"pm", "p", "shaam", "sham", "saam", "शाम", "evening", "dopahar", "dophar", "दोपहर", "दुपारी", "dupari",
       "afternoon", "संध्याकाळी", "sandhyakali", "sanj", "सायंकाळी", "afternoon"}
_NIGHT = {"raat", "raatri", "rat", "रात", "रात्री", "रात्रि", "night"}
_WORD_NUM = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "ek": 1, "teen": 3, "char": 4, "paanch": 5, "panch": 5, "chhe": 6, "saat": 7,
    "aath": 8, "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "don": 2, "pach": 5, "saha": 6, "daha": 10,
    "akra": 11, "bara": 12, "एक": 1, "तीन": 3, "चार": 4, "पांच": 5, "पाच": 5, "छह": 6, "सहा": 6, "सात": 7,
    "आठ": 8, "नौ": 9, "नऊ": 9, "दस": 10, "दहा": 10, "ग्यारह": 11, "अकरा": 11, "बारह": 12, "बारा": 12, "दोन": 2,
}


def _plausible_bp(sys_: int, dia: int) -> bool:
    return 70 <= sys_ <= 250 and 40 <= dia <= 150 and sys_ > dia


def _parse_bp(norm: str) -> Intent | None:
    has_word = bool(_BPW.search(norm))
    m = _BP_PAIR.search(norm) if has_word else _SLASH_PAIR.search(norm)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        if _plausible_bp(a, b):
            return Intent("log_bp", {"systolic": a, "diastolic": b})
        return Intent("bp_unclear")
    return Intent("bp_unclear") if has_word else None


def _parse_sugar(norm: str) -> Intent | None:
    if not _SUGARW.search(norm):
        return None
    for m in _NUM.finditer(norm):
        v = int(m.group(1))
        if 30 <= v <= 600:
            return Intent("log_sugar", {"value": v})
    return Intent("sugar_unclear")


def _to_24h(hour: int, minute: int, tokens: list[str]) -> str | None:
    if hour > 23 or minute > 59:
        return None
    toks = set(tokens)
    if toks & _AM:
        hour = hour % 12
    elif toks & _NIGHT:
        hour = 0 if hour == 12 else (hour if hour <= 4 else hour % 12 + 12)
    elif toks & _PM:
        hour = hour % 12 + 12
    elif hour <= 12:
        if 1 <= hour <= 6:
            hour += 12  # "remind me at 5" -> evening is the likelier meaning
        elif hour == 12:
            hour = 12
    return f"{hour:02d}:{minute:02d}"


def _parse_reminder_time(norm: str) -> str | None:
    tokens = norm.split()
    # "a m"/"p m" can arrive split
    joined = norm.replace("a m", "am").replace("p m", "pm")
    toks = joined.split()
    m = _TIME.search(joined)
    if m:
        return _to_24h(int(m.group(1)), int(m.group(2) or 0), toks)
    for i, tok in enumerate(toks):
        if tok in _WORD_NUM:
            prev_tok = toks[i - 1] if i else ""
            next_tok = toks[i + 1] if i + 1 < len(toks) else ""
            if prev_tok in {"at", "ko", "la", "par", "ला", "पर"} or next_tok in (_AM | _PM | _NIGHT | {
                "baje", "baj", "bje", "vajta", "vajata", "वाजता", "बजे", "o", "oclock"}):
                return _to_24h(_WORD_NUM[tok], 0, toks)
    return None


def parse_intent(text: str) -> Intent:
    norm = normalize(text)
    if not norm:
        return Intent("unknown")

    has_rem = bool(_REMW.search(norm))
    if has_rem:
        hhmm = _parse_reminder_time(norm)
        if hhmm:
            return Intent("set_reminder", {"time": hhmm})

    bp = _parse_bp(norm)
    if bp:
        return bp
    sugar = _parse_sugar(norm)
    if sugar:
        return sugar

    has_med = bool(_MED.search(norm))
    if has_med and _NEG.search(norm) and (_TAKE.search(norm) or _TAKE_ANY.search(norm)):
        return Intent("not_taken")  # never log a dose the person said they did NOT take
    if has_med and _TAKE.search(norm):
        return Intent("take_medicine")

    if has_rem:
        return Intent("reminder_unclear")
    if has_med:
        return Intent("list_medicines")
    return Intent("unknown")
