
import numpy as np
from scipy.signal import butter, sosfilt
from vocal_synth import SAMPLE_RATE


def insert_sampled_breaths(
    audio,
    phrases,
    volume=0.0125,
    minimum_rest=0.24,
    maximum_duration=0.38
):
    rng = np.random.default_rng(42)
    previous_end = 0.0
    breath_count = 0

    for phrase in phrases:

        phrase_start = float(
            phrase[0]["start_seconds"]
        )

        rest = phrase_start - previous_end

        # Leave silence on both sides.
        available = min(
            maximum_duration,
            rest - 0.10
        )

        if rest >= minimum_rest and available >= 0.18:

            duration = available * rng.uniform(0.90, 1.0)
            length = round(duration * SAMPLE_RATE)

            # Unvoiced inhalation without recorded singing.
            noise = rng.normal(0, 1, length)

            filters = butter(
                2,
                [450, 4500],
                btype="bandpass",
                fs=SAMPLE_RATE,
                output="sos"
            )

            breath = sosfilt(filters, noise)

            position = np.linspace(0, 1, length)

            envelope = np.interp(
                position,
                [0, 0.15, 0.45, 0.75, 1],
                [0, 0.25, 1, 0.45, 0]
            )

            breath *= envelope

            peak = np.max(np.abs(breath))

            if peak > 0:
                breath /= peak

            breath *= volume * rng.uniform(0.8, 1.1)

            end = round(
                (phrase_start - 0.05) * SAMPLE_RATE
            )

            start = end - length

            earliest = round(
                (previous_end + 0.05) * SAMPLE_RATE
            )

            # Reject any breath overlapping rendered vocals.
            if start >= earliest and end <= len(audio):

                region = audio[start:end]

                if np.max(np.abs(region)) < 0.0001:
                    audio[start:end] += breath
                    breath_count += 1

        previous_end = max(
            float(note["start_seconds"])
            + float(note["duration_seconds"])
            for note in phrase
        )

    print(f"Quiet inhalations inserted: {breath_count}")

    return audio
