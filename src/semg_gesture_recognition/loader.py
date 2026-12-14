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
    Load a signal reading from the GRABMYo dataset.

    Args:
        session ( int): The session number.
        participant ( int): The participant number.
        gesture ( int): The gesture number.
        trial ( int): The trial number.
        signal (np.ndarray): The signal data, the shape is (n_samples, n_channels), in mV.
        channel_names (tuple[str, ...]): The names of the channels.
        fs ( int): The sampling frequency of the signal.

    Returns:
        SignalReading: A SignalReading object containing the signal data and metadata.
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






