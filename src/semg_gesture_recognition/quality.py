import numpy as np

from semg_gesture_recognition.loader import SignalReading


def count_nans(reading:SignalReading) -> np.ndarray:
    """"NaN count per channel"""
    return (np.isnan(reading.signal).sum(axis=0))
