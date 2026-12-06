
import csv
import argparse

from staff_text_lyrics import (
    extract_staff_lyrics,
    assign_staff_lyrics
)
from pathlib import Path
from music21 import converter, note, stream

from score_interpretation import TempoMap
from ableton_tempo import AbletonTempoMap
from ornament_interpretation import allocate_grace_notes
from glissando_interpretation import extract_glissandi
from collections import Counter


ROOT = Path(__file__).resolve().parent.parent

DEFAULT_SCORE = (
    ROOT / "data"
    / "Clair de lune 01.12.2026.mxl"
)

OUTPUT_PATH = ROOT / "data" / "vocal_notes.csv"


# ==========================================
# SCORE READING
# ==========================================

def get_internal_voice_name(n, base_name):

    voice = n.getContextByClass(stream.Voice)

    if voice is None:
        return base_name

    voice_id = str(voice.id)

    if voice_id == "1":
        return base_name

    if voice_id.isdigit():

        number = int(voice_id)

        if 2 <= number <= 26:
            suffix = chr(96 + number)
            return f"{base_name}{suffix}"

    return f"{base_name}_voice_{voice_id}"

def read_score(
    score_path,
    tempo_mode="automatic",
    tempo_path=None
):

    score = converter.parse(str(score_path))
    glissandi = extract_glissandi(score)

    # Select timing engine

    if tempo_mode == "automatic":

        tempo_map = TempoMap(score)

    elif tempo_mode == "custom":

        if tempo_path is None:
            raise ValueError(
                "Custom mode requires a tempo file"
            )

        tempo_map = AbletonTempoMap(tempo_path)

    else:

        raise ValueError(
            f"Unknown tempo mode: {tempo_mode}"
        )

    print("\nVOCAL SCORE READER")
    print("=" * 50)
    print("Score:", score_path)
    print("Tempo mode:", tempo_mode)
    print("Vocal parts:", len(score.parts))

    events = []
    part_totals = Counter(
        part.partName or "Voice"
        for part in score.parts
    )

    part_counts = Counter()

    # Extract musical events

    for part in score.parts:

        has_lyrics = any(
            isinstance(n, note.Note)
            and bool(n.lyric and n.lyric.strip())
            for n in part.recurse().notes
        )

        if not has_lyrics:
            print(
                f"Skipping {part.partName}: "
                "no written lyrics"
            )
            continue

        # Assign unique vocal part names

        base_name = part.partName or "Voice"

        part_counts[base_name] += 1

        if part_totals[base_name] > 1:
            voice_name = (
                f"{base_name} "
                f"{part_counts[base_name]}"
            )
        else:
            voice_name = base_name

        note_count = 0
        grace_count = 0

        staff_event_start = len(events)

        staff_lyrics = extract_staff_lyrics(part)

        for n in part.recurse().notes:

            if not isinstance(n, note.Note):
                continue

            start_beat = float(
                n.getOffsetInHierarchy(part)
            )

            duration_beats = float(
                n.quarterLength
            )

            start_seconds = (
                tempo_map.beat_to_seconds(
                    start_beat
                )
            )

            duration_seconds = (
                tempo_map.note_duration(
                    start_beat,
                    duration_beats
                )
            )

            if n.duration.isGrace:
                grace_count += 1
  
            slide_data = glissandi.get(id(n), {})
            events.append({

                "part": get_internal_voice_name(
                    n,
                    voice_name
                ),

                "pitch": n.pitch.nameWithOctave,

                "start_beat": start_beat,

                "duration_beats": duration_beats,

                "lyric": n.lyric or "",
                "syllabic": (
                    n.lyrics[0].syllabic or ""
                    if n.lyrics else ""
                ),

                "tie": n.tie.type if n.tie else "",

                "midi_pitch": n.pitch.midi,

                "frequency_hz": n.pitch.frequency,

                "measure": n.measureNumber,

                "is_grace": bool(n.duration.isGrace),

                "glissando_id": slide_data.get(
                    "glissando_id", ""
                ),

                "glissando_role": slide_data.get(
                    "glissando_role", ""
                ),

                "glissando_target_hz": slide_data.get(
                    "glissando_target_hz", ""
                ),

                "start_seconds": start_seconds,

                "duration_seconds": duration_seconds

            })

            note_count += 1
        assigned = assign_staff_lyrics(
            events[staff_event_start:],
            staff_lyrics
        )

        if assigned:
            print(
                f"Staff-text syllables assigned: {assigned}"
            )
        print(
            f"{voice_name}: "
            f"{note_count} notes | "
            f"{grace_count} grace notes"
        )

    events = allocate_grace_notes(
        events,
        tempo_map
)

    return events


# ==========================================
# EXPORT EVENTS
# ==========================================

def export_events(events, output_path):

    if not events:
        raise ValueError("No vocal notes found")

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

    duration = max(
        event["start_seconds"]
        + event["duration_seconds"]
        for event in events
    )

    print("\nSCORE EXTRACTION COMPLETE")
    print("Total notes:", len(events))
    print("Duration:", round(duration, 3), "seconds")
    print("Saved:", output_path)


# ==========================================
# COMMAND-LINE INTERFACE
# ==========================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Score-driven vocal event extraction"
    )

    parser.add_argument(
        "--score",
        type=Path,
        default=DEFAULT_SCORE
    )

    parser.add_argument(
        "--tempo-mode",
        choices=["automatic", "custom"],
        default="automatic"
    )

    parser.add_argument(
        "--tempo-file",
        type=Path,
        default=None
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_PATH
    )

    args = parser.parse_args()

    events = read_score(
        score_path=args.score,
        tempo_mode=args.tempo_mode,
        tempo_path=args.tempo_file
    )

    export_events(events, args.output)
