
from pathlib import Path
from semg_gesture_recognition.integrity import check_record, DAT_SIZE


def test_check_record(tmp_path: Path):
    stem = "Session1/session1_participant1/session1_participant1_gesture1_trial1"
    test_file=tmp_path / f"{stem}.dat"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / f"{stem}.hea").write_text(f"{stem} 32 2048 10240\n")
    test_file.write_bytes(b"\x00" * DAT_SIZE)

    problems = check_record(tmp_path, stem)
    assert problems == [], f"Expected no problems, but got: {problems}"