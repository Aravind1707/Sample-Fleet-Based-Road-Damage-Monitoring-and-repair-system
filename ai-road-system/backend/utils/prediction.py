from typing import List


def linear_forecast(scores: List[float], days: int = 7) -> float:
    if len(scores) < 2:
        return scores[-1] if scores else 0.0
    n = len(scores)
    x = list(range(n))
    x_mean = sum(x) / n
    y_mean = sum(scores) / n
    numerator = sum((x[i] - x_mean) * (scores[i] - y_mean) for i in range(n))
    denominator = sum((x[i] - x_mean) ** 2 for i in range(n))
    slope = numerator / denominator if denominator != 0 else 0
    return max(0, y_mean + slope * (n + days - 1 - x_mean))
