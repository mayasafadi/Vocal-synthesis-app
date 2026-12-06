
import re
import numpy as np

from music21 import converter, tempo, expressions


# ==========================================
# INTERPRETATION SETTINGS
# ==========================================

RALL_FACTOR = 0.75
ACCEL_FACTOR = 1.20
DEFAULT_BPM = 120.0
TEMPO_RESOLUTION = 0.01
DEFAULT_TRANSITION_BEATS = 4.0


# ==========================================
# EXTRACT TEMPO INSTRUCTIONS
# ==========================================

def extract_tempo_instructions(score):

    instructions = []

    for part in score.parts:

        for element in part.recurse():

            beat = float(
                element.getOffsetInHierarchy(part)
            )

            if isinstance(
                element, tempo.MetronomeMark
            ):

                bpm = element.getQuarterBPM()

                if bpm is not None and bpm > 0:

                    instructions.append(
                        (beat, "bpm", float(bpm))
                    )

            if isinstance(
                element, expressions.TextExpression
            ):

                text = str(
                    element.content
                ).lower().strip()

                text = re.sub(
                    r"[.\s]+", " ", text
                ).strip()

                if text.startswith(
                    ("rall", "rit", "rallentando")
                ):

                    instructions.append(
                        (beat, "slow", text)
                    )

                elif text.startswith(
                    ("accel", "stringendo")
                ):

                    instructions.append(
                        (beat, "fast", text)
                    )

                elif text.startswith(
                    ("a tempo", "tempo primo", "tempo i")
                ):

                    instructions.append(
                        (beat, "restore", text)
                    )

    priority = {
        "restore": 0,
        "bpm": 1,
        "slow": 2,
        "fast": 2
    }

    return sorted(
        set(instructions),
        key=lambda x: (
            x[0],
            priority[x[1]]
        )
    )


# ==========================================
# VARIABLE TEMPO MAP
# ==========================================

class TempoMap:

    def __init__(
        self,
        score,
        rall_factor=RALL_FACTOR,
        accel_factor=ACCEL_FACTOR
    ):

        self.instructions = (
            extract_tempo_instructions(score)
        )

        self.end_beat = max(
            float(part.highestTime)
            for part in score.parts
        )

        self.beats = np.linspace(
            0,
            self.end_beat,
            max(
                2,
                int(np.ceil(
                    self.end_beat / TEMPO_RESOLUTION
                )) + 1
            )
        )

        self.bpms = np.full(
            len(self.beats),
            DEFAULT_BPM
        )

        current_bpm = DEFAULT_BPM
        restore_bpm = DEFAULT_BPM

        for index, instruction in enumerate(
            self.instructions
        ):

            beat, kind, value = instruction

            if kind == "bpm":

                current_bpm = float(value)
                restore_bpm = current_bpm

                self.bpms[
                    self.beats >= beat
                ] = current_bpm

            elif kind == "restore":

                current_bpm = restore_bpm

                self.bpms[
                    self.beats >= beat
                ] = current_bpm

            elif kind in ("slow", "fast"):

                restore_bpm = current_bpm

                future_boundaries = [
                    item[0]
                    for item in
                    self.instructions[index + 1:]
                    if item[0] > beat
                ]

                if future_boundaries:

                    end = min(future_boundaries)

                else:

                    end = min(
                        beat + DEFAULT_TRANSITION_BEATS,
                        self.end_beat
                    )

                if end <= beat:
                    continue

                factor = (
                    rall_factor
                    if kind == "slow"
                    else accel_factor
                )

                target = current_bpm * factor

                mask = (
                    (self.beats >= beat)
                    & (self.beats < end)
                )

                position = (
                    (self.beats[mask] - beat)
                    / (end - beat)
                )

                # Smooth musical transition

                position = (
                    position ** 2
                    * (3 - 2 * position)
                )

                self.bpms[mask] = (
                    current_bpm
                    + (target - current_bpm)
                    * position
                )

                self.bpms[
                    self.beats >= end
                ] = target

                current_bpm = target

        # Convert BPM to seconds per beat

        seconds_per_beat = (
            60.0 / self.bpms
        )

        beat_intervals = np.diff(self.beats)

        # Numerical integration

        time_intervals = (
            beat_intervals
            * (
                seconds_per_beat[:-1]
                + seconds_per_beat[1:]
            )
            / 2
        )

        self.seconds = np.concatenate(
            ([0.0], np.cumsum(time_intervals))
        )


    def beat_to_seconds(self, beat):

        return float(
            np.interp(
                beat,
                self.beats,
                self.seconds
            )
        )


    def note_duration(self, start, duration):

        return (
            self.beat_to_seconds(start + duration)
            - self.beat_to_seconds(start)
        )


    def bpm_at(self, beat):

        return float(
            np.interp(
                beat,
                self.beats,
                self.bpms
            )
        )


# ==========================================
# DIAGNOSTIC TEST
# ==========================================

if __name__ == "__main__":

    from pathlib import Path
    import matplotlib.pyplot as plt

    ROOT = Path(__file__).resolve().parent.parent

    score_path = (
        ROOT / "data"
        / "Clair de lune 01.12.2026.mxl"
    )

    score = converter.parse(score_path)

    tempo_map = TempoMap(score)

    print("\nTEMPO INTERPRETATION")
    print("=" * 50)

    for beat, kind, value in tempo_map.instructions:

        print(
            f"Beat {beat:8.2f} | "
            f"{kind:8} | {value}"
        )

    print(
        "\nMinimum BPM:",
        round(min(tempo_map.bpms), 2)
    )

    print(
        "Maximum BPM:",
        round(max(tempo_map.bpms), 2)
    )

    print(
        "Total duration:",
        round(tempo_map.seconds[-1], 2),
        "seconds"
    )

    output = (
        ROOT / "data" / "analysis"
        / "tempo_interpretation"
    )

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    np.savetxt(
        output / "tempo_map.csv",
        np.column_stack([
            tempo_map.beats,
            tempo_map.bpms,
            tempo_map.seconds
        ]),
        delimiter=",",
        header="beat,bpm,seconds",
        comments=""
    )

    plt.figure(figsize=(14, 5))

    plt.plot(
        tempo_map.beats,
        tempo_map.bpms,
        label="Expressive tempo"
    )

    plt.axhline(
        71,
        linestyle="--",
        label="Original constant tempo"
    )

    plt.xlabel("Score position (quarter-note beats)")
    plt.ylabel("Tempo (BPM)")
    plt.title("Automatic musical tempo interpretation")
    plt.legend()
    plt.grid(alpha=0.2)
    plt.tight_layout()

    plt.savefig(
        output / "tempo_map.png",
        dpi=160
    )

    plt.close()

    print("\nSaved analysis:", output)
