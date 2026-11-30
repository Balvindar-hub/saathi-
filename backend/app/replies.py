"""Template replies in 4 languages. Deterministic, no AI. Devanagari for hi/mr, Roman for hing."""
from .config import norm_lang

LABELS = {
    "@morning": {"en": "Morning medicine", "hi": "सुबह की दवा", "mr": "सकाळचे औषध", "hing": "Subah ki dawa"},
    "@afternoon": {"en": "Afternoon medicine", "hi": "दोपहर की दवा", "mr": "दुपारचे औषध", "hing": "Dopahar ki dawa"},
    "@night": {"en": "Night medicine", "hi": "रात की दवा", "mr": "रात्रीचे औषध", "hing": "Raat ki dawa"},
    "@reminder": {"en": "Reminder", "hi": "रिमाइंडर", "mr": "रिमाइंडर", "hing": "Reminder"},
}

TAKEN_WORD = {"en": "taken", "hi": "ली गई", "mr": "घेतले", "hing": "li gayi"}
PENDING_WORD = {"en": "pending", "hi": "बाकी", "mr": "बाकी", "hing": "baaki"}
PERIODS = {
    "hi": ("सुबह", "दोपहर", "शाम", "रात"),
    "mr": ("सकाळी", "दुपारी", "संध्याकाळी", "रात्री"),
}

T = {
    "en": {
        "took": "Saved: medicine taken ({names}). Well done!",
        "took_none": "All of today's medicines are already marked as taken.",
        "not_taken": "Okay. When you take your medicine, tap the Taken button.",
        "bp": "Saved: BP {a}/{b}.",
        "sugar": "Saved: sugar {v}.",
        "reminder": "Okay. I will remind you at {time}.",
        "list": "Today's medicines: {items}.",
        "list_empty": "No medicines are set up yet. Please ask your family to add them.",
        "unclear": "Sorry, I did not understand. You can say: I took my medicine, BP 150 by 95, or sugar 140.",
        "bp_unclear": "I could not hear the BP numbers. Please say, for example: BP 150 by 95.",
        "sugar_unclear": "I could not hear the sugar number. Please say, for example: sugar 140.",
        "reminder_unclear": "Please tell me a time, for example: remind me at 8 PM.",
        "emergency": "Are you OK? An alert for your family was created in the app (demo mode, not actually sent). You can call 108.",
        "note": "This number is outside the usual range. Please tell your doctor. If you feel unwell, call 108.",
    },
    "hi": {
        "took": "सेव हो गया: दवा ली गई ({names})। बहुत अच्छे!",
        "took_none": "आज की सारी दवाइयाँ पहले ही ली जा चुकी हैं।",
        "not_taken": "ठीक है। जब आप दवा लें, तब 'ली' बटन दबाइए।",
        "bp": "सेव हो गया: बीपी {a}/{b}।",
        "sugar": "सेव हो गया: शुगर {v}।",
        "reminder": "ठीक है। {time} पर आपको याद दिलाया जाएगा।",
        "list": "आज की दवाइयाँ: {items}।",
        "list_empty": "अभी कोई दवा नहीं जोड़ी गई है। कृपया परिवार से जुड़वाएँ।",
        "unclear": "माफ़ कीजिए, समझ नहीं आया। आप कह सकते हैं: मैंने दवा ले ली, बीपी 150 बटा 95, या शुगर 140।",
        "bp_unclear": "बीपी के अंक सुनाई नहीं दिए। कृपया कहें: बीपी 150 बटा 95।",
        "sugar_unclear": "शुगर का अंक सुनाई नहीं दिया। कृपया कहें: शुगर 140।",
        "reminder_unclear": "कृपया समय बताइए, जैसे: रात 8 बजे याद दिलाना।",
        "emergency": "क्या आप ठीक हैं? परिवार के लिए ऐप में अलर्ट बना दिया है (डेमो मोड, असल में भेजा नहीं गया)। ज़रूरत हो तो 108 पर कॉल करें।",
        "note": "यह संख्या सामान्य सीमा से बाहर है। कृपया अपने डॉक्टर को बताइए। तबीयत ठीक न लगे तो 108 पर कॉल करें।",
    },
    "mr": {
        "took": "सेव्ह झाले: औषध घेतले ({names}). छान!",
        "took_none": "आजची सर्व औषधे आधीच घेतली आहेत.",
        "not_taken": "ठीक आहे. औषध घेतल्यावर 'घेतले' बटण दाबा.",
        "bp": "सेव्ह झाले: बीपी {a}/{b}.",
        "sugar": "सेव्ह झाले: साखर {v}.",
        "reminder": "ठीक आहे. {time} वाजता तुम्हाला आठवण करून दिली जाईल.",
        "list": "आजची औषधे: {items}.",
        "list_empty": "अजून कोणतेही औषध जोडलेले नाही. कृपया कुटुंबाला जोडायला सांगा.",
        "unclear": "माफ करा, मला समजले नाही. तुम्ही म्हणू शकता: मी गोळी घेतली, बीपी 150 बाय 95, किंवा साखर 140.",
        "bp_unclear": "बीपीचे आकडे ऐकू आले नाहीत. कृपया म्हणा: बीपी 150 बाय 95.",
        "sugar_unclear": "साखरेचा आकडा ऐकू आला नाही. कृपया म्हणा: साखर 140.",
        "reminder_unclear": "कृपया वेळ सांगा, उदा. रात्री 8 वाजता आठवण करा.",
        "emergency": "तुम्ही ठीक आहात का? कुटुंबासाठी ॲपमध्ये अलर्ट तयार केला आहे (डेमो मोड, प्रत्यक्षात पाठवला नाही). गरज असल्यास 108 वर कॉल करा.",
        "note": "हा आकडा नेहमीच्या मर्यादेबाहेर आहे. कृपया डॉक्टरांना सांगा. बरे वाटत नसल्यास 108 वर कॉल करा.",
    },
    "hing": {
        "took": "Save ho gaya: dawa li gayi ({names}). Bahut accha!",
        "took_none": "Aaj ki saari dawaiyaan pehle hi li ja chuki hain.",
        "not_taken": "Theek hai. Jab aap dawa lein, tab Taken button dabayein.",
        "bp": "Save ho gaya: BP {a}/{b}.",
        "sugar": "Save ho gaya: sugar {v}.",
        "reminder": "Theek hai. {time} par aapko yaad dilaya jayega.",
        "list": "Aaj ki dawaiyaan: {items}.",
        "list_empty": "Abhi koi dawa add nahi hai. Kripya family se add karwayein.",
        "unclear": "Sorry, samajh nahi aaya. Aap bol sakte hain: maine dawa le li, BP 150 by 95, ya sugar 140.",
        "bp_unclear": "BP ke numbers sunai nahi diye. Kripya bolein: BP 150 by 95.",
        "sugar_unclear": "Sugar ka number sunai nahi diya. Kripya bolein: sugar 140.",
        "reminder_unclear": "Kripya time bataiye, jaise: raat 8 baje yaad dilana.",
        "emergency": "Aap theek hain? Family ke liye app mein alert bana diya hai (demo mode, asal mein bheja nahi gaya). Zaroorat ho to 108 par call karein.",
        "note": "Yeh number aam range se bahar hai. Kripya apne doctor ko batayein. Tabiyat theek na lage to 108 par call karein.",
    },
}


def label(name: str, lang: str) -> str:
    entry = LABELS.get(name)
    return entry[norm_lang(lang)] if entry else name


def fmt_time(hhmm: str, lang: str) -> str:
    lang = norm_lang(lang)
    h, m = (int(x) for x in hhmm.split(":"))
    if lang in ("en", "hing"):
        suffix = "AM" if h < 12 else "PM"
        return f"{(h % 12) or 12}:{m:02d} {suffix}"
    morning, noon, evening, night = PERIODS[lang]
    if 4 <= h < 12:
        word = morning
    elif 12 <= h < 16:
        word = noon
    elif 16 <= h < 20:
        word = evening
    else:
        word = night
    return f"{word} {(h % 12) or 12}:{m:02d}"


def say(key: str, lang: str, **kw) -> str:
    return T[norm_lang(lang)][key].format(**kw)


def range_note(kind: str, a: float, b: float | None, lang: str) -> str | None:
    """A neutral 'please tell your doctor' note for readings far outside the usual range.
    It never names a condition and never suggests a treatment."""
    high_bp = kind == "bp" and (a >= 180 or (b or 0) >= 120 or a < 90)
    odd_sugar = kind == "sugar" and (a >= 300 or a <= 70)
    return say("note", lang) if (high_bp or odd_sugar) else None
