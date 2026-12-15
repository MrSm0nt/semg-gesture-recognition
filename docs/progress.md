# Progress

Status log for the rebuild. Newest first. Conventions and rules live in `CLAUDE.md`; this file is only "where are we and what's next".

## Current focus: tests for `loader.py` (2026-12-14)

### Done
- ENVY: key-only SSH, VS Code Remote-SSH, tmux, uv 0.13, Python 3.14
- Mac: same Python 3.14 + uv (PlatformIO's venv removed from PATH)
- GRABMyo 1.1.0 downloaded to `~/data/grabmyo` on the ENVY internal SSD (~10 GB). Complete since 2026-12-11: all 15,351 `.hea` + `.dat` pairs present.
- Repo created with `uv init --package`; `.gitignore` covers secrets, data, Parquet, models, notebooks; `.env` confirmed ignored with `git check-ignore`
- First commit pushed to `main` (`49c9c5e`), rebased onto GitHub's auto-created README commit
- `CLAUDE.md` written and committed
- Dependencies: `wfdb`, `pandas`, `python-dotenv`; dev: `pytest`
- `config.py` (`9b8677f`): `get_data_dir()`, `raw_dir()`, `reports_dir()`. Inputs must exist (error names the path), outputs are created. Tested: normal run, blank `SEMG_DATA_DIR`, typo'd path, missing `grabmyo/`.

- `integrity.py` (`0e168d7`, 2026-12-09): `expected_records()`, `record_stem()`, `check_record()` (problems: `missing_hea`, `missing_dat`, `wrong_size`, `bad_header`), `header_ok()` (first header line must read `<name> 32 2048 10240`; confirmed against a real record), `find_problems()` → DataFrame, `missing_urls()`. `missing_urls()` maps each problem to the file to fetch again with `PROBLEM_TO_EXT` (`bad_header` → `.hea`, `wrong_size` → `.dat`) and dedupes. Checked by hand in the REPL.
- `integrity.py` fixes (2026-12-09): `find_problems()` raises `FileNotFoundError` naming the path if `raw_dir` isn't a folder; `header_ok()` returns `False` early when the first line has fewer than 4 fields (redundant: the slice `fields[1:4]` never raised `IndexError`, but harmless); indentation fixed in `missing_urls()` and `PROBLEM_TO_EXT`.
- `tests/test_integrity.py` (2026-12-11), 11 tests passing: complete record, expected records (15,351), each `check_record()` problem, `record_stem()`, `missing_urls()` (including an empty DataFrame), `find_problems()` on a missing folder and on one good record. Helper `make_record(raw_dir, stem)` writes a valid record in `tmp_path`; each failure test breaks one thing. Fake headers use the file name only (`Path(stem).name`), like real ones.
- `scripts/check_integrity.py` (`4b57367`, 2026-12-11): writes `problems.csv` and `missing_urls.txt` to `~/data/reports/integrity/`, then prints a summary.
- Missing files fetched (2026-12-11): the first real run found 45 (all `missing_hea` or `missing_dat`). After downloading them, the check reports 0 problems. It covers presence, size and the first header line, not checksums.
- `loader.py` (`c1156d0`): `SignalReading` (frozen dataclass: ids, signal in mV, channel names, fs) and `load_signal_reading(raw_dir, session, participant, gesture, trial)`. It builds the path with `record_stem()` and raises `ValueError` on a wrong shape, wrong sampling rate or unnamed channel. Loads a real record correctly (session 1, participant 1, gesture 1, trial 1).
- `tests/test_loader.py` (in progress, 2026-12-14), 7 tests passing. Valid record: shape, mV conversion, channel names, ids, fs. Broken header: wrong sampling rate, wrong shape (both confirmed to fail when the loader's check is turned off). Full suite: 18 passing.
- Channel layout checked in all 15,351 headers (2026-12-14): identical everywhere, `U1`-`U4` unused. Details in `CLAUDE.md`.
- VS Code: interpreter set to `.venv` (`.vscode/settings.json`, gitignored) so Pylance resolves the package imports.

### Next
1. Finish `tests/test_loader.py`:
   - Stronger fake signal (start here): nonzero baseline, different gain per channel, values that change over time (now the baseline is always 0, the gain always 1000 and every row identical)
   - Lower priority: unnamed channel, missing `.hea`/`.dat`
   - Optional: one real record, skipped when the data isn't available
2. Fix the `load_signal_reading()` docstring: `raw_dir` is missing, and `signal`, `channel_names` and `fs` aren't arguments.
3. Load all records of one participant. Decide first how to find them: `glob` or `expected_records()`.
4. Copy the original thesis notebooks into `archive/`; find the cell where `Etiquetas` goes into the scaler/PCA (quote it in the README)
5. Time approximate entropy / Lyapunov on one participant

### Git
- `integrity-tests` (`4b57367`) was fast-forwarded into `main` on 2026-12-11; the branch can be deleted once `main` is pushed.
- Pushing from the ENVY needs the key unlocked first: `eval "$(ssh-agent -s)" && ssh-add ~/.ssh/id_ed25519_github` (key has a passphrase).
- Old remote branch `origin/integrity-check` (`88322e2`) diverged and is unmerged; delete once confirmed unneeded.

### Open questions for `loader.py`
- `NaN` samples: the loader returns them without complaint (tested with a fake record). Raise an error, or let preprocessing decide? The one real record checked has none; the rest haven't been scanned.
- Where to drop `U1`-`U4`: in the loader or in preprocessing? The loader currently returns all 32 channels.

### Open questions for `integrity.py`
- `header_ok()` could also check that `fields[0]` matches the record name. Real headers use only the file name (`session1_participant1_gesture1_trial1`), not the full stem, (the test helper already writes it that way).
- `wget -c` only resumes files that are too short. Not an issue so far (no `wrong_size` files found); if one appears, delete it before fetching it again.
- `SHA256SUMS.txt` **is** in `~/data/grabmyo`: a full checksum check against it is possible later (optional).

## Decisions
- **2026-12-07:** `SEMG_DATA_DIR=~/data` (full path in `.env`: `/home/santiago-montoya/data`). Raw data in `grabmyo/`; outputs in sibling `reports/`, `features/`, `models/`, `results/`. Paths built in `config.py`.
- **2026-12-07:** Data stays on the ENVY internal SSD; the external HDD is not used.
- **2026-12-04:** Main result is **cross-subject** (leave-one-subject-out). `GroupKFold(5)` by subject while developing, LOSO for final numbers. Within-session is a baseline only. Hyperparameters via nested CV inside the training subjects.
- **2026-12-04:** Preprocessing/features on the ENVY, training on the Mac (Parquet copied with `rsync`). Clone on the Mac only when training starts.
