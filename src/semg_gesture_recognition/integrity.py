"""Check that every GRABMyo record is on disk and complete."""

from pathlib import Path
import itertools

import pandas as pd


BASE_URL = "https://physionet.org/files/grabmyo/1.1.0/"
PROBLEM_TO_EXT = {
    "missing_hea": ".hea",
    "missing_dat": ".dat",
    "wrong_size": ".dat",
    "bad_header": ".hea",
}
SESSIONS = range(1, 4)
PARTICIPANTS = range(1, 44)
GESTURES = range(1, 18)
TRIALS = range(1, 8)
N_CHANNELS = 32
FS = 2048
N_SAMPLES = 10_240
DAT_SIZE = N_CHANNELS * N_SAMPLES * 2  # 655,360 bytes


def expected_records() -> list[tuple[int, int, int, int]]:
    """All 15,351 (session, participant, gesture, trial) combinations."""
    expected = list(itertools.product(SESSIONS, PARTICIPANTS, GESTURES, TRIALS))
    return expected


def record_stem(session: int, participant: int, gesture: int, trial: int) -> str:
    """'Session1/session1_participant1/session1_participant1_gesture1_trial1'"""
    return f"Session{session}/session{session}_participant{participant}/session{session}_participant{participant}_gesture{gesture}_trial{trial}"


def check_record(raw_dir: Path, stem: str) -> list[str]:
    """[] if fine; otherwise any of 'missing_hea', 'missing_dat', 'wrong_size', 'bad_header'."""
    problems = []
    hea_path = raw_dir / f"{stem}.hea"
    dat_path = raw_dir / f"{stem}.dat"
    if not hea_path.exists():
        problems.append("missing_hea")
    elif not header_ok(hea_path):
        problems.append("bad_header")
    if not dat_path.exists():
        problems.append("missing_dat")
    elif dat_path.stat().st_size != DAT_SIZE:
        problems.append("wrong_size")
    return problems


def header_ok(hea_path: Path) -> bool:
    """True if the header's first line says 32 channels, 2048 Hz, 10,240 samples.

    First line format: '<record_name> <n_channels> <fs> <n_samples>'
    """
    lines = hea_path.read_text().splitlines()
    if not lines:
        return False
    fields = lines[0].split()
    if len(fields) < 4:
        return False
    return fields[1:4] == [str(N_CHANNELS), str(FS), str(N_SAMPLES)]


def find_problems(raw_dir: Path) -> pd.DataFrame:
    """One row per problem: session, participant, gesture, trial, stem, problem. Raise if raw_dir is not a folder."""
    if not raw_dir.is_dir():
        raise FileNotFoundError(f"raw data folder not found: {raw_dir}")
    records = expected_records()
    problems = []
    for session, participant, gesture, trial in records:
        stem = record_stem(session, participant, gesture, trial)
        for problem in check_record(raw_dir, stem):
            problems.append((session, participant, gesture, trial, stem, problem))
    return pd.DataFrame(problems, columns=["session", "participant", "gesture", "trial", "stem", "problem"])


def missing_urls(problems: pd.DataFrame) -> list[str]:
    """Unique download URLs for every .hea/.dat that needs fetching again."""
    urls = []
    for stem, problem in zip(problems["stem"], problems["problem"]):
        ext = PROBLEM_TO_EXT[problem]
        urls.append(f"{BASE_URL}{stem}{ext}")
    return sorted(set(urls))
