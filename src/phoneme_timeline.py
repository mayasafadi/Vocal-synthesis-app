
import csv
from pathlib import Path

from vocal_synth import (
    SAMPLE_RATE,
    VOWEL_FORMANTS,
    DIPHTHONGS
)


VOWEL_SOUNDS = (
    set(VOWEL_FORMANTS)
    | set(DIPHTHONGS)
)


CONSONANT_DURATIONS = {
    "p": 0.045,
    "t": 0.045,
    "k": 0.045,
    "b": 0.045,
    "d": 0.045,
    "g": 0.045,
    "s": 0.075,
    "sh": 0.075,
    "f": 0.065,
    "h": 0.060,
    "th": 0.065,
    "z": 0.065,
    "v": 0.065,
    "zh": 0.065,
    "dh": 0.060,
    "m": 0.080,
    "n": 0.080,
    "r": 0.055,
    "r_en": 0.065,
    "l": 0.065,
    "y": 0.055,
    "w": 0.055,
    "hw": 0.055
}


def allocate_durations(phonemes, duration):

    if not phonemes:
        raise ValueError("Empty phoneme sequence")

    if duration <= 0:
        raise ValueError("Invalid note duration")

    vowels = [
        p for p in phonemes
        if p in VOWEL_SOUNDS
    ]

    consonants = [
        p for p in phonemes
        if p not in VOWEL_SOUNDS
    ]

    for phoneme in consonants:

        if phoneme not in CONSONANT_DURATIONS:

            raise ValueError(
                f"Unsupported phoneme: {phoneme}"
            )

    preferred_total = sum(
        CONSONANT_DURATIONS[p]
        for p in consonants
    )

    if vowels:

        consonant_budget = min(
            preferred_total,
            duration * 0.30
        )

        vowel_duration = (
            duration - consonant_budget
        ) / len(vowels)

    else:

        consonant_budget = duration
        vowel_duration = 0

    consonant_scale = (
        consonant_budget / preferred_total
        if preferred_total > 0
        else 0
    )

    durations = []

    for phoneme in phonemes:

        if phoneme in VOWEL_SOUNDS:

            durations.append(vowel_duration)

        else:

            durations.append(
                CONSONANT_DURATIONS[phoneme]
                * consonant_scale
            )

    return durations


def build_phoneme_timeline(notes):

    timeline = []

    phrase_start = float(
        notes[0]["start_seconds"]
    )

    for note in notes:

        phonemes = note["phonemes"].split()

        note_start = (
            float(note["start_seconds"])
            - phrase_start
        )

        duration = float(
            note["duration_seconds"]
        )

        frequency = float(
            note["frequency_hz"]
        )
        if duration <= 0:
            print("INVALID NOTE:", note)
            continue
        
        durations = allocate_durations(
            phonemes,
            duration
        )

        current_time = note_start

        for index, (phoneme, length) in enumerate(
            zip(phonemes, durations)
        ):

            start_sample = round(
                current_time * SAMPLE_RATE
            )

            if index == len(phonemes) - 1:

                end_time = note_start + duration

            else:

                end_time = current_time + length

            end_sample = round(
                end_time * SAMPLE_RATE
            )

            if phoneme in DIPHTHONGS:

                phoneme_type = "diphthong"

            elif phoneme in VOWEL_FORMANTS:

                phoneme_type = "vowel"

            else:

                phoneme_type = "consonant"

            timeline.append({
                "phoneme": phoneme,
                "type": phoneme_type,
                "start_sample": start_sample,
                "end_sample": end_sample,
                "duration": (
                    end_sample - start_sample
                ) / SAMPLE_RATE,
                "frequency": frequency,
                "lyric": note.get(
                    "source_lyric",
                    note.get("lyric", "")
                ),
                "measure": note.get("measure", "")
            })

            current_time = end_time

    return timeline


if __name__ == "__main__":

    ROOT = Path(__file__).resolve().parent.parent

    INPUT_PATH = (
        ROOT / "data" / "singing_events.csv"
    )

    OUTPUT_PATH = (
        ROOT / "data" / "solo_phoneme_timeline.csv"
    )

    with open(INPUT_PATH, encoding="utf-8") as file:

        events = list(csv.DictReader(file))

    solo = [
        event for event in events
        if event["part"] == "Solo"
    ]

    solo.sort(
        key=lambda n: float(n["start_seconds"])
    )

    timeline = build_phoneme_timeline(solo)

    with open(
        OUTPUT_PATH,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(timeline[0].keys())
        )

        writer.writeheader()
        writer.writerows(timeline)

    print("PHONEME TIMELINE COMPLETE")
    print("Total notes:", len(solo))
    print("Total phonemes:", len(timeline))

    print("\nFirst 20 phonemes:\n")

    for event in timeline[:20]:

        print(
            event["lyric"],
            "|",
            event["phoneme"],
            "|",
            event["type"],
            "|",
            round(event["duration"], 3),
            "seconds"
        )

    print("\nSaved:", OUTPUT_PATH)
