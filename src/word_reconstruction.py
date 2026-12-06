
import re

from automatic_phonemes import automatic_phonemes
from phoneme_map import VOCALIZATIONS, normalize_lyric
from syllable_synth import VOWEL_SOUNDS
from vocal_synth import DIPHTHONGS


def clean_fragment(text):

    return re.sub(
        r"[^\w'’]",
        "",
        text
    ).lower()


def split_phonemes(phonemes):

    phonemes = list(phonemes)

    vowels = [
        i for i, p in enumerate(phonemes)
        if p in VOWEL_SOUNDS
    ]

    if len(vowels) <= 1:
        return [phonemes]

    boundaries = [0]

    for left, right in zip(vowels, vowels[1:]):

        # Keep the final intervening consonant
        # as the onset of the next syllable.

        boundary = max(left + 1, right - 1)

        boundaries.append(boundary)

    boundaries.append(len(phonemes))

    return [
        phonemes[a:b]
        for a, b in zip(
            boundaries,
            boundaries[1:]
        )
    ]


def align_syllables(syllables, count):

    syllables = [
        list(s) for s in syllables
    ]

    # More phonetic syllables than written syllables.

    while len(syllables) > count:

        syllables[-2].extend(
            syllables.pop()
        )

    # More written syllables than phonetic syllables.

    while len(syllables) < count:

        index = max(
            range(len(syllables)),
            key=lambda i: len(syllables[i])
        )

        sequence = syllables[index]

        vowels = [
            i for i, p in enumerate(sequence)
            if p in VOWEL_SOUNDS
        ]

        if not vowels:
            raise ValueError(
                f"Cannot extend syllable: {sequence}"
            )

        v = vowels[-1]

        vowel = sequence[v]

        sustained = (
            DIPHTHONGS[vowel][0]
            if vowel in DIPHTHONGS
            else vowel
        )

        syllables[index:index + 1] = [
            sequence[:v] + [sustained],
            sequence[v:]
        ]

    return syllables


def reconstruct_words(groups, language):

    words = []
    current = []

    for index, group in enumerate(groups):

        first = group[0]

        marking = first.get(
            "syllabic", ""
        ).strip().lower()

        if marking in ["begin", "single", ""]:

            if current:
                words.append(current)

            current = []

        current.append(index)

        if marking in ["end", "single", ""]:

            words.append(current)

            current = []

    if current:
        words.append(current)

    result = {}

    for indices in words:

        fragments = [
            groups[i][0]["lyric"]
            for i in indices
        ]

        # Parenthesised text indicates a possible
        # written vowel extension.

        raw_word = "".join(fragments)

        # Remove parenthesised vowel extensions
        spelling = re.sub(
            r"\([^)]*\)",
            "",
            raw_word
        )

        word = clean_fragment(spelling)

        normalized = normalize_lyric(word)

        if normalized in VOCALIZATIONS:

            phonemes = VOCALIZATIONS[normalized]

        elif normalized:

            phonemes = list(
                automatic_phonemes(
                    normalized,
                    language
                )
            )

        else:

            phonemes = ["ah"]

            print(
                "WARNING: lyric without letters;",
                "using neutral vowel:",
                fragments
            )

        syllables = split_phonemes(phonemes)

        aligned = align_syllables(
            syllables,
            len(indices)
        )

        for index, sequence in zip(
            indices,
            aligned
        ):

            result[index] = sequence

        if len(indices) > 1:

            print(
                "WORD:",
                fragments,
                "->",
                word,
                "->",
                aligned
            )

    return result

