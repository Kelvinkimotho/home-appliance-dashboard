import numpy as np

def compute_price_volatility(price_series):
    """Simple volatility: std dev normalized by mean (if mean>0)."""
    if len(price_series) < 2:
        return 0.0
    mean = price_series.mean()
    if mean == 0:
        return 0.0
    return float(np.std(price_series) / mean)

def compute_regret_score(return_rate, complaint_rate, price_volatility):
    """Simple, explainable regret score: weighted sum."""
    # normalize (they are expected to be small ratios like 0.02 etc.)
    score = 100 * (0.5 * return_rate + 0.3 * complaint_rate + 0.2 * price_volatility)
    return float(score)
