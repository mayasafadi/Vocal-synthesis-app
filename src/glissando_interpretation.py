
from music21 import spanner, note


def extract_glissandi(score):

    glissandi = {}

    for part in score.parts:

        for index, slide in enumerate(
            part.recurse().getElementsByClass(
                spanner.Glissando
            )
        ):

            first = slide.getFirst()
            last = slide.getLast()

            if not isinstance(first, note.Note):
                continue

            if not isinstance(last, note.Note):
                continue

            slide_id = (
                f"{part.id}_gliss_{index}"
            )

            glissandi[id(first)] = {
                "glissando_id": slide_id,
                "glissando_role": "start",
                "glissando_target_hz":
                    float(last.pitch.frequency)
            }

            glissandi[id(last)] = {
                "glissando_id": slide_id,
                "glissando_role": "stop",
                "glissando_target_hz": ""
            }

            print(
                f"Glissando | {part.partName} | "
                f"Measure {first.measureNumber} | "
                f"{first.pitch.nameWithOctave} -> "
                f"{last.pitch.nameWithOctave}"
            )

    print(
        "Glissando endpoints detected:",
        len(glissandi)
    )

    return glissandi
