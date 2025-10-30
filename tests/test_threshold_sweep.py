import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models"))
from threshold_sweep import sweep  # noqa: E402


def test_sweep_counts_flags_and_what_the_model_adds_beyond_the_rule():
    df = pd.DataFrame({"compliance_risk_score": [90, 70, 50, 30],
                       "truth": [True, True, False, True],
                       "rule_flag": [True, False, False, False]})
    rows = sweep(df, [60, 40]).set_index("threshold")
    assert rows.loc[60, "model_flagged"] == 2 and rows.loc[60, "precision"] == 1.0
    assert rows.loc[60, "adds_beyond_rule"] == 1 and rows.loc[40, "false_alarms_beyond_rule"] == 1
    assert round(rows.loc[40, "recall"], 4) == 0.6667
