
from pathlib import Path

import numpy as np
import pytest

from semg_gesture_recognition.integrity import FS, N_CHANNELS, N_SAMPLES, record_stem
from semg_gesture_recognition.loader import (
    USED_CHANNELS,
    SignalReading,
    load_signal_reading,
)

# Real GRABMyo header order (see CLAUDE.md). Typed out on purpose, independent of the loader.
HEADER_CHANNELS = (
    "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8",
    "F9", "F10", "F11", "F12", "F13", "F14", "F15", "F16",
    "U1",
    "W1", "W2", "W3", "W4", "W5", "W6",
    "U2", "U3",
    "W7", "W8", "W9", "W10", "W11", "W12",
    "U4",
)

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
        lines.append(f"{name}.dat 16 {record_gains[i]}({record_baselines[i]})/mV 16 0 0 0 0 {HEADER_CHANNELS[i]}")
    hea_path.write_text("\n".join(lines) + "\n")
    dat_path.write_bytes(record_digital.tobytes())
    return hea_path, dat_path

@pytest.fixture

def reading(tmp_path:Path) -> SignalReading:
    make_record(tmp_path, 1, 2, 3, 4)
    return load_signal_reading(tmp_path, 1, 2, 3, 4)

def test_correct_shape(reading:SignalReading):
    assert reading.signal.shape == (N_SAMPLES, len(USED_CHANNELS))

def test_signal_in_mV(reading:SignalReading):
    positions = [HEADER_CHANNELS.index(ch) for ch in USED_CHANNELS]
    record_gains,record_baselines,record_digital=fake_signal()
    expected= (record_digital-record_baselines)/record_gains
    np.testing.assert_allclose(reading.signal, expected[:, positions])

def test_channel_name(reading:SignalReading):
    expected=tuple(ch for ch  in HEADER_CHANNELS if  not ch.startswith("U"))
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
    bad_hea = hea_string.replace(" F8\n", "\n")
    hea_path.write_text(bad_hea)

    with pytest.raises(ValueError, match="Unknown channel name"):
        load_signal_reading(tmp_path, 1, 2, 3, 4)


@pytest.mark.parametrize("ext", [".hea", ".dat"])
def test_missing_file(tmp_path: Path, ext: str):
    hea_path, dat_path = make_record(tmp_path, 1, 2, 3, 4)
    missing = hea_path if ext == ".hea" else dat_path
    missing.unlink()

    with pytest.raises(FileNotFoundError):
        load_signal_reading(tmp_path, 1, 2, 3, 4)


def test_invalid_samples_are_nan(tmp_path: Path):
    """-32768 in the .dat (format 16's "invalid sample") comes out as NaN, and nothing else does."""
    _, dat_path = make_record(tmp_path, 1, 2, 3, 4)
    digital = fake_signal()[2]
    digital[100:110, 5] = -32768  # 10 samples of F6 (column 5 in the file and in the output)
    dat_path.write_bytes(digital.tobytes())

    reading = load_signal_reading(tmp_path, 1, 2, 3, 4)

    assert np.isnan(reading.signal[100:110, 5]).all()
    assert np.isnan(reading.signal).sum() == 10
