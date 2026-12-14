from statistics import mean, pstdev


def detect_spikes(
    values: list[float],
    threshold: float = 3.0,
) -> list[dict[str, object]]:

    anomalies: list[dict[str, object]] = []

    if len(values) < 8:
        return anomalies

    for index in range(7, len(values)):
        baseline = values[max(0, index - 14) : index]

        average = mean(baseline)
        deviation = pstdev(baseline)
        current = values[index]

        if deviation == 0:
            if current > average:
                anomalies.append(
                    {
                        "index": index,
                        "value": current,
                        "baseline_mean": average,
                        "z_score": None,
                        "reason": "increase_from_constant_baseline",
                    }
                )

            continue

        z_score = (current - average) / deviation

        if z_score >= threshold:
            anomalies.append(
                {
                    "index": index,
                    "value": current,
                    "baseline_mean": average,
                    "z_score": round(z_score, 2),
                    "reason": "statistical_spike",
                }
            )

    return anomalies
