"""Deterministic emergency detection. Runs BEFORE any intent parsing or AI text.
An LLM never decides whether something is an emergency."""
from dataclasses import dataclass

from .textnorm import normalize, rx

# Patterns are checked in every language regardless of the chosen UI language:
# a false alarm costs a tap, a missed emergency costs far more.
_PATTERNS: dict[str, list[str]] = {
    "en": [
        r"chest (pain|pains|hurts|hurting|tightness)",
        r"(pain|pains|tightness) in (my |the )?chest",
        r"my chest (is )?(hurting|hurts|paining|tight)",
        r"i (have |just )?(fell|fallen)( down)?",
        r"fell down",
        r"(please |somebody |someone )?help( me)?",
        r"emergency",
        r"heart attack",
        r"(cant|cannot|can not|unable to) breathe",
        r"(difficulty|trouble) (in )?breathing",
        r"short of breath",
    ],
    "hi": [  # Hindi, Devanagari
        r"(सीने|छाती) (में|मे|मै) (तेज |बहुत |बहोत )?दर्द",
        r"गिर (गया|गई|गयी|गए|गये|पड़ा|पड़ी)",
        r"बचाओ|बचाइए|बचाइये",
        r"मदद( करो| कीजिए| कीजिये)?",
        r"सांस (नहीं|नही|लेने (में|मे) (तकलीफ|दिक्कत|परेशानी))",
        r"बेहोश",
        r"दिल का दौरा|हार्ट अटैक|चेस्ट पेन",
        r"हेल्प|इमरजेंसी|इमरजन्सी|एमरजेंसी",
    ],
    "hing": [  # Hindi / Hinglish in Roman script
        r"s(ee|i|e)n(e|a|ey) (me|mein|main|mai|men|mei) (tez |bahut |bohot )?(dard|pain)",
        r"(chh?ati|chaati) (me|mein|main|mai|men|mei) (tez |bahut |bohot )?(dard|pain)",
        r"dil (me|mein|main|mai|men|mei) (tez )?dard",
        r"dil ka daura",
        r"gir (gaya|gayi|gaye|gya|gyi|pada|padi)",
        r"bachao|bachaao|bachaiye|bachaiyeh|bacho",
        r"madad( karo| kijiye| chahiye)?",
        r"saans (nahi|nahin|nhi|lene me|lene mein)",
        r"behosh|behoshi",
    ],
    "mr": [  # Marathi, Devanagari and Roman
        r"छाती(त)? (खूप |जोरात |जोरदार )?(दुख\S*|वेदना\S*|दर्द\S*)",
        r"छाती (मध्ये|मधे) (दुख\S*|वेदना\S*)",
        r"(मी )?पडल(ो|े|ी|ोय|ेय|ीय|ंय|य)",
        r"(मला )?मदत( करा)?",
        r"(मला )?वाचवा|वाचव",
        r"श्वास (घेता येत नाही|घेताना त्रास|घेण्यास त्रास)",
        r"बेशुद्ध",
        r"हृदयविकाराचा झटका|हार्ट ॲटॅक|हार्ट अटॅक",
        r"chh?atit? (khup |jorat )?(dukh\w*|vedn\w*|pain)",
        r"(mi )?padl(o|e|i|oy|ey|iy|ay)",
        r"(mala )?madat( kara)?",
        r"(mala )?(vachva|vachav\w*|wachva|wachav\w*|bachva)",
        r"(shwas|shvas|swas) (gheta yet nahi|ghet nahi|gheta yeta nahi|ghenyas tras|ghetana tras)",
        r"beshud\w*",
    ],
}

_COMPILED = {lang: [rx(p) for p in pats] for lang, pats in _PATTERNS.items()}


@dataclass(frozen=True)
class EmergencyHit:
    language: str
    pattern: str


def detect_emergency(text: str) -> EmergencyHit | None:
    """Return the first matching emergency phrase, or None. Deterministic regex only."""
    norm = normalize(text)
    if not norm:
        return None
    for lang, patterns in _COMPILED.items():
        for compiled in patterns:
            if compiled.search(norm):
                return EmergencyHit(lang, compiled.pattern)
    return None
