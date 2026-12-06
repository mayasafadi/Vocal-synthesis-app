
import re

from music21 import expressions


PERFORMANCE_TERMS = {
    "lento", "tutti", "solo",
    "rit", "rall", "accel",
    "cresc", "dim", "decresc",
    "tempo", "andante", "allegro",
    "adagio", "piano", "forte",
    "whisper", "cushion",
    "except", "dolce", "legato",
    "staccato", "subito"
}


def is_candidate_lyric(text):

    text = text.strip().lower()

    words = set(
        re.findall(r"[a-z]+", text)
    )

    if not words:
        return False

    if words & PERFORMANCE_TERMS:
        return False

    return True


def parse_staff_lyrics(text):

    result = []

    for word in text.split():

        sustained = "_" in word

        word = word.replace("_", "")

        syllables = [
            s for s in word.split("-")
            if s
        ]

        for i, syllable in enumerate(syllables):

            if len(syllables) == 1:
                marking = "single"

            elif i == 0:
                marking = "begin"

            elif i == len(syllables) - 1:
                marking = "end"

            else:
                marking = "middle"

            result.append({
                "lyric": syllable,
                "syllabic": marking,
                "sustained": (
                    sustained
                    and i == len(syllables) - 1
                )
            })

    return result


def extract_staff_lyrics(part):

    candidates = []

    for text in part.recurse().getElementsByClass(
        expressions.TextExpression
    ):

        content = str(text.content)

        if not is_candidate_lyric(content):
            continue

        candidates.append({
            "start_beat": float(
                text.getOffsetInHierarchy(part)
            ),
            "measure": text.measureNumber,
            "text": content,
            "syllables": parse_staff_lyrics(content)
        })

    return sorted(
        candidates,
        key=lambda x: x["start_beat"]
    )

def assign_staff_lyrics(events, candidates):

    assigned = 0
    tolerance = 0.000001

    voices = {}

    for event in events:

        voices.setdefault(
            event["part"], []
        ).append(event)

    for notes in voices.values():

        notes.sort(
            key=lambda n: float(n["start_beat"])
        )

    for candidate in candidates:

        start = candidate["start_beat"]
        syllables = candidate["syllables"]

        matches = []

        for voice_name, notes in voices.items():

            for index, event in enumerate(notes):

                if abs(
                    float(event["start_beat"]) - start
                ) > tolerance:
                    continue

                target = notes[
                    index:index + len(syllables)
                ]

                if len(target) != len(syllables):
                    continue

                if any(
                    n["lyric"].strip()
                    for n in target
                ):
                    continue

                contiguous = all(
                    abs(
                        float(a["start_beat"])
                        + float(a["duration_beats"])
                        - float(b["start_beat"])
                    ) < tolerance
                    for a, b in zip(
                        target, target[1:]
                    )
                )

                if contiguous:
                    matches.append(
                        (voice_name, target)
                    )

        if len(matches) != 1:

            print(
                "WARNING: ambiguous staff text:",
                candidate["text"],
                "| Matching voices:", len(matches)
            )

            continue

        voice_name, target = matches[0]

        for event, syllable in zip(
            target, syllables
        ):

            event["lyric"] = syllable["lyric"]

            event["syllabic"] = syllable["syllabic"]

            assigned += 1

            print(
                "STAFF LYRIC:",
                voice_name,
                "| Beat:", event["start_beat"],
                "| Lyric:", event["lyric"]
            )

    return assigned
