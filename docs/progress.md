# Progress

Status log for the rebuild. Newest first. Conventions and rules live in `CLAUDE.md`; this file is only "where are we and what's next".

## Current focus: NaN scan, then load one participant (2026-12-18)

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
- `tests/test_loader.py` (`eff1cde`, 2026-12-15), 10 tests passing. Valid record: shape, mV conversion, channel names, ids, fs. Broken header: wrong sampling rate, wrong shape (both confirmed to fail when the loader's check is turned off), unnamed channel. Missing `.hea` / `.dat` (parametrized) → `FileNotFoundError`. The fake signal now has a different gain and a nonzero baseline per channel, and values that change over time (`fake_signal()`). Full suite: 21 passing.
- `load_signal_reading()` docstring fixed (`ecb6b69`): documents `raw_dir`, the returned fields, NaN for invalid samples, and the exceptions it raises.
- Channel selection in `loader.py` (2026-12-17):
  - `F_CHANNELS`, `W_CHANNELS`, `USED_CHANNELS` (28 names: F1-F16, W1-W12), built from patterns
  - `wfdb.read_record(..., channel_names=USED_CHANNELS, missing_channels="error")`: reads only those 28, in `USED_CHANNELS` order (checked: wfdb follows the requested order, and raises `Unknown channel name(s)` if one is missing)
  - Shape check against `expected_shape = (N_SAMPLES, len(USED_CHANNELS))`; the name loop is gone (it became dead code); `SignalReading.channel_names = USED_CHANNELS`
  - The 32-channel count is no longer checked by the loader; `integrity.header_ok()` covers it (noted in the docstring)
  - Docstrings updated (`SignalReading`, `load_signal_reading()`)
- `tests/test_loader.py` updated for the 28 channels (2026-12-17), 10 tests passing. Full suite: 21 passing.
  - `HEADER_CHANNELS`: the 32 real names typed out in header order (U1-U4 interleaved), independent of the loader. With all U channels at the end, a loader that took the first 28 columns by position would pass every test.
  - `make_record()` writes real names in the last field of each channel line (`{name}.dat 16 gain(baseline)/mV 16 0 0 0 0 <channel>`)
  - `test_correct_shape` → `(N_SAMPLES, len(USED_CHANNELS))`; `test_channel_name` builds the expected names from `HEADER_CHANNELS` minus `U*` (comparing to `USED_CHANNELS` would be circular); `test_unnamed_channel` removes `F8` and matches wfdb's `"Unknown channel name"`
  - `test_signal_in_mV`: the expected values have all 32 file columns; `positions = [HEADER_CHANNELS.index(ch) for ch in USED_CHANNELS]` picks the file column of each output channel, then compares with `expected[:, positions]`. Every fake channel has different values, so this proves each output column holds the right channel's data.
- Channel layout checked in all 15,351 headers (2026-12-14): identical everywhere, `U1`-`U4` unused. Details in `CLAUDE.md`.
- VS Code: interpreter set to `.venv` (`.vscode/settings.json`, gitignored) so Pylance resolves the package imports.
- `quality.py` (`cee1bee`, 2026-12-18): `count_nans(reading)` returns the NaN count per channel, shape `(n_channels,)`, in `channel_names` order. It only counts; writing the CSV is the scan script's job. Separate from `integrity.py`: it needs the loader, which imports from `integrity` (circular import), and `integrity` checks files, not signal contents.
- `tests/test_quality.py` (`cee1bee`, 2026-12-18), 1 test: a hand-built 4 x 3 `SignalReading` with 2, 0 and 1 NaNs per column (confirmed to fail with `axis=1`).
- `test_invalid_samples_are_nan` in `tests/test_loader.py` (`499360d`, 2026-12-18): writes `-32768` to 10 samples of `F6` in the `.dat`; the loader must return NaN on exactly those 10. Confirmed to fail on two broken loaders: one that turns NaN into 0, one that spreads NaN to all 28 channels. Full suite: 23 passing.

### Next
1. Optional quick check: temporarily swap the loader's order (`W_CHANNELS + F_CHANNELS`) and confirm `test_signal_in_mV` and `test_channel_name` fail; then undo.
2. NaN scan: count `NaN` per channel in the 28 used channels, across all records, before deciding how the loader handles them. `count_nans()` and its test are done; left:
   - Loader test `test_unused_channels_are_not_read`: same as `test_invalid_samples_are_nan`, but inject into file column 16 (`U1`); the output must have 0 NaNs (proves U channels aren't read).
   - `scripts/scan_nans.py` (like `check_integrity.py`): `expected_records()` → load → count → CSV in `reports/nan_scan/`, one row per record: 4 ids + 28 counts. Time it on one participant (357 records) first and multiply by 43 to decide whether it needs `tmux`.
3. Load all records of one participant (357): loop over `expected_records()` filtered by participant, as a generator (one record at a time).
4. Copy the original thesis notebooks into `archive/`; find the cell where `Etiquetas` goes into the scaler/PCA (quote it in the README)
5. Time approximate entropy / Lyapunov on one participant
6. Optional: a loader test on one real record, skipped when the data isn't available

### Later (after the main LOSO results and README)
- CI: GitHub Actions running `uv run pytest` on every push (tests use fake records, so no data needed)
- Maybe a small Docker setup for reproducible runs
- Goal: show the DevOps / MLOps side alongside the ML

### Git
- `integrity-tests` (`4b57367`) was fast-forwarded into `main` on 2026-12-11; the branch can be deleted once `main` is pushed.
- Pushing from the ENVY needs the key unlocked first: `eval "$(ssh-agent -s)" && ssh-add ~/.ssh/id_ed25519_github` (key has a passphrase).
- Old remote branch `origin/integrity-check` (`88322e2`) diverged and is unmerged; delete once confirmed unneeded.

### Open questions for `loader.py`
- `NaN` samples: the loader returns them without complaint (tested with a fake record). Leaning towards raising in the loader, but run the NaN scan first (Next, 2): one raised error would stop a full overnight run. Options: a specific error the participant loop can catch and log, or stop.

### Open questions for `integrity.py`
- `header_ok()` could also check that `fields[0]` matches the record name. Real headers use only the file name (`session1_participant1_gesture1_trial1`), not the full stem, (the test helper already writes it that way).
- `wget -c` only resumes files that are too short. Not an issue so far (no `wrong_size` files found); if one appears, delete it before fetching it again.
- `SHA256SUMS.txt` **is** in `~/data/grabmyo`: a full checksum check against it is possible later (optional).

## Decisions
- **2026-12-17:** Drop `U1`-`U4` in the loader, selected by name (`USED_CHANNELS`), not in preprocessing.
- **2026-12-17:** Find records with `expected_records()`, not `glob`: a missing file then raises `FileNotFoundError` instead of being skipped silently.
- **2026-12-17:** Process records one at a time (generator). One participant in float64 is ~0.9 GB, the full dataset ~40 GB (more than the ENVY's 8 GB).
- **2026-12-17:** Scan for `NaN` across the dataset before deciding how the loader handles it.
- **2026-12-07:** `SEMG_DATA_DIR=~/data` (full path in `.env`: `/home/santiago-montoya/data`). Raw data in `grabmyo/`; outputs in sibling `reports/`, `features/`, `models/`, `results/`. Paths built in `config.py`.
- **2026-12-07:** Data stays on the ENVY internal SSD; the external HDD is not used.
- **2026-12-04:** Main result is **cross-subject** (leave-one-subject-out). `GroupKFold(5)` by subject while developing, LOSO for final numbers. Within-session is a baseline only. Hyperparameters via nested CV inside the training subjects.
- **2026-12-04:** Preprocessing/features on the ENVY, training on the Mac (Parquet copied with `rsync`). Clone on the Mac only when training starts.
