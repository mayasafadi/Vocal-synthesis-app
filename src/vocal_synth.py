
import numpy as np
import soundfile as sf
from pathlib import Path

SAMPLE_RATE = 44100

# Approximate vowel formant frequencies in Hz


VOWEL_FORMANTS = {

    # Existing vowels
    "ah": [730, 1090, 2440],
    "ee": [270, 2290, 3010],
    "oo": [300, 870, 2240],
    "eh": [530, 1840, 2480],
    "oh": [570, 840, 2410],
    "uh": [500, 1500, 2500],
    "uu": [300, 1750, 2400],

    # Additional French vowels
    "ay": [450, 1950, 2600],
    "eu": [400, 1600, 2400],
    "oe": [550, 1550, 2400],
    "aw": [500, 950, 2500],

    # Additional English vowels
    "ih": [400, 1990, 2550],
    "ae": [660, 1720, 2410],
    "uh_strong": [640, 1200, 2400],
    "book": [440, 1020, 2240],
    "er": [490, 1350, 1700],

    # French nasal vowel approximations
    "an": [650, 1200, 2500],
    "en_nasal": [550, 1750, 2500],
    "on": [450, 850, 2300]
}



FORMANT_BANDWIDTHS = [100, 150, 200]
FORMANT_STRENGTHS = [1.0, 0.7, 0.4]


DIPHTHONGS = {
    "ai": ("ah", "ih"),
    "ei": ("ay", "ih"),
    "oi": ("aw", "ih"),
    "au": ("ah", "book"),
    "ou": ("oh", "book")
}

# Generate a sustained synthetic vowel

def generate_vowel(
    frequency,
    duration,
    vowel="ah",
    vibrato_rate=5.5,
    vibrato_depth=25,
    vibrato_delay=0.2,
    attack=0.04,
    release=0.06,
    dynamics=1.0,
    formant_scale=1.0,
    brightness=1.0
):

    t = np.arange(
        round(duration * SAMPLE_RATE)
    ) / SAMPLE_RATE

    if len(t) == 0:
        return np.zeros(0)

    wave = np.zeros(len(t))

    
    if vowel in DIPHTHONGS:

        first, second = DIPHTHONGS[vowel]

        first_formants = np.array(
            VOWEL_FORMANTS[first]
        )

        second_formants = np.array(
            VOWEL_FORMANTS[second]
        )

        # Begin the transition at 70% of the note
        transition = np.clip(
            (t / duration - 0.7) / 0.3,
            0,
            1
        )

        # Smooth the transition
        transition = (
            transition ** 2
            * (3 - 2 * transition)
        )

        formants = (
            first_formants[:, None]
            * (1 - transition)
            + second_formants[:, None]
            * transition
        )

    else:

        formants = VOWEL_FORMANTS[vowel]
    formants = np.asarray(formants) * formant_scale

    # Gradually introduce vibrato
    vibrato_envelope = np.clip(
        (t - vibrato_delay) / 0.3,
        0,
        1
    )

    # Pitch variation in cents
    pitch_variation = (
        vibrato_depth
        * vibrato_envelope
        * np.sin(2 * np.pi * vibrato_rate * t)
    )

    # Convert cents into frequency
    instantaneous_frequency = (
        frequency * 2 ** (pitch_variation / 1200)
    )

    # Calculate continuous oscillator phase
    phase = (
        2 * np.pi
        * np.cumsum(instantaneous_frequency)
        / SAMPLE_RATE
    )

    # Harmonic and formant synthesis
    for h in range(1, 61):

        harmonic_frequency = frequency * h

        if h * np.max(instantaneous_frequency) >= SAMPLE_RATE / 2:
            break

        resonance = 0.02

        for formant, bandwidth, strength in zip(
            formants,
            FORMANT_BANDWIDTHS,
            FORMANT_STRENGTHS
        ):

            resonance += strength * np.exp(
                -0.5 * (
                    (harmonic_frequency - formant)
                    / bandwidth
                ) ** 2
            )

        # Additional nasal resonance
        if vowel in ["an", "en_nasal", "on"]:

            nasal_resonance = 0.7 * np.exp(
                -0.5 * (
                    (harmonic_frequency - 280) / 120
                ) ** 2
            )

            resonance += nasal_resonance

            # Approximate nasal antiresonance
            resonance *= (
                1 - 0.6 * np.exp(
                    -0.5 * (
                        (harmonic_frequency - 1000) / 180
                    ) ** 2
                )
            )

        amplitude = resonance / (h ** (1 / brightness))

        wave += amplitude * np.sin(h * phase)

    # Normalize
    peak = np.max(np.abs(wave))

    if peak > 0:
        wave = wave / peak

    # Attack and release envelope
    attack_samples = min(
        round(attack * SAMPLE_RATE),
        len(wave) // 2
    )

    release_samples = min(
        round(release * SAMPLE_RATE),
        len(wave) // 2
    )

    if attack_samples > 0:
        wave[:attack_samples] *= np.linspace(
            0, 1, attack_samples
        )

    if release_samples > 0:
        wave[-release_samples:] *= np.linspace(
            1, 0, release_samples
        )

    # Subtle dynamic movement
    dynamic_envelope = (
        0.85 + 0.15 * np.sin(np.pi * t / duration)
    )

    wave *= dynamic_envelope

    return wave * 0.5 * dynamics



# Test all monophthongs
if __name__ == "__main__":

    project_path = Path(__file__).resolve().parent.parent
    audio_path = project_path / "audio"

    vowel_sequence = []

    for vowel in VOWEL_FORMANTS:

        test_audio = generate_vowel(
            frequency=220,
            duration=2,
            vowel=vowel
        )

        sf.write(
            audio_path / f"vowel_{vowel}.wav",
            test_audio,
            SAMPLE_RATE
        )

        vowel_sequence.append(test_audio)
        vowel_sequence.append(np.zeros(SAMPLE_RATE // 2))

        print("Generated vowel:", vowel)

    combined_audio = np.concatenate(vowel_sequence)

    sf.write(
        audio_path / "vowel_test.wav",
        combined_audio,
        SAMPLE_RATE
    )

    print("Formant synthesis successful!")
