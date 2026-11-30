from app.intent import parse_intent


def names(phrases):
    return {p: parse_intent(p).name for p in phrases}


def test_took_medicine_in_all_languages():
    phrases = ["I took my medicine", "mi goli ghetli", "dawa le li", "मैंने दवा ले ली", "मी गोळी घेतली",
               "मी औषध घेतले", "goli kha li", "दवाई खा ली", "maine dawa li"]
    assert all(v == "take_medicine" for v in names(phrases).values()), names(phrases)


def test_negated_medicine_is_never_logged_as_taken():
    for p in ["I did not take my medicine", "dawa nahi li", "mi goli ghetli nahi"]:
        assert parse_intent(p).name == "not_taken", p


def test_bp_parsing_variants():
    for p in ["BP 150 by 95", "bp 150/95", "बीपी 150 बटा 95", "बीपी १५० बाय ९५", "बीपी 150 वर 95", "blood pressure 150 over 95"]:
        intent = parse_intent(p)
        assert intent.name == "log_bp" and intent.data == {"systolic": 150, "diastolic": 95}, p


def test_bp_without_two_numbers_is_unclear_not_saved():
    assert parse_intent("bp 150").name == "bp_unclear"
    assert parse_intent("bp 95 by 150").name == "bp_unclear"  # upper must be higher than lower


def test_sugar_parsing():
    for p in ["sugar 140", "शुगर 140", "साखर 140", "sugar level hai 140"]:
        assert parse_intent(p).data == {"value": 140}, p


def test_reminder_times():
    cases = {"remind me at 8 PM": "20:00", "रात 8 बजे याद दिलाना": "20:00", "रात्री 8 वाजता आठवण करा": "20:00",
             "remind me at 8:30 am": "08:30", "subah 7 baje yaad dilana": "07:00", "remind me at eight pm": "20:00"}
    for phrase, expected in cases.items():
        intent = parse_intent(phrase)
        assert intent.name == "set_reminder" and intent.data["time"] == expected, phrase


def test_list_and_unknown():
    for p in ["what are my medicines today", "aaj ki dawa batao", "आजची औषधे"]:
        assert parse_intent(p).name == "list_medicines", p
    assert parse_intent("hello there").name == "unknown"
    assert parse_intent("").name == "unknown"
