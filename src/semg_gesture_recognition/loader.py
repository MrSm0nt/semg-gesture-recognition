from dataclasses import dataclass
from pathlib import Path

import numpy as np
import wfdb

from semg_gesture_recognition.integrity import FS, N_CHANNELS, N_SAMPLES, record_stem


@dataclass(frozen=True)
class SignalReading:
    """
    One GRABMYo trial: the signal data and metadata.

    Attributes:
        session ( int): The session number.
        participant ( int): The participant number.
        gesture ( int): The gesture number.
        trial ( int): The trial number.
        signal (np.ndarray): The signal data, the shape is (n_samples, n_channels), in mV.
        channel_names (tuple[str, ...]): The names of the channels.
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
            signal: array of shape (N_SAMPLES, N_CHANNELS), in mV; invalid samples are NaN.
            channel_names: channel names in header order (all 32, U1-U4 included).
            fs: sampling rate in Hz.

    Raises:
        FileNotFoundError: If the record's .hea or .dat file is missing.
        ValueError: If the signal has the wrong shape, the sampling rate is not FS,
            or the header has no channel metadata or an unnamed channel.
    """
    record_name = record_stem(session, participant, gesture, trial)
    record_path= raw_dir / record_name
    record= wfdb.read_record(record_path, layout="uniform")
    signal = record.signals.values
    if signal.shape != (N_SAMPLES, N_CHANNELS): # type: ignore
        raise ValueError(f"expected shape {(N_SAMPLES, N_CHANNELS)}, got {signal.shape}: {record_path}") # type: ignore

    signals_meta = record.metadata.signals
    if signals_meta is None:
        raise ValueError(f"no channel metadata in header: {record_path}")

    fs = record.metadata.fs
    if fs != FS:
        raise ValueError(f"expected {FS} Hz, got {fs}: {record_path}")

    names = []
    for s in signals_meta:
        if s.name is None:
            raise ValueError(f"channel without a name: {record_path}")
        names.append(s.name)

    channel_names = tuple(names)  
    return SignalReading(
        session=session,
        participant=participant,
        gesture=gesture,
        trial=trial,
        signal=signal, # type: ignore
        channel_names=channel_names,
        fs=FS,
    )






