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
- Dependencies: `wfdb`, `pandas`, `numpy`, `scipy`, `matplotlib`, `python-dotenv`; dev: `pytest` (only actually added 2026-12-07 with `uv add --dev pytest`; this list had claimed it before it was in `pyproject.toml`)
- `config.py` (`9b8677f`): `get_data_dir()`, `raw_dir()`, `reports_dir()`. Inputs must exist (error names the path), outputs are created. Tested: normal run, blank `SEMG_DATA_DIR`, typo'd path, missing `grabmyo/`.
- **Branch `integrity-check`** (not pushed, not merged), commit `2cb190d`, `integrity.py` partly done:
  - `expected_records()`: `list(itertools.product(...))` over the four ranges → 15,351 tuples `(session, participant, gesture, trial)`
  - `record_stem()`: f-string → `Session1/session1_participant1/session1_participant1_gesture1_trial1` (returns `str`, so it works for both `raw_dir / (stem + ".hea")` and `BASE_URL + stem + ".dat"`)
  - `check_record()`: `.hea` and `.dat` checked independently: `missing_hea` / `bad_header`, `missing_dat` / `wrong_size` (≠ 655,360 bytes). Earlier version crashed with `FileNotFoundError` when `.hea` was missing but `.dat` was fine, so fixed.
  - `header_ok()`: compares fields 1–3 of the header's first line to `32 2048 10240` (format confirmed on a real header: `<record> 32 2048 10240`). An empty `.hea` file gives `False`.
  - Smoke-tested by hand on real data: good record → `[]`, nonexistent trial → `['missing_hea', 'missing_dat']`
  - Lessons: don't name variables `str`/`list`/etc. (shadows builtins); `git add` paths are relative to the current folder; save in the editor before `git add`, and check with `git diff --staged`

### Next: finish `integrity.py` on branch `integrity-check`
1. `tests/test_integrity.py` (no tests exist yet):
   - `expected_records()`: length 15,351 (hardcoded, not recomputed), first `(1, 1, 1, 1)`, last `(3, 43, 17, 7)`
   - `record_stem(1, 5, 3, 2)` == `Session1/session1_participant5/session1_participant5_gesture3_trial2` (non-1 values catch swapped arguments)
   - `check_record` with `tmp_path`: good record → `[]`; `.dat` but no `.hea` → `["missing_hea"]`; wrong-size `.dat` → `["wrong_size"]`. Use `.parent.mkdir(parents=True)` and `write_bytes(bytes(DAT_SIZE))`.
   - Run with `uv run pytest`, then commit ("Add integrity tests")
2. `find_problems()` → DataFrame, `missing_urls()`
3. Script `scripts/check_integrity.py`: writes `reports/integrity/problems.csv` and `missing_urls.txt`, prints a summary. Run on real data.
4. Merge `integrity-check` into `main`, push
- Optional: `uv add --dev ruff` (`ruff format`, `ruff check` catch unused imports, shadowed builtins, blank lines, missing final newline)
- Open: check whether PhysioNet's `SHA256SUMS.txt` is in `~/data/grabmyo` (optional full checksum check later).

### After that
1. Copy the original thesis notebooks into `archive/`; find the cell where `Etiquetas` goes into the scaler/PCA (quote it in the README)
2. Fetch the missing files with `missing_urls.txt`; re-run the integrity check until clean
3. `loader.py` for one participant with `wfdb`
4. Time approximate entropy / Lyapunov on one participant

## Decisions
- **2026-12-07:** Work happens on feature branches (first one: `integrity-check`), merged into `main` when a module is done and tested.
- **2026-12-07:** `SEMG_DATA_DIR=~/data` (full path in `.env`: `/home/santiago-montoya/data`). Raw data in `grabmyo/`; outputs in sibling `reports/`, `features/`, `models/`, `results/`. Paths built in `config.py`.
- **2026-12-07:** Data stays on the ENVY internal SSD; the external HDD is not used.
- **2026-12-04:** Main result is **cross-subject** (leave-one-subject-out). `GroupKFold(5)` by subject while developing, LOSO for final numbers. Within-session is a baseline only. Hyperparameters via nested CV inside the training subjects.
- **2026-12-04:** Preprocessing/features on the ENVY, training on the Mac (Parquet copied with `rsync`). Clone on the Mac only when training starts.
