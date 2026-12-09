
import itertools
from pathlib import Path
from semg_gesture_recognition.integrity import check_record,expected_records, DAT_SIZE


def test_check_record(tmp_path: Path):
    stem = "Session1/session1_participant1/session1_participant1_gesture1_trial1"
    test_file=tmp_path / f"{stem}.dat"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / f"{stem}.hea").write_text(f"{stem} 32 2048 10240\n")
    test_file.write_bytes(b"\x00" * DAT_SIZE)

    problems = check_record(tmp_path, stem)
    assert problems == [], f"Expected no problems, but got: {problems}"


def test_expected_records():
    records= expected_records()
    assert len(records) == 15_351
    assert records[0] == (1,1,1,1)
    assert records[-1] == (3,43,17,7)


def test_missing_hea(tmp_path: Path):
    stem = "Session1/session1_participant1/session1_participant1_gesture1_trial1"
    test_file=tmp_path / f"{stem}.dat"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_bytes(b"\x00" * DAT_SIZE)

    problems = check_record(tmp_path, stem)
    assert problems == ['missing_hea'], f"Expected missing .hea file problem, but got: {problems}"

def test_missing_dat(tmp_path: Path):
    stem = "Session1/session1_participant1/session1_participant1_gesture1_trial1"
    test_file=tmp_path / f"{stem}.hea"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text(f"{stem} 32 2048 10240\n")

    problems = check_record(tmp_path, stem)
    assert problems == ['missing_dat'], f"Expected missing .dat file problem, but got: {problems}"

def test_short_header(tmp_path: Path):
    stem = "Session1/session1_participant1/session1_participant1_gesture1_trial1"
    test_file=tmp_path / f"{stem}.hea"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text(f"{stem} 32 2048\n")  # Missing one value
    (tmp_path / f"{stem}.dat").write_bytes(b"\x00" * DAT_SIZE)

    problems = check_record(tmp_path, stem)
    assert problems == ['bad_header'], f"Expected short header problem, but got: {problems}"
    

def test_wrong_size(tmp_path: Path):
    stem = "Session1/session1_participant1/session1_participant1_gesture1_trial1"
    test_file=tmp_path / f"{stem}.hea"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text(f"{stem} 32 2048 10240\n")
    (tmp_path / f"{stem}.dat").write_bytes(b"\x00" * (DAT_SIZE - 1))

    problems = check_record(tmp_path, stem)
    assert problems == ['wrong_size'], f"Expected wrong size problem, but got: {problems}"
    

