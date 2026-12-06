
import gzip
import math
import csv
import xml.etree.ElementTree as ET

from pathlib import Path
from bisect import bisect_right

import numpy as np


ROOT = Path(__file__).resolve().parent.parent


# ==========================================
# EXTRACT ABLETON TEMPO AUTOMATION
# ==========================================

def extract_ableton_tempo(project_path):

    with gzip.open(project_path, "rb") as file:
        root = ET.fromstring(file.read())

    master = root.find(".//LiveSet/MasterTrack")

    if master is None:
        master = root.find(".//LiveSet/MainTrack")

    if master is None:
        raise ValueError("Master track not found")

    tempo = master.find(".//Tempo")

    if tempo is None:
        raise ValueError("Tempo parameter not found")

    target = tempo.find("AutomationTarget")

    if target is None:
        raise ValueError("Tempo automation target not found")

    target_id = target.attrib["Id"]

    points = []

    for envelope in master.findall(
        ".//AutomationEnvelope"
    ):

        pointee = envelope.find(".//PointeeId")

        if pointee is None:
            continue

        if pointee.attrib["Value"] != target_id:
            continue

        for event in envelope.findall(".//FloatEvent"):

            beat = float(event.attrib["Time"])
            bpm = float(event.attrib["Value"])

            if not math.isfinite(beat):
                raise ValueError("Invalid beat position")

            if not math.isfinite(bpm) or bpm <= 0:
                raise ValueError("Invalid BPM")

            points.append((beat, bpm))

    if not points:

        bpm = float(
            tempo.find("Manual").attrib["Value"]
        )

        return [(0.0, bpm)]

    points.sort(key=lambda point: point[0])

    # Preserve initial tempo, but remove Ableton's
    # negative-time initialization events.

    initial = [
        bpm for beat, bpm in points
        if beat <= 0
    ]

    positive = [
        (beat, bpm)
        for beat, bpm in points
        if beat >= 0
    ]

    if not positive or positive[0][0] > 0:

        bpm = (
            initial[-1]
            if initial
            else float(
                tempo.find("Manual").attrib["Value"]
            )
        )

        positive.insert(0, (0.0, bpm))

    return positive


# ==========================================
# EXACT INTEGRATION OF LINEAR TEMPO RAMPS
# ==========================================

def integrate_segment(length, bpm_start, bpm_end):

    if length <= 0:
        return 0.0

    difference = bpm_end - bpm_start

    if abs(difference) < 1e-8:

        return length * 60.0 / bpm_start

    return (
        60.0 * length
        * math.log1p(difference / bpm_start)
        / difference
    )


# ==========================================
# ABLETON TEMPO MAP
# ==========================================

class AbletonTempoMap:

    def __init__(self, project_path):

        self.points = extract_ableton_tempo(
            project_path
        )

        self.beats = [
            point[0] for point in self.points
        ]

        self.bpms = [
            point[1] for point in self.points
        ]

        self.seconds = [0.0]

        for index in range(1, len(self.points)):

            length = (
                self.beats[index]
                - self.beats[index - 1]
            )

            duration = integrate_segment(
                length,
                self.bpms[index - 1],
                self.bpms[index]
            )

            self.seconds.append(
                self.seconds[-1] + duration
            )


    def bpm_at(self, beat):

        beat = float(beat)

        index = max(
            0,
            bisect_right(self.beats, beat) - 1
        )

        if index >= len(self.beats) - 1:
            return self.bpms[-1]

        start = self.beats[index]
        end = self.beats[index + 1]

        position = (beat - start) / (end - start)

        return (
            self.bpms[index]
            + position * (
                self.bpms[index + 1]
                - self.bpms[index]
            )
        )


    def beat_to_seconds(self, beat):

        beat = float(beat)

        if beat < 0:
            raise ValueError("Negative score beat")

        index = max(
            0,
            bisect_right(self.beats, beat) - 1
        )

        elapsed = integrate_segment(
            beat - self.beats[index],
            self.bpms[index],
            self.bpm_at(beat)
        )

        return self.seconds[index] + elapsed


    def note_duration(self, start, duration):

        return (
            self.beat_to_seconds(start + duration)
            - self.beat_to_seconds(start)
        )


# ==========================================
# DIAGNOSTIC
# ==========================================

if __name__ == "__main__":

    import matplotlib.pyplot as plt

    project_path = (
        ROOT / "data"
        / "Clair de lune mix 02.12.26.als"
    )

    tempo_map = AbletonTempoMap(project_path)

    print("\nABLETON TEMPO IMPORT")
    print("=" * 50)

    print("Automation points:", len(tempo_map.points))

    for (beat, bpm), seconds in zip(
        tempo_map.points,
        tempo_map.seconds
    ):

        print(
            f"Beat {beat:10.4f} | "
            f"BPM {bpm:8.3f} | "
            f"Time {seconds:9.3f}s"
        )

    print("\nMinimum BPM:", min(tempo_map.bpms))
    print("Maximum BPM:", max(tempo_map.bpms))

    output = (
        ROOT / "data" / "analysis"
        / "ableton_tempo"
    )

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output / "automation_points.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "beat",
            "bpm",
            "seconds"
        ])

        for (beat, bpm), seconds in zip(
            tempo_map.points,
            tempo_map.seconds
        ):

            writer.writerow([
                beat,
                bpm,
                seconds
            ])

    plt.figure(figsize=(15, 5))

    plt.plot(
        tempo_map.beats,
        tempo_map.bpms,
        marker="o",
        markersize=3,
        label="Ableton automation"
    )

    plt.axhline(
        71,
        linestyle="--",
        alpha=0.5,
        label="Original MusicXML tempo"
    )

    plt.xlabel("Quarter-note beats")
    plt.ylabel("BPM")
    plt.title("Imported Ableton tempo automation")
    plt.legend()
    plt.grid(alpha=0.2)
    plt.tight_layout()

    plt.savefig(
        output / "ableton_tempo_map.png",
        dpi=160
    )

    plt.close()

    print("\nSaved:", output)
