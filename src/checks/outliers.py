"""Statistical checks, run on the columns the models declare as amounts."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.checks.helpers import (
    Tables,
    concat_violations,
    create_violations_df,
    get_table,
)
from src.definitions.files import REGISTRY


def financing_outliers(t: Tables, z_threshold: float = 3.5) -> pd.DataFrame:
    """Robust z-score on log10(amount) using the median absolute deviation.

    Zero and negative amounts are ignored (the numeric check handles negatives). If more than
    half of the values are identical the MAD is zero and the check is skipped for that column."""
    out = []
    for m in REGISTRY:
        df = get_table(t, m)
        for col in m.amount_columns:
            num = pd.to_numeric(df[col.name], errors="coerce")
            logv = np.log10(num.where(num > 0))
            med = logv.median()
            mad = (logv - med).abs().median()
            if not np.isfinite(mad) or mad == 0:
                continue
            z = 0.6745 * (logv - med) / mad
            out.append(
                create_violations_df(
                    df,
                    z.abs() > z_threshold,
                    m,
                    col.name,
                    f"outlier on log scale (robust z > {z_threshold}); review",
                )
            )
    return concat_violations(out)
