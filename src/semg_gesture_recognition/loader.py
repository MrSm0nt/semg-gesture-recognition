from dataclasses import dataclass
from pathlib import Path

import numpy as np
import wfdb

from semg_gesture_recognition.integrity import FS, N_SAMPLES, record_stem

F_CHANNELS=tuple(f"F{i}" for i in range(1,17))
W_CHANNELS=tuple(f"W{i}" for i in range(1,13))
USED_CHANNELS:tuple[str,...]= F_CHANNELS+W_CHANNELS


@dataclass(frozen=True)
class SignalReading:
    """
    One GRABMYo trial: the signal data and metadata.

    Attributes:
        session ( int): The session number.
        participant ( int): The participant number.
        gesture ( int): The gesture number.
        trial ( int): The trial number.
        signal (np.ndarray): The signal data in mV, shape (N_SAMPLES, len(USED_CHANNELS)):
            the 28 forearm and wrist channels, columns in USED_CHANNELS order.
        channel_names (tuple[str, ...]): The name of each column of signal (equal to USED_CHANNELS).
        fs ( int): The sampling frequency of the signal.
    """

    session: int
    participant: int
    gesture: int
    trial: int
    signal:np.ndarray
    channel_names:tuple[str,...]
    fs: float


def load_signal_reading(
    
    raw_dir: Path,
    session: int,
    participant: int,
    gesture: int,
    trial: int,
) -> SignalReading:
    """
    Load one GRABMyo record and convert it to mV.

    Args:
        raw_dir (Path): Folder holding the raw GRABMyo download (the one with Session1-3).
        session (int): Session number (1-3).
        participant (int): Participant number (1-43).
        gesture (int): Gesture number (1-17).
        trial (int): Trial number (1-7).

    Returns:
        SignalReading: The record's ids, plus:
            signal: array of shape (N_SAMPLES, len(USED_CHANNELS)), in mV; invalid samples are NaN.
            channel_names: USED_CHANNELS (F1-F16, W1-W12); U1-U4 are not read.
            fs: sampling rate in Hz.

    Raises:
        FileNotFoundError: If the record's .hea or .dat file is missing.
        ValueError: If a channel in USED_CHANNELS is missing from the header, the signal
            has the wrong shape, the sampling rate is not FS, or the header has no
            channel metadata.

    Note:
        Only the channels in USED_CHANNELS are read, so the header's total channel
        count (32) is not checked here; integrity.header_ok() checks it.
    """
    expected_shape=(N_SAMPLES,len(USED_CHANNELS))
    record_name = record_stem(session, participant, gesture, trial)
    record_path= raw_dir / record_name
    record= wfdb.read_record(record_path,channel_names=USED_CHANNELS ,missing_channels="error",layout="uniform")
    signal = record.signals.values
    if signal.shape != expected_shape: # type: ignore
        raise ValueError(f"expected shape {expected_shape}, got {signal.shape}: {record_path}") # type: ignore

    signals_meta = record.metadata.signals
    if signals_meta is None:
        raise ValueError(f"no channel metadata in header: {record_path}")

    fs = record.metadata.fs
    if fs != FS:
        raise ValueError(f"expected {FS} Hz, got {fs}: {record_path}")


    return SignalReading(
        session=session,
        participant=participant,
        gesture=gesture,
        trial=trial,
        signal=signal, # type: ignore
        channel_names=USED_CHANNELS,
        fs=FS,
    )
