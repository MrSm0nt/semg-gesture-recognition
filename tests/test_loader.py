
from pathlib import Path

import numpy as np
import pytest

from semg_gesture_recognition.integrity import FS, N_CHANNELS, N_SAMPLES, record_stem
from semg_gesture_recognition.loader import SignalReading, load_signal_reading


def fake_signal()-> tuple[np.ndarray,np.ndarray,np.ndarray]:
    t=np.arange(N_SAMPLES)[:,None]
    c=np.arange(N_CHANNELS)[None,:]
    gains=np.arange(N_CHANNELS)*10+100
    baselines=np.arange(N_CHANNELS)+100
    digital=(t+(5*c)).astype("<i2")
    return gains, baselines,digital


def make_record(raw_dir: Path, session: int, participant: int, gesture: int, trial: int) -> tuple[Path, Path]:
    """Write a valid .hea and .dat for the given parameters under raw_dir; return (hea_path, dat_path)."""
    stem = record_stem(session, participant, gesture, trial)
    hea_path = raw_dir / f"{stem}.hea"
    dat_path = raw_dir / f"{stem}.dat"
    hea_path.parent.mkdir(parents=True, exist_ok=True)
    name = Path(stem).name
    lines = [f"{name} {N_CHANNELS} {FS} {N_SAMPLES}"]
    record_gains,record_baselines,record_digital=fake_signal()
    for i in range(N_CHANNELS):
        lines.append(f"{name}.dat 16 {record_gains[i]}({record_baselines[i]})/mV 16 0 0 0 0 CH{i}")
    hea_path.write_text("\n".join(lines) + "\n")
    dat_path.write_bytes(record_digital.tobytes())
    return hea_path, dat_path
@pytest.fixture

def reading(tmp_path:Path) -> SignalReading:
    make_record(tmp_path, 1, 2, 3, 4)
    return load_signal_reading(tmp_path, 1, 2, 3, 4)

def test_correct_shape(reading:SignalReading):
    assert reading.signal.shape == (N_SAMPLES, N_CHANNELS)

def test_signal_in_mV(reading:SignalReading):
    record_gains,record_baselines,record_digital=fake_signal()
    expected= (record_digital-record_baselines)/record_gains
    np.testing.assert_allclose (reading.signal,expected)

def test_channel_name(reading:SignalReading):
    expected=tuple(f"CH{i}" for i in range(N_CHANNELS))
    assert reading.channel_names==expected

def test_ids(reading:SignalReading):
    assert reading.session==1
    assert reading.participant==2
    assert reading.gesture==3
    assert reading.trial==4


def test_sample_rate(tmp_path:Path):
    bad_fs=4096
    hea_path, _ = make_record(tmp_path,1,2,3,4)
    hea_string=hea_path.read_text()
    bad_hea=hea_string.replace(f"{FS}",f"{bad_fs}")
    hea_path.write_text(bad_hea)
    
    with pytest.raises(ValueError,match=f"expected {FS} Hz, got {bad_fs}"):
        load_signal_reading(tmp_path, 1, 2, 3, 4)


def test_wrong_shape(tmp_path:Path):
    bad_samples=5000
    hea_path, _ = make_record(tmp_path,1,2,3,4)
    hea_string=hea_path.read_text()
    bad_hea=hea_string.replace(f" {N_SAMPLES}",f" {bad_samples}")
    hea_path.write_text(bad_hea)
    
    with pytest.raises(ValueError,match="expected shape"):
        load_signal_reading(tmp_path, 1, 2, 3, 4)

    
def test_fs(reading:SignalReading):
    assert reading.fs==FS
        

def test_unnamed_channel(tmp_path: Path):
    hea_path, _ = make_record(tmp_path, 1, 2, 3, 4)
    hea_string = hea_path.read_text()
    bad_hea = hea_string.replace(" CH7\n", "\n")
    hea_path.write_text(bad_hea)

    with pytest.raises(ValueError, match="channel without a name"):
        load_signal_reading(tmp_path, 1, 2, 3, 4)


@pytest.mark.parametrize("ext", [".hea", ".dat"])
def test_missing_file(tmp_path: Path, ext: str):
    hea_path, dat_path = make_record(tmp_path, 1, 2, 3, 4)
    missing = hea_path if ext == ".hea" else dat_path
    missing.unlink()

    with pytest.raises(FileNotFoundError):
        load_signal_reading(tmp_path, 1, 2, 3, 4)
