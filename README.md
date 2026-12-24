# CanopyAI

**Multimodal field intelligence for conservation bioacoustics and wildlife discovery.**

Field teams can be overwhelmed by noisy recordings and blurry camera-trap photos. CanopyAI sorts the evidence and its uncertainty, helping teams focus review and field time on the signals and sites that matter.

## What It Does

- **Acoustic Signal Triage (`audio_engine.py`):** Separates known calls, novel signals, ambiguous audio, and wind/rain noise, with spectrogram inspection.
- **Camera-Trap Vision QA:** Flags blurry, obstructed, or low-light frames before manual review.
- **Open-Set Novelty Clustering (`ml_engine.py`):** Groups recurring unknown vocalizations so ecologists can prioritize potential new or rare species.
- **Bias-Corrected Occupancy & Site Optimizer (`ghost_engine.py`):** Accounts for imperfect detection and uses offline MILP optimization to prioritize limited field sensors.
- **Multilingual Research Assistant (`adaption_brain.py`):** Answers questions from live survey data in English, Tamil, and Hindi.

## User Flow

1. Public product landing page → SQLite-backed Sign Up / Sign In
2. One-click Demo Researcher access on the Sign In screen
3. Multi-page analytics dashboard with `.wav`, `.jpg`, and `.csv` ingestion

## Tech Stack

Python · Streamlit · SciPy · Librosa · OpenCV · Pillow · Matplotlib · SQLite · Adaption SDK

## Run Locally

```bash
git clone https://github.com/SARO0204/CanopyAI.git
cd CanopyAI && pip install -r requirements.txt
streamlit run app.py
```

Use **Continue with Demo Researcher Account** on the Sign In screen to try the dashboard right away.
