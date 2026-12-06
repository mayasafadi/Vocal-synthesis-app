
FRENCH_PHONEMES = {

    # Opening phrase
    "j'é": ["zh", "ay"],
    "ssay": ["s", "eh"],
    "erai": ["r", "ay"],
    "de": ["d", "uh"],
    "t'ai": ["t", "eh"],
    "mer": ["m", "ay"],
    "ju": ["zh", "uu"],
    "(u)s": ["uu", "s"],
    "(u)": ["uu"],
    "qu'aut": ["k", "oh"],
    "bout": ["b", "oo"],
    "mes": ["m", "ay"],
    "jour": ["zh", "oo", "r"],
    "nées": ["n", "ay"],

    # French syllables and words
    "a": ["ah"],
    "à": ["ah"],
    "é": ["ay"],
    "au": ["oh"],
    "bras": ["b", "r", "ah"],
    "c'que": ["s", "k", "uh"],
    "ce": ["s", "uh"],
    "chez": ["sh", "ay"],
    "ciel": ["s", "y", "eh", "l"],
    "clair": ["k", "l", "eh", "r"],
    "con": ["k", "on"],
    "contre": ["k", "on", "t", "r"],
    "coute": ["k", "oo", "t"],
    "cée": ["s", "ay"],
    "dans": ["d", "an"],
    "dis": ["d", "ee"],
    "do": ["d", "aw"],
    "dore": ["d", "aw", "r"],
    "en": ["an"],
    "est": ["eh"],
    "et": ["ay"],
    "fuir": ["f", "hw", "ee", "r"],
    "garde": ["g", "ah", "r", "d"],
    "gine": ["zh", "ee", "n"],
    "in": ["en_nasal"],
    "j'e": ["zh", "eh"],
    "j'i": ["zh", "ee"],
    "ja": ["zh", "ah"],
    "je": ["zh", "uh"],
    "jours": ["zh", "oo", "r"],
    "l'or": ["l", "aw", "r"],
    "la": ["l", "ah"],
    "le": ["l", "uh"],
    "lo": ["l", "oh"],
    "lor": ["l", "aw", "r"],
    "lou": ["l", "oo"],
    "lu": ["l", "uu"],
    "lune": ["l", "uu", "n"],
    "m'a": ["m", "ah"],
    "m'ado": ["m", "ah", "d", "aw"],
    "m'ai": ["m", "eh"],
    "m'aimes": ["m", "eh", "m"],
    "m'en": ["m", "an"],
    "ma": ["m", "ah"],
    "main": ["m", "en_nasal"],
    "me": ["m", "uh"],
    "mi": ["m", "ee"],
    "mo": ["m", "oh"],
    "moi": ["m", "w", "ah"],
    "ne": ["n", "uh"],
    "on": ["on"],
    "pas": ["p", "ah"],
    "peint": ["p", "en_nasal"],
    "pleu": ["p", "l", "oe"],
    "poses": ["p", "oh", "z"],
    "pres": ["p", "r", "eh"],
    "quand": ["k", "an"],
    "que": ["k", "uh"],
    "rai": ["r", "ay"],
    "rais": ["r", "eh"],
    "re": ["r", "uh"],
    "rer": ["r", "ay"],
    "rien": ["r", "y", "en_nasal"],
    "rs": ["r"],
    "s(e)": ["s"],
    "sans": ["s", "an"],
    "sie": ["z", "ee"],
    "sous": ["s", "oo"],
    "spère": ["s", "p", "eh", "r"],
    "squ'au": ["s", "k", "oh"],
    "sque": ["s", "k", "uh"],
    "sser": ["s", "ay"],
    "ssi": ["s", "ee"],
    "t''ai": ["t", "eh"],
    "t'a": ["t", "ah"],
    "t'aime": ["t", "eh", "m"],
    "t'sens": ["t", "s", "an"],
    "ta": ["t", "ah"],
    "tant": ["t", "an"],
    "te": ["t", "uh"],
    "tends": ["t", "an"],
    "toi": ["t", "w", "ah"],
    "ton": ["t", "on"],
    "tou": ["t", "oo"],
    "tre": ["t", "r", "uh"],
    "trou": ["t", "r", "oo"],
    "tu": ["t", "uu"],
    "u": ["uu"],
    "un": ["en_nasal"],
    "une": ["uu", "n"],
    "vas": ["v", "ah"],
    "ve": ["v", "uh"],
    "vec": ["v", "eh", "k"],
    "vie": ["v", "ee"],
    "vite": ["v", "ee", "t"],
    "xis": ["g", "z", "ee", "s"],
    "yeux": ["y", "eu"],
    "âme": ["ah", "m"]
}


ENGLISH_PHONEMES = {

    "'cuz": ["k", "uh_strong", "z"],
    "'til": ["t", "ih", "l"],
    "til": ["t", "ih", "l"],
    "a": ["uh"],
    "am": ["ae", "m"],
    "and": ["ae", "n", "d"],
    "are": ["ah", "r_en"],
    "don't": ["d", "ou", "n", "t"],
    "end": ["eh", "n", "d"],
    "for": ["f", "aw", "r_en"],
    "go": ["g", "ou"],
    "hold": ["h", "ou", "l", "d"],
    "i": ["ai"],
    "in": ["ih", "n"],
    "it": ["ih", "t"],
    "know": ["n", "ou"],
    "let": ["l", "eh", "t"],
    "light": ["l", "ai", "t"],
    "love": ["l", "uh_strong", "v"],
    "me": ["m", "ee"],
    "meet": ["m", "ee", "t"],
    "mine": ["m", "ai", "n"],
    "moon": ["m", "oo", "n"],
    "of": ["uh_strong", "v"],
    "the": ["dh", "uh"],
    "time": ["t", "ai", "m"],
    "wa": ["w", "ei"],
    "wait": ["w", "ei", "t"],
    "will": ["w", "ih", "l"],
    "you": ["y", "oo"],
    "your": ["y", "aw", "r_en"],
    "yours": ["y", "aw", "r_en", "z"]
}


VOCALIZATIONS = {
    "ah": ["ah"],
    "oo": ["oo"],
    "dm": ["d", "m"]
}


def normalize_lyric(lyric):

    lyric = lyric.strip().lower()

    lyric = lyric.replace("’", "'")

    # Remove duplicated lyric lines
    if "\n" in lyric:
        lyric = lyric.split("\n")[0]

    # Remove continuation punctuation
    lyric = lyric.rstrip(".")

    return lyric


def get_phonemes(lyric, language=None):

    lyric = normalize_lyric(lyric)

    if lyric in VOCALIZATIONS:
        return VOCALIZATIONS[lyric]

    if language == "english":
        return ENGLISH_PHONEMES.get(
            lyric, FRENCH_PHONEMES.get(lyric)
        )

    if language == "french":
        return FRENCH_PHONEMES.get(
            lyric, ENGLISH_PHONEMES.get(lyric)
        )

    if lyric in FRENCH_PHONEMES:
        return FRENCH_PHONEMES[lyric]

    return ENGLISH_PHONEMES.get(lyric)

def get_contextual_phonemes(lyric, measure):

    lyric = normalize_lyric(lyric)
    measure = int(measure)

    # Resolve French and English ambiguity
    if lyric == "me":

        if measure in [5, 55]:
            return FRENCH_PHONEMES["me"]

        return ENGLISH_PHONEMES["me"]

    if lyric == "in":

        if measure == 13:
            return FRENCH_PHONEMES["in"]

        return ENGLISH_PHONEMES["in"]

    if lyric == "a":
        return FRENCH_PHONEMES["a"]

    # English words divided across notes
    if lyric == "et" and measure in [28, 29]:
        return ["ee", "t"]

    if lyric == "it" and measure == 29:
        return ["ih", "t"]

    if lyric == "un" and measure == 38:
        return ["uh_strong", "n"]

    return get_phonemes(lyric)


if __name__ == "__main__":

    print("French entries:", len(FRENCH_PHONEMES))
    print("English entries:", len(ENGLISH_PHONEMES))
    print("Vocalizations:", len(VOCALIZATIONS))

    for lyric in [
        "clair", "lune", "sans",
        "moon", "time", "don't",
        "ah\nah", "que.."
    ]:

        print(lyric, "->", get_phonemes(lyric))
