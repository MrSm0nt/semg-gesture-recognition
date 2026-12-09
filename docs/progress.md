# Progress

Status log for the rebuild. Newest first. Conventions and rules live in `CLAUDE.md`; this file is only "where are we and what's next".

## Current focus: tests + script for `integrity.py` (2026-12-09)

### Done
- ENVY: key-only SSH, VS Code Remote-SSH, tmux, uv 0.13, Python 3.14
- Mac: same Python 3.14 + uv (PlatformIO's venv removed from PATH)
- GRABMyo 1.1.0 downloaded to `~/data/grabmyo` on the ENVY internal SSD (~10 GB). About 45 files known missing.
- Repo created with `uv init --package`; `.gitignore` covers secrets, data, Parquet, models, notebooks; `.env` confirmed ignored with `git check-ignore`
- First commit pushed to `main` (`49c9c5e`), rebased onto GitHub's auto-created README commit
- `CLAUDE.md` written and committed
- Dependencies: `wfdb`, `pandas`, `python-dotenv`; dev: `pytest`
- `config.py` (`9b8677f`): `get_data_dir()`, `raw_dir()`, `reports_dir()`. Inputs must exist (error names the path), outputs are created. Tested: normal run, blank `SEMG_DATA_DIR`, typo'd path, missing `grabmyo/`.

- `integrity.py` (`0e168d7`, 2026-12-09): `expected_records()`, `record_stem()`, `check_record()` (problems: `missing_hea`, `missing_dat`, `wrong_size`, `bad_header`), `header_ok()` (first header line must read `<name> 32 2048 10240`; confirmed against a real record), `find_problems()` → DataFrame, `missing_urls()`. `missing_urls()` maps each problem to the file to fetch again with `PROBLEM_TO_EXT` (`bad_header` → `.hea`, `wrong_size` → `.dat`) and dedupes. Checked by hand in the REPL.
- `integrity.py` fixes (2026-12-09): `find_problems()` raises `FileNotFoundError` naming the path if `raw_dir` isn't a folder; `header_ok()` returns `False` (no `IndexError`) when the first line has fewer than 4 fields; indentation fixed in `missing_urls()` and `PROBLEM_TO_EXT`.
- `tests/test_integrity.py` started (2026-12-09): `test_check_record` (complete record in `tmp_path` → no problems). Passes.
- VS Code: interpreter set to `.venv` (`.vscode/settings.json`, gitignored) so Pylance resolves the package imports.

### Next: tests + script for `integrity.py`
- More tests in `tests/test_integrity.py`: count (15,351), stem format, missing `.hea`/`.dat`, wrong size, short header line, `find_problems()` on a missing `raw_dir` (use `tmp_path`), `missing_urls()` on a hand-built DataFrame (one URL per problem type, right extension, deduped). Consider a helper/fixture that builds a fake record in `tmp_path`.
- Script `scripts/check_integrity.py` writes `reports/integrity/problems.csv` and `missing_urls.txt`, then prints a summary. Then run it on the real data.

### Open questions for `integrity.py`
- `header_ok()` could also check that `fields[0]` matches the record name. Real headers use only the file name (`session1_participant1_gesture1_trial1`), not the full stem, so `test_check_record` would then need `Path(stem).name` in its fake header.
- `wget -c` only resumes files that are too short. Decide whether to delete `wrong_size` files before fetching them again.
- `SHA256SUMS.txt` **is** in `~/data/grabmyo`: a full checksum check against it is possible later (optional).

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
