from pathlib import Path

import pandas as pd
import pytest

from semg_gesture_recognition.integrity import (
    BASE_URL,
    DAT_SIZE,
    check_record,
    expected_records,
    find_problems,
    missing_urls,
    record_stem,
)

STEM = "Session1/session1_participant1/session1_participant1_gesture1_trial1"


def make_record(raw_dir: Path, stem: str = STEM) -> tuple[Path, Path]:
    """Write a valid .hea and .dat for `stem` under raw_dir; return (hea_path, dat_path)."""
    hea_path = raw_dir / f"{stem}.hea"
    dat_path = raw_dir / f"{stem}.dat"
    hea_path.parent.mkdir(parents=True, exist_ok=True)
    hea_path.write_text(f"{Path(stem).name} 32 2048 10240\n")
    dat_path.write_bytes(b"\x00" * DAT_SIZE)
    return hea_path, dat_path


def test_check_record(tmp_path: Path):
    make_record(tmp_path)

    problems = check_record(tmp_path, STEM)
    assert problems == [], f"Expected no problems, but got: {problems}"


def test_expected_records():
    records = expected_records()
    assert len(records) == 15_351
    assert records[0] == (1, 1, 1, 1)
    assert records[-1] == (3, 43, 17, 7)


def test_missing_hea(tmp_path: Path):
    hea_path, _ = make_record(tmp_path)
    hea_path.unlink()

    problems = check_record(tmp_path, STEM)
    assert problems == ["missing_hea"], (
        f"Expected missing .hea file problem, but got: {problems}"
    )


def test_missing_dat(tmp_path: Path):
    _, dat_path = make_record(tmp_path)
    dat_path.unlink()

    problems = check_record(tmp_path, STEM)
    assert problems == ["missing_dat"], (
        f"Expected missing .dat file problem, but got: {problems}"
    )


def test_short_header(tmp_path: Path):
    hea_path, _ = make_record(tmp_path)
    hea_path.write_text(f"{Path(STEM).name} 32 2048\n")  # missing n_samples

    problems = check_record(tmp_path, STEM)
    assert problems == ["bad_header"], (
        f"Expected short header problem, but got: {problems}"
    )


def test_wrong_size(tmp_path: Path):
    _, dat_path = make_record(tmp_path)
    dat_path.write_bytes(b"\x00" * (DAT_SIZE - 1))

    problems = check_record(tmp_path, STEM)
    assert problems == ["wrong_size"], (
        f"Expected wrong size problem, but got: {problems}"
    )


def test_empty_urls():
    """Test that the function correctly identifies empty URLs in the .hea file."""
    problems_df = pd.DataFrame(columns=["stem", "problem"])
    missing_urls_list = missing_urls(problems_df)
    assert missing_urls_list == [], f"Expected empty list, but got: {missing_urls_list}"


def test_missing_urls():
    """Test that the function correctly identifies missing URLs in the .hea file."""
    STEM2 = "Session1/session1_participant1/session1_participant1_gesture1_trial2"

    problems = pd.DataFrame(
        [
            (STEM, "missing_hea"),
            (STEM, "missing_dat"),  # both files gone for the same record
            (STEM2, "bad_header"),
            (STEM2, "wrong_size"),
            (STEM2, "wrong_size"),  # same row twice → should give one URL
        ],
        columns=["stem", "problem"],
    )
    missing_urls_list = missing_urls(problems)
    assert missing_urls_list == [
        f"{BASE_URL}{STEM}.dat",
        f"{BASE_URL}{STEM}.hea",
        f"{BASE_URL}{STEM2}.dat",
        f"{BASE_URL}{STEM2}.hea",
    ], f"Expected missing URLs list, but got: {missing_urls_list}"


def test_record_stem():
    """(1, 1, 1, 1) builds the exact relative path of the first record."""
    test_stem = record_stem(1, 1, 1, 1)
    assert test_stem == STEM, f"Expected stem {STEM}, but got: {test_stem}"


def test_find_problems_missing_dir(tmp_path: Path):
    """A raw_dir that doesn't exist raises FileNotFoundError naming the path."""
    missing_path = tmp_path / "nonexistent_dir"
    with pytest.raises(FileNotFoundError, match="nonexistent_dir"):
        find_problems(missing_path)


def test_find_problems_one_good_record(tmp_path: Path):
    """Only the record on disk is clean; every other record is missing both files."""
    make_record(tmp_path)

    problems = find_problems(tmp_path)

    assert STEM not in set(problems["stem"])
    # 15,350 records x 2 files
    assert len(problems) == (len(expected_records()) - 1) * 2
    assert set(problems["problem"]) == {"missing_hea", "missing_dat"}
