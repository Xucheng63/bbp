import pandas as pd
from backend.utils import normalize_columns, melt_timeseries

def test_melt_round_trip():
    data = {
        "Time Stamp": ["2025-01-01 00:00:00", "2025-01-01 00:01:00"],
        "Pump1 Process value": [1.0, 2.0],
        "Pump1 Units": ["mL/min", "mL/min"],
        "Pump2 Process value": [3.0, 4.0],
        "Pump2 Units": ["mL/min", "mL/min"],
        "pH Process value": [7.0, 6.9],
        "pH Units": ["", ""],
        "Temperature Process value": [30.5, 30.7],
        "Temperature Units": ["C", "C"],
    }
    df = pd.DataFrame(data)
    df = normalize_columns(df)
    tidy = melt_timeseries(df, pump1_name="Glucose", pump2_name="Base")
    assert {"Glucose", "Base", "pH", "Temperature"} <= set(tidy["parameter"].unique())
    assert len(tidy) == 8
