# Progress

Status log for the rebuild. Newest first. Conventions and rules live in `CLAUDE.md`; this file is only "where are we and what's next".

## Current focus: `integrity.py` (2026-12-07)

### Done
- ENVY: key-only SSH, VS Code Remote-SSH, tmux, uv 0.13, Python 3.14
- Mac: same Python 3.14 + uv (PlatformIO's venv removed from PATH)
- GRABMyo 1.1.0 downloaded to `~/data/grabmyo` on the ENVY internal SSD (~10 GB). About 45 files known missing.
- Repo created with `uv init --package`; `.gitignore` covers secrets, data, Parquet, models, notebooks; `.env` confirmed ignored with `git check-ignore`
- First commit pushed to `main` (`49c9c5e`), rebased onto GitHub's auto-created README commit
- `CLAUDE.md` written and committed
- Dependencies: `wfdb`, `pandas`, `python-dotenv`; dev: `pytest`
- `config.py` (`9b8677f`): `get_data_dir()`, `raw_dir()`, `reports_dir()`. Inputs must exist (error names the path), outputs are created. Tested: normal run, blank `SEMG_DATA_DIR`, typo'd path, missing `grabmyo/`.

### Next: `integrity.py` (outline agreed, not started)
Functions: `expected_records()` (`itertools.product` → 15,351 tuples), `record_stem()`, `check_record()` (problems: `missing_hea`, `missing_dat`, `wrong_size`, `bad_header`), `find_problems()` → DataFrame, `missing_urls()`.
Tests in `tests/test_integrity.py` (count, stem format, missing files, wrong size; use `tmp_path`).
Script `scripts/check_integrity.py` writes `reports/integrity/problems.csv` and `missing_urls.txt`, then prints a summary.
Order: `expected_records` + `record_stem` + 2 tests → `check_record` + 2 tests → `find_problems`, `missing_urls`, script → run on real data.
Open: check whether PhysioNet's `SHA256SUMS.txt` is in `~/data/grabmyo` (optional full checksum check later).

### After that
1. Copy the original thesis notebooks into `archive/`; find the cell where `Etiquetas` goes into the scaler/PCA (quote it in the README)
2. Fetch the missing files with `missing_urls.txt`; re-run the integrity check until clean
3. `loader.py` for one participant with `wfdb`
4. Time approximate entropy / Lyapunov on one participant

## Decisions
- **2026-12-07:** `SEMG_DATA_DIR=~/data` (full path in `.env`: `/home/santiago-montoya/data`). Raw data in `grabmyo/`; outputs in sibling `reports/`, `features/`, `models/`, `results/`. Paths built in `config.py`.
- **2026-12-07:** Data stays on the ENVY internal SSD; the external HDD is not used.
- **2026-12-04:** Main result is **cross-subject** (leave-one-subject-out). `GroupKFold(5)` by subject while developing, LOSO for final numbers. Within-session is a baseline only. Hyperparameters via nested CV inside the training subjects.
- **2026-12-04:** Preprocessing/features on the ENVY, training on the Mac (Parquet copied with `rsync`). Clone on the Mac only when training starts.
