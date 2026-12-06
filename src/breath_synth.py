
import numpy as np

from scipy.signal import butter, sosfilt
from vocal_synth import SAMPLE_RATE


# ==========================================
# GENERATE AN INHALATION
# ==========================================


def generate_breath(
    duration=0.35,
    volume=0.035,
    brightness=1.0
):

    samples = round(duration * SAMPLE_RATE)

    if samples < 3:
        return np.zeros(max(samples, 0))

    t = np.arange(samples) / SAMPLE_RATE
    position = np.linspace(0, 1, samples)

    noise = np.random.normal(0, 1, samples)

    def noise_band(low, high):

        filt = butter(
            2,
            [low * brightness, high * brightness],
            btype="bandpass",
            fs=SAMPLE_RATE,
            output="sos"
        )

        signal = sosfilt(filt, noise)

        return signal / (
            np.sqrt(np.mean(signal**2)) + 1e-9
        )

    # Different components of inhaled airflow

    throat = noise_band(250, 950)
    mouth = noise_band(950, 2600)
    air = noise_band(2600, 6500)

    # Changing mouth and throat resonances

    movement = np.sin(np.pi * position)

    breath = (
        throat * (0.20 + 0.15 * movement)
        + mouth * (0.50 - 0.20 * position)
        + air * (0.10 + 0.15 * position)
    )

    # Irregular, non-periodic airflow

    control_points = np.linspace(
        0, duration, 12
    )

    control_values = np.random.uniform(
        0.75, 1.20, 12
    )

    airflow = np.interp(
        t,
        control_points,
        control_values
    )

    # Asymmetric inhalation envelope

    peak_position = np.random.uniform(
        0.30, 0.48
    )

    envelope = np.interp(
        position,
        [0, 0.08, peak_position, 0.75, 1],
        [0, 0.12, 1.0, 0.45, 0]
    )

    envelope = envelope ** 1.4

    breath *= airflow * envelope

    # Prevent clicks at both boundaries

    fade = min(
        round(0.012 * SAMPLE_RATE),
        samples // 2
    )

    if fade > 0:

        breath[:fade] *= np.linspace(
            0, 1, fade
        )

        breath[-fade:] *= np.linspace(
            1, 0, fade
        )

    peak = np.max(np.abs(breath))

    if peak > 0:
        breath /= peak

    return breath * volume


# ==========================================
# INSERT BREATHS BETWEEN PHRASES
# ==========================================

def insert_breaths(
    audio,
    phrases,
    volume=0.035,
    brightness=1.0,
    minimum_rest=0.22,
    maximum_duration=0.55
):

    previous_end = 0.0
    breath_count = 0

    for phrase in phrases:

        phrase_start = float(
            phrase[0]["start_seconds"]
        )

        rest = phrase_start - previous_end

        if rest >= minimum_rest:

            # Slightly different timing for each singer

            separation = np.random.uniform(
                0.015, 0.030
            )

            duration = min(
                maximum_duration,
                rest - separation - 0.010
            )

            duration *= np.random.uniform(
                0.85, 1.0
            )

            breath_end = (
                phrase_start - separation
            )

            breath_start = (
                breath_end - duration
            )

            breath = generate_breath(
                duration=duration,
                volume=volume * np.random.uniform(
                    0.85, 1.15
                ),
                brightness=brightness
            )

            start = max(
                0,
                round(
                    breath_start * SAMPLE_RATE
                )
            )

            end = min(
                start + len(breath),
                len(audio)
            )

            if end > start:

                audio[start:end] += (
                    breath[:end - start]
                )

                breath_count += 1

        previous_end = max(
            float(note["start_seconds"])
            + float(note["duration_seconds"])
            for note in phrase
        )

    print(f"Breaths inserted: {breath_count}")

    return audio

# ==========================================
# EXPRESSIVE BREATH PLACEMENT
# ==========================================

def prepare_breath_phrases(
    notes,
    breath_positions,
    minimum_note_duration=0.12
):

    # Copy notes to preserve original score data

    notes = [dict(note) for note in notes]

    notes.sort(
        key=lambda n: float(n["start_seconds"])
    )

    phrases = []
    current_phrase = []

    for index, note in enumerate(notes):

        current_phrase.append(note)

        if index == len(notes) - 1:

            phrases.append(current_phrase)
            break

        next_note = notes[index + 1]

        start = float(note["start_seconds"])

        duration = float(
            note["duration_seconds"]
        )

        end = start + duration

        next_start = float(
            next_note["start_seconds"]
        )

        gap = next_start - end

        # Check for a manually marked breath

        if index in breath_positions:

            desired_gap = breath_positions[index]

            shortening = max(
                0,
                desired_gap - gap
            )

            maximum_shortening = max(
                0,
                duration - minimum_note_duration
            )

            shortening = min(
                shortening,
                maximum_shortening
            )

            note["duration_seconds"] = (
                duration - shortening
            )

            phrases.append(current_phrase)

            current_phrase = []

            print(
                f"Expressive breath after "
                f"{note['lyric']} "
                f"| Note shortened by "
                f"{shortening * 1000:.0f} ms"
            )

        # Preserve existing phrase boundaries

        elif gap > 0.001:

            phrases.append(current_phrase)

            current_phrase = []

    return phrases
