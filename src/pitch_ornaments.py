
import numpy as np

from vocal_synth import SAMPLE_RATE


def apply_glissandi(
    frequencies,
    notes,
    phrase_start,
    slide_duration=0.180
):

    frequencies = frequencies.copy()

    endpoints = {
        n.get("glissando_id"): n
        for n in notes
        if n.get("glissando_role") == "stop"
        and n.get("glissando_id")
    }

    for event in notes:

        if event.get("glissando_role") != "start":
            continue

        slide_id = event.get("glissando_id")

        target = endpoints.get(slide_id)

        if target is None:

            print(
                "Glissando interrupted:",
                slide_id
            )

            continue

        start_time = float(
            event["start_seconds"]
        )

        target_time = float(
            target["start_seconds"]
        )

        start_frequency = float(
            event["frequency_hz"]
        )

        target_frequency = float(
            target["frequency_hz"]
        )

        available = target_time - start_time

        if available <= 0:
            continue

        duration = min(
            slide_duration,
            available
        )

        slide_start = target_time - duration

        start = max(
            0,
            round(
                (slide_start - phrase_start)
                * SAMPLE_RATE
            )
        )

        end = min(
            len(frequencies),
            round(
                (target_time - phrase_start)
                * SAMPLE_RATE
            )
        )

        length = end - start

        if length < 2:
            continue

        position = np.linspace(
            0, 1, length
        )

        # Smooth acceleration and deceleration

        position = (
            position**2
            * (3 - 2 * position)
        )

        # Interpolate logarithmic pitch,
        # rather than linear frequency.

        pitch_curve = (
            np.log2(start_frequency)
            + position * (
                np.log2(target_frequency)
                - np.log2(start_frequency)
            )
        )

        frequencies[start:end] = (
            2 ** pitch_curve
        )

        print(
            f"Applied glissando | "
            f"Measure {event['measure']} | "
            f"{event['pitch']} -> "
            f"{target['pitch']} | "
            f"{duration * 1000:.1f} ms"
        )

    return frequencies


def protect_ornament_pitch(
    frequencies,
    notes,
    phrase_start,
    transition_ms=12.0
):

    frequencies = frequencies.copy()

    transition_samples = max(
        1,
        round(
            transition_ms / 1000
            * SAMPLE_RATE
        )
    )

    for event in notes:

        is_grace = str(
            event.get("is_grace", "")
        ).strip().lower() == "true"

        ornament_type = str(
            event.get("ornament_type", "")
        ).strip().lower()

        if not is_grace and ornament_type not in {
            "trill",
            "mordent",
            "turn",
            "acciaccatura",
            "appoggiatura"
        }:

            continue

        start = max(
            0,
            round(
                (
                    float(event["start_seconds"])
                    - phrase_start
                ) * SAMPLE_RATE
            )
        )

        end = min(
            len(frequencies),
            start + round(
                float(event["duration_seconds"])
                * SAMPLE_RATE
            )
        )

        length = end - start

        if length <= 0:
            continue

        target = float(
            event["frequency_hz"]
        )

        original = frequencies[start:end].copy()

        weight = np.ones(length)

        edge = min(
            transition_samples,
            length // 3
        )

        if edge > 0:

            ramp = np.linspace(0, 1, edge)

            ramp = ramp**2 * (3 - 2 * ramp)

            weight[:edge] = ramp
            weight[-edge:] = ramp[::-1]

        frequencies[start:end] = 2 ** (

            (1 - weight)
            * np.log2(
                np.maximum(original, 1e-6)
            )

            + weight * np.log2(target)

        )

    return frequencies
