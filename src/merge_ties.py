
import csv
import math
import argparse

from pathlib import Path


# Locate project folders

project_path = Path(__file__).resolve().parent.parent


# Command-line options

parser = argparse.ArgumentParser()

parser.add_argument(
    "--input",
    type=Path,
    default=project_path / "data" / "vocal_notes.csv"
)

parser.add_argument(
    "--output",
    type=Path,
    default=project_path / "data" / "merged_notes.csv"
)

args = parser.parse_args()

input_path = args.input
output_path = args.output


# Read the original dataset

with open(input_path, encoding="utf-8") as file:

    reader = csv.DictReader(file)

    fieldnames = reader.fieldnames

    notes = list(reader)


# Ornament protection

def is_grace(note):

    return str(
        note.get("is_grace", "")
    ).strip().lower() == "true"


def has_glissando(note):

    return bool(
        note.get("glissando_id", "").strip()
    )


# Store the merged musical events

merged_notes = []

protected_boundaries = 0


for n in notes:

    previous = merged_notes[-1] if merged_notes else None

    # Check whether this note continues
    # a previous tied note

    can_merge = (

        previous is not None

        and n["tie"] in ["continue", "stop"]

        and previous["tie"] in ["start", "continue"]

        and n["part"] == previous["part"]

        and n["pitch"] == previous["pitch"]

        and math.isclose(

            float(n["start_beat"]),

            float(previous["start_beat"])
            + float(previous["duration_beats"]),

            abs_tol=0.000001

        )

        and not n["lyric"].strip()

    )

    # Protect grace notes and glissando endpoints

    if can_merge:

        protected = (

            is_grace(n)

            or is_grace(previous)

            or has_glissando(n)

            or has_glissando(previous)

        )

        if protected:

            can_merge = False

            protected_boundaries += 1


    # Merge compatible tied notes

    if can_merge:

        previous["duration_beats"] = (

            float(previous["duration_beats"])

            + float(n["duration_beats"])

        )

        previous["duration_seconds"] = (

            float(previous["duration_seconds"])

            + float(n["duration_seconds"])

        )

        previous["tie"] = n["tie"]

    else:

        merged_notes.append(n.copy())


# Export the merged dataset

with open(
    output_path,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()

    writer.writerows(merged_notes)


# Validation report

print("\nTIE MERGING COMPLETE")
print("=" * 50)

print("Original notes:", len(notes))

print("Merged notes:", len(merged_notes))

print(
    "Note segments removed:",
    len(notes) - len(merged_notes)
)

print(
    "Protected ornament boundaries:",
    protected_boundaries
)

print(
    "Grace notes preserved:",
    sum(is_grace(n) for n in merged_notes)
)

print(
    "Glissando endpoints preserved:",
    sum(has_glissando(n) for n in merged_notes)
)

print("Saved:", output_path)
