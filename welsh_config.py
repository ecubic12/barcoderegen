"""
Welsh Valley accent configuration and linguistic helpers.

The South Wales valleys (Rhondda, Cynon, Taff, Merthyr, Blaenau Gwent, etc.)
have a distinctive English accent shaped by Welsh phonology:

Key phonetic features:
  - Rising intonation on the last syllable of a phrase ("innit", "like", "is it")
  - Elongated vowels: "lovely" → "looovely", "right" → "riiight"
  - /ʌ/ → /ʊ/ (e.g. "cup" sounds closer to "coop")
  - Clear /l/ rather than dark /l/
  - Alveolar /t/ and /d/ (no flapping)
  - Characteristic discourse markers: "like", "innit", "butt", "mun", "aye"
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class ValleyAccentProfile:
    name: str
    region: str
    description: str
    discourse_markers: List[str] = field(default_factory=list)
    example_phrases: List[str] = field(default_factory=list)


ACCENT_PROFILES = {
    "rhondda": ValleyAccentProfile(
        name="Rhondda",
        region="Rhondda Cynon Taf",
        description="Classic Rhondda valleys twang — strong lilt, musical cadence.",
        discourse_markers=["innit", "butt", "mun", "like", "aye", "is it"],
        example_phrases=[
            "Alright butt, how's it going then?",
            "It's proper tidy, like.",
            "Duw, Duw — you'll never believe it, mun!",
            "Come on boys, get it done innit.",
            "She's lovely, she is.",
        ],
    ),
    "merthyr": ValleyAccentProfile(
        name="Merthyr Tydfil",
        region="Merthyr Tydfil",
        description="Merthyr accent — slightly broader vowels, working-class warmth.",
        discourse_markers=["innit", "mun", "aye", "right", "like"],
        example_phrases=[
            "Aye, right enough mun.",
            "It's a bit of a trek, innit.",
            "Come here, I'll tell you something now.",
        ],
    ),
    "aberdare": ValleyAccentProfile(
        name="Aberdare",
        region="Cynon Valley",
        description="Cynon Valley accent — melodic with strong Welsh prosody.",
        discourse_markers=["like", "is it", "innit", "butt", "mun"],
        example_phrases=[
            "Bore da love, how are you keeping?",
            "It's tidy, that is, like.",
        ],
    ),
}

# Phonetic emphasis hints injected into SSML/prompts when supported
PROSODY_HINTS = {
    "elongate_final": True,       # Lengthen last stressed syllable
    "rising_terminal": True,      # Rising intonation on statements
    "clear_l": True,
    "aspirated_stops": False,     # Less aspiration on /p t k/
}

# Common Welsh phrases with English translations
WELSH_PHRASES = [
    ("Bore da",        "Good morning"),
    ("Prynhawn da",    "Good afternoon"),
    ("Nos da",         "Good night"),
    ("Sut mae?",       "How are you?"),
    ("Iawn, diolch",   "Fine, thank you"),
    ("Diolch yn fawr", "Thank you very much"),
    ("Croeso",         "Welcome / You're welcome"),
    ("Hwyl fawr",      "Goodbye"),
    ("Ie",             "Yes"),
    ("Na",             "No"),
    ("Cymru am byth",  "Wales forever"),
]


def get_accent_profile(region: str = "rhondda") -> ValleyAccentProfile:
    return ACCENT_PROFILES.get(region.lower(), ACCENT_PROFILES["rhondda"])


def build_tts_prompt(text: str, region: str = "rhondda") -> str:
    """Prepend accent guidance to text for models that accept style prompts."""
    profile = get_accent_profile(region)
    hint = (
        f"[Speak with a warm {profile.name} valleys accent from South Wales. "
        "Use the characteristic rising lilt and elongated vowels of the Welsh valleys.] "
    )
    return hint + text
