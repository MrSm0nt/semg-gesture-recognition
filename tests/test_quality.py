
import numpy as np

from semg_gesture_recognition.loader import SignalReading
from semg_gesture_recognition.quality import count_nans


def test_count_nans():
    signal = np.array([
    [np.nan, 1.0, 1.0],
    [np.nan, 1.0, np.nan],
    [1.0,    1.0, 1.0],
    [1.0,    1.0, 1.0],
                    ])
    reading = SignalReading(
    session=1, participant=1, gesture=1, trial=1,
    signal=signal,
    channel_names=("F1", "F2", "F3"),
    fs=2048,
                )
   
    result=count_nans(reading)

    np.testing.assert_array_equal(result,[2,0,1])