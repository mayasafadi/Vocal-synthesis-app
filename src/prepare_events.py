
import csv
import math
from pathlib import Path
import argparse

from phoneme_map import get_contextual_phonemes
from syllable_synth import VOWEL_SOUNDS
from vocal_synth import DIPHTHONGS
from automatic_phonemes import automatic_phonemes
from phoneme_map import VOCALIZATIONS, normalize_lyric
from word_reconstruction import reconstruct_words

ROOT = Path(__file__).resolve().parent.parent

INPUT_PATH = ROOT / "data" / "merged_notes.csv"
OUTPUT_PATH = ROOT / "data" / "singing_events.csv"


def group_notes(notes):

    groups = []

    for note in notes:

        lyric = note["lyric"].strip()

        if lyric:
            groups.append([note])

        elif groups:

            previous = groups[-1][-1]

            previous_end = (
                float(previous["start_beat"])
                + float(previous["duration_beats"])
            )

            current_start = float(note["start_beat"])

            if math.isclose(
                previous_end,
                current_start,
                abs_tol=0.000001
            ):
                groups[-1].append(note)

            else:
                raise ValueError(
                    f"Unexpected empty lyric: {note}"
                )

        else:
            raise ValueError(
                f"Missing initial lyric: {note}"
            )

    return groups


def distribute_phonemes(phonemes, note_count):

    if note_count == 1:
        return [phonemes]

    vowel_indices = [
        i for i, p in enumerate(phonemes)
        if p in VOWEL_SOUNDS
    ]

    if not vowel_indices:
        raise ValueError(
            f"Melisma without vowel: {phonemes}"
        )

    last_vowel_index = vowel_indices[-1]

    vowel = phonemes[last_vowel_index]

    beginning = phonemes[:last_vowel_index]
    ending = phonemes[last_vowel_index + 1:]

    sustained_vowel = vowel

    if vowel in DIPHTHONGS:
        sustained_vowel = DIPHTHONGS[vowel][0]

    result = [
        beginning + [sustained_vowel]
    ]

    for _ in range(note_count - 2):
        result.append([sustained_vowel])

    result.append([vowel] + ending)

    return result


def prepare_events(
    input_path=INPUT_PATH,
    output_path=OUTPUT_PATH,
    language="custom"
):

    with open(input_path, encoding="utf-8") as file:
        notes = list(csv.DictReader(file))

    parts = list(dict.fromkeys(
        note["part"] for note in notes
    ))

    events = []
    melisma_count = 0
    continuation_count = 0

    for part in parts:

        part_notes = [
            note for note in notes
            if note["part"] == part
        ]

        part_notes.sort(
            key=lambda n: float(n["start_beat"])
        )

        groups = group_notes(part_notes)

        reconstructed = (
            reconstruct_words(groups, language)
            if language != "custom"
            else {}
        )

        for group_index, group in enumerate(groups):

            first = group[0]

            if language == "custom":

                phonemes = get_contextual_phonemes(
                    first["lyric"],
                    first["measure"]
                )

            else:

                phonemes = reconstructed[group_index]
            if not phonemes:
                raise ValueError(
                    f"Unknown lyric: {first['lyric']}"
                )

            sequences = distribute_phonemes(
                phonemes, len(group)
            )

            if len(group) > 1:

                melisma_count += 1
                continuation_count += len(group) - 1

                print(
                    part,
                    "| Measure:", first["measure"],
                    "| Lyric:", first["lyric"],
                    "| Phonemes:", sequences
                )

            for index, (note, sequence) in enumerate(
                zip(group, sequences)
            ):

                event = note.copy()

                event["phonemes"] = " ".join(sequence)
                event["source_lyric"] = first["lyric"]
                event["melisma_position"] = index + 1
                event["melisma_length"] = len(group)

                events.append(event)

    assert len(events) == len(notes)

    with open(
        output_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(events[0].keys())
        )

        writer.writeheader()
        writer.writerows(events)

    print("\nPREPARATION COMPLETE")
    print("Vocal parts:", len(parts))
    print("Original events:", len(notes))
    print("Prepared events:", len(events))
    print("Melisma groups:", melisma_count)
    print("Continuation notes:", continuation_count)

    print("Saved:", output_path)

    print("\nORNAMENT VALIDATION")
    print("=" * 50)

    grace_count = 0
    glissando_count = 0

    for event in events:

        is_grace = str(
            event.get("is_grace", "")
        ).strip().lower() == "true"

        if is_grace:

            grace_count += 1

            print(
                "Grace note:",
                event["part"],
                "| Measure:", event["measure"],
                "| Pitch:", event["pitch"],
                "| Source lyric:", event["source_lyric"],
                "| Phonemes:", event["phonemes"],
                "| Melisma:",
                event["melisma_position"],
                "/",
                event["melisma_length"]
            )

        if event.get("glissando_id"):

            glissando_count += 1

            print(
                "Glissando:",
                event["glissando_role"],
                "| Pitch:", event["pitch"],
                "| Lyric:", event["source_lyric"],
                "| Phonemes:", event["phonemes"]
            )

    print("\nGrace notes preserved:", grace_count)

    print(
        "Glissando endpoints preserved:",
        glissando_count
    )


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        type=Path,
        default=INPUT_PATH
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_PATH
    )
    parser.add_argument(
        "--language",
        choices=["english", "french", "custom"],
        default="custom"
    )
    args = parser.parse_args()

    prepare_events(
        input_path=args.input,
        output_path=args.output,
        language=args.language
    )
