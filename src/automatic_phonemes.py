
import unicodedata
from functools import lru_cache
from gruut import sentences


LANGUAGES = {
    "english": "en-gb",
    "french": "fr-fr"
}


IPA_MAP = {
    # Consonants
    "p": "p",
    "b": "b",
    "t": "t",
    "d": "d",
    "k": "k",
    "g": "g",
    "ɡ": "g",
    "f": "f",
    "v": "v",
    "s": "s",
    "z": "z",
    "ʃ": "sh",
    "ʒ": "zh",
    "θ": "th",
    "ð": "dh",
    "h": "h",
    "m": "m",
    "n": "n",
    "ŋ": "n",
    "ɲ": "n y",
    "l": "l",
    "ɫ": "l",
    "j": "y",
    "w": "w",
    "ɥ": "hw",
    "ɹ": "r_en",
    "ɻ": "r_en",
    "ʁ": "r",
    "r": "r",
    "ɾ": "r_en",
    "tʃ": "t sh",
    "dʒ": "d zh",

    # Vowels
    "i": "ee",
    "ɪ": "ih",
    "e": "ay",
    "ɛ": "eh",
    "æ": "ae",
    "a": "ah",
    "ɑ": "ah",
    "ɒ": "aw",
    "ɔ": "aw",
    "o": "oh",
    "u": "oo",
    "ʊ": "book",
    "y": "uu",
    "ø": "eu",
    "œ": "oe",
    "ə": "uh",
    "ʌ": "uh_strong",
    "ɜ": "er",
    "ɚ": "er",
    "ɝ": "er",
    "ɐ": "uh",

    # Nasal vowels
    "ɑ̃": "an",
    "ã": "an",
    "ɛ̃": "en_nasal",
    "ɔ̃": "on",
    "œ̃": "en_nasal",

    # Diphthongs
    "aɪ": "ai",
    "eɪ": "ei",
    "ɔɪ": "oi",
    "aʊ": "au",
    "oʊ": "ou",
    "əʊ": "ou",
    "ɪə": "ih uh",
    "eə": "eh uh",
    "ʊə": "book uh"
}


def convert_ipa(phoneme):

    phoneme = unicodedata.normalize(
        "NFD", phoneme
    )

    for marker in ["ˈ", "ˌ", "ː", "ˑ", "͡", "͜"]:
        phoneme = phoneme.replace(marker, "")

    if phoneme in ["", "|", "‖", "#"]:
        return []

    if phoneme not in IPA_MAP:
        raise ValueError(
            f"Unsupported IPA phoneme: {phoneme}"
        )

    return IPA_MAP[phoneme].split()


@lru_cache(maxsize=4096)
def automatic_phonemes(
    lyric,
    language="english"
):

    if language not in LANGUAGES:
        raise ValueError(
            f"Unsupported language: {language}"
        )

    result = []

    for sentence in sentences(
        lyric,
        lang=LANGUAGES[language]
    ):

        for word in sentence:

            for phoneme in word.phonemes or []:

                result.extend(
                    convert_ipa(phoneme)
                )

    if not result:
        raise ValueError(
            f"No phonemes generated for: {lyric}"
        )

    return tuple(result)


if __name__ == "__main__":

    tests = [
        ("Tread", "english"),
        ("lightly", "english"),
        ("she", "english"),
        ("near", "english"),
        ("Requiescat", "english"),
        ("J'essayerai", "french"),
        ("t'aimer", "french"),
        ("lune", "french"),
        ("sans", "french")
    ]

    for lyric, language in tests:

        print(
            lyric,
            "->",
            " ".join(
                automatic_phonemes(
                    lyric,
                    language
                )
            )
        )
