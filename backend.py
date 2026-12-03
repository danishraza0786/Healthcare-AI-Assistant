
import re

# Common clinical abbreviations
ABBREVIATIONS = {
    "BD": "twice daily",
    "BID": "twice daily",
    "TDS": "three times daily",
    "TID": "three times daily",
    "QID": "four times daily",
    "HS": "at bedtime",
    "SOS": "if needed",
    "PRN": "as needed",
    "PO": "by mouth",
    "AC": "before meals",
    "PC": "after meals"
}

# Ambiguous abbreviations: possible meanings need verification
AMBIGUOUS_ABBREVIATIONS = {
    "OD": [
        "Once daily (दिन में एक बार)",
        "Right eye (दाहिनी आँख)"
    ],
    "QD": [
        "Once daily (दिन में एक बार)"
    ],
    "U": [
        "Unit (यूनिट)"
    ],
    "IU": [
        "International Unit (अंतरराष्ट्रीय यूनिट)"
    ],
    "MS": [
        "Multiple possible meanings; verify with a healthcare professional."
    ]
}

# Hindi translations
HINDI_TRANSLATIONS = {
    "Take medicine": "दवा लें",
    "twice daily": "दिन में दो बार",
    "three times daily": "दिन में तीन बार",
    "four times daily": "दिन में चार बार",
    "at bedtime": "सोने से पहले",
    "if needed": "जरूरत पड़ने पर",
    "as needed": "जरूरत के अनुसार",
    "by mouth": "मुंह से",
    "before meals": "खाना खाने से पहले",
    "after meals": "खाना खाने के बाद"
}

# Medical keywords
MEDICAL_KEYWORDS = {
    "medicine", "medication", "tablet", "capsule",
    "prescription", "patient", "doctor", "nurse",
    "hospital", "medical", "treatment", "dose",
    "clinical", "pharmacy", "drug", "take",
    "eye", "drops", "ointment"
}

# Non-medical keywords
NON_MEDICAL_KEYWORDS = {
    "music", "musical", "school", "computer",
    "poster", "lesson", "classroom"
}


def contains_keyword(text, keywords):
    words = set(re.findall(r"\b[A-Za-z]+\b", text.lower()))
    return bool(words.intersection(keywords))


def resolve_abbreviations(text):

    is_non_medical = contains_keyword(
        text, NON_MEDICAL_KEYWORDS
    )

    is_medical = contains_keyword(
        text, MEDICAL_KEYWORDS
    )

    needs_review = False
    review_reasons = []
    possible_meanings = {}

    # Detect ambiguous abbreviations
    if not is_non_medical:

        for word in re.findall(r"\b[A-Za-z]+\b", text):
            abbreviation = word.upper()

            if abbreviation in AMBIGUOUS_ABBREVIATIONS:
                needs_review = True

                possible_meanings[abbreviation] = (
                    AMBIGUOUS_ABBREVIATIONS[abbreviation]
                )

                review_reasons.append(
                    f"Ambiguous abbreviation: {abbreviation}"
                )

    # Expand recognized abbreviations
    def replace_match(match):

        abbreviation = match.group(1).upper()
        punctuation = match.group(2)

        if (
            is_medical
            and not is_non_medical
            and abbreviation in ABBREVIATIONS
        ):
            return ABBREVIATIONS[abbreviation] + punctuation

        return match.group(0)

    resolved_text = re.sub(
        r"\b([A-Za-z]+)([.,;:!?]*)",
        replace_match,
        text
    )

    return (
        resolved_text,
        needs_review,
        review_reasons,
        possible_meanings
    )


def simplify_medical_text(text):

    (
        simple_english,
        needs_review,
        review_reasons,
        possible_meanings
    ) = resolve_abbreviations(text)

    simple_hindi = simple_english

    for english, hindi in HINDI_TRANSLATIONS.items():
        simple_hindi = re.sub(
            re.escape(english),
            hindi,
            simple_hindi,
            flags=re.IGNORECASE
        )

    return {
        "original_text": text,
        "simple_english": simple_english,
        "simple_hindi": simple_hindi,
        "needs_review": needs_review,
        "review_reasons": review_reasons,
        "possible_meanings": possible_meanings
    }
