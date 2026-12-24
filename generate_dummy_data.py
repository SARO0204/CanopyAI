from array import array
import csv
import math
import random
import sys
import wave
from datetime import datetime, timedelta, timezone
from pathlib import Path


SAMPLE_RATE = 22050
DURATION_SECONDS = 4
OUTPUT_DIR = Path(__file__).resolve().parent / "sample_data"


def bird_call(time_seconds, frequency, phase):
    call_period = 0.72
    position = (time_seconds + phase) % call_period
    if position > 0.22:
        return 0.0

    envelope = math.sin(math.pi * position / 0.22) ** 2
    sweep = 180 * math.sin(math.pi * position / 0.22)
    return 0.65 * envelope * math.sin(
        2 * math.pi * (frequency + sweep) * time_seconds
    )


def animal_call(time_seconds, frequency, phase):
    position = (time_seconds + phase) % 1.8
    if position > 0.9:
        return 0.0

    envelope = math.sin(math.pi * position / 0.9) ** 2
    modulation = 1 + 0.12 * math.sin(2 * math.pi * 3 * time_seconds)
    return 0.7 * envelope * modulation * math.sin(
        2 * math.pi * frequency * time_seconds
    )


def white_noise(time_seconds, rng):
    del time_seconds
    return 0.32 * rng.uniform(-1.0, 1.0)


def write_wave(path, signal, seed):
    rng = random.Random(seed)
    frame_count = SAMPLE_RATE * DURATION_SECONDS
    samples = array("h")

    for frame in range(frame_count):
        time_seconds = frame / SAMPLE_RATE
        sample = max(-1.0, min(1.0, signal(time_seconds, rng)))
        samples.append(int(sample * 32767))

    if sys.byteorder != "little":
        samples.byteswap()

    with wave.open(str(path), "wb") as audio_file:
        audio_file.setnchannels(1)
        audio_file.setsampwidth(2)
        audio_file.setframerate(SAMPLE_RATE)
        audio_file.writeframes(samples.tobytes())


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    recordings = [
        ("bird_call_01.wav", "bird", "Forest edge", 22.4, "rhythmic bird call"),
        ("bird_call_02.wav", "bird", "Wetland clearing", 24.1, "rhythmic bird call"),
        ("bird_call_03.wav", "bird", "Canopy trail", 20.8, "rhythmic bird call"),
        ("animal_call_01.wav", "animal", "Forest edge", 21.7, ""),
        ("animal_call_02.wav", "animal", "Wetland clearing", 23.2, ""),
        ("wind_rain_01.wav", "noise", "Canopy trail", 19.6, "wind/rain"),
    ]
    base_time = datetime.now(timezone.utc)
    metadata_rows = []

    for index, (filename, kind, habitat, temperature, label) in enumerate(recordings):
        if kind == "bird":
            frequency = 1800 + index * 240
            signal = lambda t, rng, f=frequency, p=index * 0.08: bird_call(t, f, p)
        elif kind == "animal":
            frequency = 95 + (index - 3) * 28
            signal = lambda t, rng, f=frequency, p=index * 0.13: animal_call(t, f, p)
        else:
            signal = white_noise

        write_wave(OUTPUT_DIR / filename, signal, seed=index)
        metadata_rows.append(
            {
                "filename": filename,
                "timestamp": (base_time + timedelta(minutes=index * 5)).isoformat(
                    timespec="seconds"
                ),
                "location": f"Demo reserve sector {index + 1}",
                "habitat": habitat,
                "temperature_c": temperature,
                "known_label": label,
            }
        )

    with (OUTPUT_DIR / "metadata.csv").open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "filename",
                "timestamp",
                "location",
                "habitat",
                "temperature_c",
                "known_label",
            ],
        )
        writer.writeheader()
        writer.writerows(metadata_rows)


if __name__ == "__main__":
    main()
