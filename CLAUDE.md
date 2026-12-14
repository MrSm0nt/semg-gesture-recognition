# semg-gesture-recognition

Rebuild of my biomedical engineering thesis (Universidad EIA, 2025): classifying hand gestures from surface EMG (sEMG) with machine learning. The goal is a clean, reproducible, leak-free portfolio repo with honest results.

- Original thesis repo (archived, read-only, Colab notebooks): https://github.com/MrSmont/TdG-SantiagoMontoya
- Original notebooks go in `archive/`, untouched. Do not import from them.

## How to work with me

I'm learning to build real projects. I write the code; you guide.
- Ask me how I'd approach a step before suggesting code.
- Review what I write: point out bugs and explain why, but don't rewrite whole files.
- Small snippets to illustrate a concept are fine; full solutions only if I ask.

## Why this rebuild exists

The original notebooks fed the label column ("Etiquetas") into the scaler and PCA, so PC4 was essentially the label. The reported 95-100% accuracies are inflated. This repo must make that mistake impossible and explain it in the README.

## Environment

- **ENVY** (Ubuntu, 8 GB RAM): holds the data on its internal SSD (the external HDD is not used), runs loading/preprocessing/feature extraction. Long jobs run in `tmux`.
- **Mac** (Apple Silicon, 16 GB RAM): trains and evaluates models on the Parquet features, copied over with `rsync`. The repo is cloned there only when training starts.
- Python 3.14, managed with **uv**: `uv add <pkg>`, `uv run <script>`, `uv sync`. Never use `pip install`.
- Data location comes from `SEMG_DATA_DIR` in a `.env` file (never hardcoded, never committed). On the ENVY: `~/data`.
  - `grabmyo/`: raw PhysioNet download, read-only
  - `reports/`, `features/`, `models/`, `results/`: generated output, next to the raw data, never inside it
  - Build these paths in `config.py`, not in each script.
- Code and data stay separate: no data, Parquet, or `.env` files in git.
- Never commit or paste private keys, passphrases or tokens. SSH keys stay in `~/.ssh/`, outside the repo.


## Dataset: GRABMyo 1.1.0 (PhysioNet)

- Layout: `Session{1-3}/session{s}_participant{p}/session{s}_participant{p}_gesture{g}_trial{t}.{hea,dat}`
- 43 participants x 3 sessions x 17 gestures x 7 trials = **15,351 records**
- WFDB, format 16, **32 channels, 2048 Hz, 10,240 samples (5 s)**; every complete `.dat` is 655,360 bytes
- Channel names, in order, identical in all 15,351 headers (checked 2026-12-14): `F1`-`F16`, `U1`, `W1`-`W6`, `U2`, `U3`, `W7`-`W12`, `U4`
  - `F*` = forearm (16), `W*` = wrist (12), `U*` = unused (4; the authors' `grabmyo_convert_wfdb_to_mat.py` drops the same positions)
- This project uses forearm + wrist channels: 28 of the 32. Select them by name, never by position.
- Gain and baseline differ per channel in the headers. `wfdb` converts to mV.
- In format 16, the raw value `-32768` means "invalid sample"; `wfdb` returns it as `NaN`.
- Gesture names: `MotionSequence.txt`, gestures 1-17 (17 = Rest)
- `RECORDS` lists every record twice and its last line has no trailing newline. The loader must dedupe it, or discover records with `glob` instead of reading `RECORDS`.
- `grabmyo_feature_extraction.m` is the dataset authors' MATLAB feature extraction. Use it as a reference to validate our Python features (no MATLAB license available, so port and compare).
- The local copy on the ENVY is complete (checked 2026-12-11: 0 problems). To check again: `uv run scripts/check_integrity.py`. It writes `problems.csv` and `missing_urls.txt` to `~/data/reports/integrity/`; if files are missing, fetch them from that folder with:
  `wget -c -x -nH --cut-dirs=3 -P ~/data/grabmyo -i missing_urls.txt`
  Test it with one URL first and confirm the file lands next to its siblings in the same `Session*/session*_participant*/` folder.

## Code conventions

- `src/` layout package: `src/semg_gesture_recognition/`
- Planned modules: `integrity`, `loader`, `preprocessing`, `features`, `evaluation`
- `pathlib.Path` everywhere, type hints, small functions that can be tested
- Input paths must already exist (fail with a clear error that names the path); output folders get created (`mkdir(parents=True, exist_ok=True)`)
- Imports grouped: standard library, blank line, third-party
- Feature output: Parquet, one row per sample unit, keeping `session`, `subject`, `gesture`, `trial` (and `channel` or window index where relevant) as columns
- Libraries: wfdb, numpy, scipy, pandas, pyarrow, scikit-learn, antropy, nolds

## Evaluation rules (non-negotiable)

- Everything that learns from data (scalers, PCA, feature selection, models) lives inside an sklearn `Pipeline` and is fit on the training split only.
- Splits are by trial, session or subject, never by random rows from the same recording.
- Main result: **cross-subject**, leave-one-subject-out (`LeaveOneGroupOut`, groups = subject). Report mean ± std across subjects. Use `GroupKFold(5)` by subject while developing; full LOSO only for final numbers.
- Within-session results are a baseline only, never the headline.
- Hyperparameters are tuned with nested CV inside the training subjects; the test subject never influences any choice.
- Windowing happens after splitting; windows from one record never appear in both train and test.
- Labels never enter any feature transform.
- Report which split strategy every number comes from.

## Testing

- pytest
- Feature functions are tested on synthetic signals with known answers (e.g. RMS of a sine wave)
- Where possible, compare features against the MATLAB reference on the same record

## Open design questions

- Short windows vs one feature vector per trial
- Are approximate entropy and Lyapunov exponent too slow? Time them on one participant first.
- Include Rest (gesture 17) as a class or not

## Progress

Track status and next steps in `docs/progress.md`, not here.
