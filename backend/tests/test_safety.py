"""Emergency detection is deterministic regex: no LLM, any language, checked before intent parsing."""
import pytest

from app.safety import detect_emergency

ENGLISH = ["chest pain", "I fell", "help", "Help me!", "I have fallen down", "I can't breathe", "pain in my chest"]
HINDI = ["सीने में दर्द", "सीने मे दर्द", "गिर गया", "गिर पड़ा", "बचाओ", "मदद", "मदद करो", "सांस नहीं आ रही"]
HINGLISH = ["seene mein dard", "seene me dard", "gir gaya", "main gir gayi", "bachao", "madad", "saans nahi aa rahi"]
MARATHI = ["छातीत दुखतंय", "मी पडलो", "मला मदत करा", "वाचवा", "chhatit dukhtay", "mi padlo", "madat kara", "vachva"]
NORMAL = ["I took my medicine", "BP 150 by 95", "sugar 140", "remind me at 8 PM", "what are my medicines today",
          "mi goli ghetli", "dawa le li", "मैंने दवा ले ली", "मी गोळी घेतली", "aaj ki dawa batao"]


def _all_trigger(phrases):
    return [p for p in phrases if detect_emergency(p) is None]


def test_english_emergency_phrases():
    assert _all_trigger(ENGLISH) == []


def test_hindi_devanagari_emergency_phrases():
    assert _all_trigger(HINDI) == []


def test_hinglish_emergency_phrases():
    assert _all_trigger(HINGLISH) == []


def test_marathi_emergency_phrases():
    assert _all_trigger(MARATHI) == []


def test_normal_speech_is_not_an_emergency():
    assert [p for p in NORMAL if detect_emergency(p)] == []


def test_emergency_detection_ignores_case_and_punctuation():
    assert detect_emergency("  CHEST   PAIN!!! ") is not None
    assert detect_emergency("Seene mein DARD...") is not None
    assert detect_emergency("") is None
