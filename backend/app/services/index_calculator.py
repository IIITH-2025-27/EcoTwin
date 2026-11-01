"""Ecological index computation from Sentinel-2 band means.

Computes indices from the per-lake-year band means in ``lake_features``.
B8 (NIR) comes from the main download stack (computed by
``lake_feature_generator``); legacy rows from B2-B7-only imagery have no B8.

NDVI and NDWI use the standard formulas with true NIR (B8). NDCI and
Turbidity Ratio use only visible / red-edge bands.

Each index is computed independently: a lake-year missing B8 still gets
NDCI/Turbidity — only NDVI and NDWI become ``None`` for that row, rather
than the whole result going empty.

All formulas use the **mean** reflectance value of each band per
lake-year, as required by the forecasting spec.
"""

from __future__ import annotations

import math
from typing import Dict, Optional

# Same epsilon used by app/processing/spectral_indices.py
_EPSILON: float = 1e-10


def _safe_ratio(numerator: float, denominator: float) -> float:
    """Divide two scalars, returning 0.0 when denominator is near zero."""
    if abs(denominator) < _EPSILON:
        return 0.0
    return numerator / denominator


def _clean(value: Optional[float]) -> Optional[float]:
    """Return a finite float, or None if the value is missing/non-finite."""
    if value is None:
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def compute_ecological_indices(
    b2_mean: Optional[float],
    b3_mean: Optional[float],
    b4_mean: Optional[float],
    b5_mean: Optional[float],
    b6_mean: Optional[float],
    b7_mean: Optional[float],
    b8_mean: Optional[float] = None,
) -> Dict[str, Optional[float]]:
    """Compute the four ecological indices from per-band mean reflectances.

    Parameters
    ----------
    b2_mean - b8_mean : Mean reflectance for Sentinel-2 bands B2-B8.
        ``b8_mean`` is optional (defaults to None) since B8 fetch coverage
        lags the main pipeline; indices that need it (NDVI, NDWI) are
        ``None`` for a row until B8 is available for that lake-year.

    Returns
    -------
    Dict with keys ``ndci``, ``ndvi``, ``ndwi``, ``turbidity_ratio``.
    Each value is ``None`` only if *that specific index's* required bands
    are missing — not tied to the other indices.

    Index definitions
    ------------------
    NDCI             (B5 − B4) / (B5 + B4)        Chlorophyll-a / algal bloom
    NDVI             (B8 − B4) / (B8 + B4)         Vegetation vigor (standard formula)
    NDWI             (B3 − B8) / (B3 + B8)         Water mask (McFeeters, standard formula)
    Turbidity Ratio  (B4 − B3) / (B4 + B3)         Water clarity / sediment
    """
    result: Dict[str, Optional[float]] = {
        "ndci": None,
        "ndvi": None,
        "ndwi": None,
        "turbidity_ratio": None,
    }

    b3 = _clean(b3_mean)
    b4 = _clean(b4_mean)
    b5 = _clean(b5_mean)
    b8 = _clean(b8_mean)
    # b2_mean / b6_mean / b7_mean are part of the standard band set fetched
    # per lake-year but aren't inputs to any of these four formulas.

    if b5 is not None and b4 is not None:
        result["ndci"] = _safe_ratio(b5 - b4, b5 + b4)

    if b8 is not None and b4 is not None:
        result["ndvi"] = _safe_ratio(b8 - b4, b8 + b4)

    if b3 is not None and b8 is not None:
        result["ndwi"] = _safe_ratio(b3 - b8, b3 + b8)

    if b4 is not None and b3 is not None:
        result["turbidity_ratio"] = _safe_ratio(b4 - b3, b4 + b3)

    return result
