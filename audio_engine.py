import logging

import numpy as np


logger = logging.getLogger(__name__)
SAMPLE_RATE = 22050
MFCC_COUNT = 13
FEATURE_COUNT = MFCC_COUNT * 2 + 4 * 2


def _audio_fallback():
    return {
        "features": np.zeros(FEATURE_COUNT, dtype=np.float32),
        "signal_clarity": 0.0,
        "is_likely_noise": False,
        "duration": 0.0,
        "dominant_freq_hz": 0.0,
    }


def extract_audio_features(file_path):
    try:
        import librosa

        audio, sample_rate = librosa.load(
            file_path, sr=SAMPLE_RATE, mono=True
        )
        if audio.size == 0 or not np.isfinite(audio).all():
            return _audio_fallback()

        mfcc = librosa.feature.mfcc(
            y=audio, sr=sample_rate, n_mfcc=MFCC_COUNT
        )
        spectral_centroid = librosa.feature.spectral_centroid(
            y=audio, sr=sample_rate
        )
        spectral_bandwidth = librosa.feature.spectral_bandwidth(
            y=audio, sr=sample_rate
        )
        zero_crossing_rate = librosa.feature.zero_crossing_rate(audio)
        rms_energy = librosa.feature.rms(y=audio)
        spectral_flatness = librosa.feature.spectral_flatness(y=audio)

        summary_features = []
        for feature in (
            spectral_centroid,
            spectral_bandwidth,
            zero_crossing_rate,
            rms_energy,
        ):
            summary_features.extend(
                (float(np.mean(feature)), float(np.std(feature)))
            )

        features = np.concatenate(
            (
                np.mean(mfcc, axis=1),
                np.std(mfcc, axis=1),
                np.asarray(summary_features),
            )
        ).astype(np.float32)
        features = np.nan_to_num(features, copy=False)

        flatness = float(np.mean(spectral_flatness))
        average_rms = float(np.mean(rms_energy))
        rms_variation = float(np.std(rms_energy) / (average_rms + 1e-10))
        signal_clarity = float(np.clip(1.0 - flatness, 0.0, 1.0))

        spectrum = np.abs(np.fft.rfft(audio))
        if spectrum.size > 1 and np.any(spectrum[1:]):
            dominant_bin = int(np.argmax(spectrum[1:])) + 1
            dominant_freq_hz = dominant_bin * sample_rate / audio.size
        else:
            dominant_freq_hz = 0.0

        return {
            "features": features,
            "signal_clarity": signal_clarity,
            "is_likely_noise": (
                average_rms > 1e-5 and flatness >= 0.5 and rms_variation <= 0.2
            ),
            "duration": float(audio.size / sample_rate),
            "dominant_freq_hz": float(dominant_freq_hz),
        }
    except Exception as error:
        logger.warning("Could not extract audio features from %s: %s", file_path, error)
        return _audio_fallback()


def generate_spectrogram_fig(file_path):
    import matplotlib.pyplot as plt

    figure, axis = plt.subplots(figsize=(10, 4))
    figure.patch.set_facecolor("#121212")
    axis.set_facecolor("#121212")

    try:
        import librosa
        import librosa.display

        audio, sample_rate = librosa.load(
            file_path, sr=SAMPLE_RATE, mono=True
        )
        if audio.size == 0 or not np.isfinite(audio).all():
            raise ValueError("Audio file contains no usable samples")

        mel_spectrogram = librosa.feature.melspectrogram(
            y=audio, sr=sample_rate, n_mels=128
        )
        decibels = librosa.power_to_db(mel_spectrogram, ref=np.max)
        image = librosa.display.specshow(
            decibels,
            sr=sample_rate,
            x_axis="time",
            y_axis="mel",
            ax=axis,
            cmap="magma",
        )
        colorbar = figure.colorbar(image, ax=axis, format="%+2.0f dB")
        colorbar.set_label("Power (dB)", color="white")
        colorbar.ax.tick_params(colors="white")
        axis.set_title("Mel-Spectrogram", color="white")
    except Exception as error:
        logger.warning("Could not generate spectrogram for %s: %s", file_path, error)
        axis.set_title("Mel-Spectrogram unavailable", color="white")
        axis.text(
            0.5,
            0.5,
            "Audio could not be loaded",
            color="white",
            ha="center",
            va="center",
            transform=axis.transAxes,
        )

    axis.set_xlabel("Time (s)", color="white")
    axis.set_ylabel("Mel frequency", color="white")
    axis.tick_params(colors="white")
    for spine in axis.spines.values():
        spine.set_color("#777777")
    figure.tight_layout()
    return figure


def check_image_quality(image_path):
    try:
        import cv2
        from PIL import Image

        with Image.open(image_path) as image:
            rgb_image = np.asarray(image.convert("RGB"))
        gray_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2GRAY)
        blur_score = float(cv2.Laplacian(gray_image, cv2.CV_64F).var())
        brightness = float(np.mean(gray_image))

        if brightness < 50:
            quality_flag = "Low Light"
        elif blur_score < 100:
            quality_flag = "Blurry/Obstructed"
        else:
            quality_flag = "Clear"

        return {
            "blur_score": blur_score,
            "brightness": brightness,
            "quality_flag": quality_flag,
        }
    except Exception as error:
        logger.warning("Could not assess image quality for %s: %s", image_path, error)
        return {
            "blur_score": 0.0,
            "brightness": 0.0,
            "quality_flag": "Blurry/Obstructed",
        }