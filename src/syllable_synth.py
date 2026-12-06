
import numpy as np
import soundfile as sf
from pathlib import Path

from vocal_synth import (
    SAMPLE_RATE,
    VOWEL_FORMANTS,
    generate_vowel,
    DIPHTHONGS
)
VOWEL_SOUNDS = set(VOWEL_FORMANTS) | set(DIPHTHONGS)

from consonant_synth import (
    FRICATIVES,
    PLOSIVES,
    generate_fricative,
    generate_plosive,
    generate_nasal,
    generate_voiced_fricative,
    generate_french_r,
    APPROXIMANT_FORMANTS,
    generate_approximant
)

from phoneme_map import get_phonemes


# Generate an individual phoneme
def generate_phoneme(
    phoneme, frequency, duration, profile=None
):

    if profile is None:
        profile = {}

    if phoneme in VOWEL_SOUNDS:
        return generate_vowel(
            frequency, 
            duration, 
            phoneme,
            **profile
        )

    elif phoneme in FRICATIVES:
        return generate_fricative(
            phoneme, duration
        )

    elif phoneme in PLOSIVES:
        return generate_plosive(
            phoneme, frequency, duration
        )

    elif phoneme in ["m", "n"]:
        return generate_nasal(
            phoneme, frequency, duration
        )

    elif phoneme in ["z", "v", "zh", "dh"]:
        return generate_voiced_fricative(
            phoneme, frequency, duration
        )

    elif phoneme == "r":
        return generate_french_r(
            frequency, duration
        )
    
    elif phoneme in APPROXIMANT_FORMANTS:

        return generate_approximant(
            phoneme,
            frequency,
            duration
        )


    else:
        raise ValueError(
            f"Unsupported phoneme: {phoneme}"
        )


def crossfade_audio(first, second, duration=0.025):

    overlap = min(
        round(duration * SAMPLE_RATE),
        len(first) // 2,
        len(second) // 2
    )

    if overlap < 2:
        return np.concatenate([first, second])

    transition = np.linspace(0, 1, overlap)

    fade_in = 0.5 - 0.5 * np.cos(
        np.pi * transition
    )

    fade_out = 1 - fade_in

    blended = (
        first[-overlap:] * fade_out
        + second[:overlap] * fade_in
    )

    return np.concatenate([
        first[:-overlap],
        blended,
        second[overlap:]
    ])

# Generate an entire sung syllable

def generate_syllable(lyric, frequency, duration):

    phonemes = get_phonemes(lyric)

    if not phonemes:
        raise ValueError(f"Unknown lyric: {lyric}")

    return generate_phoneme_sequence(
        phonemes, frequency, duration
    )



def generate_phoneme_sequence(
    phonemes, frequency, duration, profile=None
):

    if not phonemes:
        raise ValueError("Empty phoneme sequence")

    target_samples = round(duration * SAMPLE_RATE)

    if target_samples <= 0:
        return np.zeros(0)

    # Preferred consonant durations in seconds
    consonant_durations = {
        "p": 0.045,
        "t": 0.045,
        "k": 0.045,
        "b": 0.045,
        "d": 0.045,
        "g": 0.045,
        "s": 0.075,
        "sh": 0.075,
        "f": 0.065,
        "h": 0.060,
        "th": 0.065,
        "z": 0.065,
        "v": 0.065,
        "zh": 0.065,
        "dh": 0.060,
        "m": 0.080,
        "n": 0.080,
        "r": 0.055,
        "r_en": 0.065,
        "l": 0.065,
        "y": 0.055,
        "w": 0.055,
        "hw": 0.055
    }

    vowels = [
        p for p in phonemes
        if p in VOWEL_SOUNDS
    ]

    consonants = [
        p for p in phonemes
        if p not in VOWEL_SOUNDS
    ]

    crossfade_duration = min(
        0.015,
        duration / (4 * len(phonemes))
    )

    synthesis_duration = (
        duration
        + crossfade_duration * (len(phonemes) - 1)
    )

    preferred_total = sum(
        consonant_durations.get(p, 0.065)
        for p in consonants
    )

    if vowels:

        consonant_budget = min(
            preferred_total,
            synthesis_duration * 0.30
        )

    else:

        consonant_budget = synthesis_duration

    if preferred_total > 0:
        consonant_scale = (
            consonant_budget / preferred_total
        )
    else:
        consonant_scale = 0

    if vowels:

        vowel_duration = (
            synthesis_duration - consonant_budget
        ) / len(vowels)

    else:

        vowel_duration = 0

    audio = np.zeros(0)

    for phoneme in phonemes:

        if phoneme in VOWEL_SOUNDS:

            phoneme_duration = vowel_duration

        else:

            phoneme_duration = (
                consonant_durations.get(
                    phoneme, 0.065
                ) * consonant_scale
            )

        wave = generate_phoneme(
            phoneme,
            frequency,
            phoneme_duration,
            profile=profile
        )

        if len(audio) == 0:

            audio = wave

        else:

            audio = crossfade_audio(
                audio,
                wave,
                crossfade_duration
            )

    # Preserve exact musical duration
    if len(audio) < target_samples:

        audio = np.pad(
            audio,
            (0, target_samples - len(audio))
        )

    audio = audio[:target_samples]

    # Anti-click protection
    fade_samples = min(
        round(0.005 * SAMPLE_RATE),
        len(audio) // 2
    )

    if fade_samples > 1:

        fade = 0.5 - 0.5 * np.cos(
            np.linspace(0, np.pi, fade_samples)
        )

        audio[:fade_samples] *= fade
        audio[-fade_samples:] *= fade[::-1]

    return audio

    # Generate and blend phonemes
    for phoneme in phonemes:

        if phoneme in VOWEL_SOUNDS:
            phoneme_duration = vowel_duration

        else:
            phoneme_duration = consonant_duration

        wave = generate_phoneme(
            phoneme,
            frequency,
            phoneme_duration,
            profile=profile
        )

        if len(audio) == 0:
            audio = wave

        else:
            audio = crossfade_audio(
                audio,
                wave,
                crossfade_duration
            )

    # Preserve exact musical duration
    target_samples = round(duration * SAMPLE_RATE)

    if len(audio) < target_samples:

        audio = np.pad(
            audio,
            (0, target_samples - len(audio))
        )

    return audio[:target_samples]



# Test actual lyrics
if __name__ == "__main__":

    project_path = Path(__file__).resolve().parent.parent
    audio_path = project_path / "audio"

    sequence = []

    for lyric in ["mer", "bout", "jour", "nées", "de"]:

        wave = generate_syllable(
            lyric=lyric,
            frequency=220,
            duration=2
        )

        sequence.append(wave)
        sequence.append(np.zeros(SAMPLE_RATE // 2))

        print("Generated lyric:", lyric)

    sf.write(
        audio_path / "lyric_test.wav",
        np.concatenate(sequence),
        SAMPLE_RATE
    )

    print("Lyric synthesis successful!")
