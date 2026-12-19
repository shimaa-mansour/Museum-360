"""AI-assisted English-to-Arabic display edits for the bundled MuMMy export.
Never used to match a sequence or score the original machine output.
"""
EDITS = {
    "She stands for the Bull of Nun.": "إنها تمثّل ثور نون.",
    "May your face be turned toward life!": "ليتوجّه وجهك نحو الحياة!",
    "May she give all life and power.": "لتهب كل الحياة والقوة.",
    "His son Mentuhotep.": "ابنه منتوحتب.",
    "All the good stuff for your Ka.": "كل الطيبات لِكاك.",
    "His son Amenemhet.": "ابنه أمنمحات.",
    "She stands for Horus.": "إنها تمثّل حورس.",
    "She stands for Sekhmet.": "إنها تمثّل سخمت.",
    "best cedar oil": "أجود زيت خشب الأرز",
    "She stands for Khonsu.": "إنها تمثّل خونسو.",
    "Adoration to you, Re.": "لك التبجيل يا رع.",
    "Isis the great, the mother of the god.": "إيزيس العظيمة، أمّ الإله.",
    "Words to be spoken: Appear, Re, gold of the gods.": "كلمات تُتلى: اظهر يا رع، يا ذهب الآلهة.",
}


def display_text(record):
    if record.get("source") == "MuMMy, via the training notebook":
        text = EDITS.get(record.get("translation"))
        if text:
            return {**record, "arabic": text, "arabic_method": "ai_edited_from_english"}
    return record
