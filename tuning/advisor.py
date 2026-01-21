# tuning/advisor.py

def suggest_tuning(failure_heatmap: dict, total_steps: int):
    """
    Returns human-readable tuning suggestions
    based on failure dominance.
    """

    suggestions = []

    if total_steps == 0:
        return ["No replay data available for tuning"]

    for component, count in failure_heatmap.items():
        ratio = count / total_steps

        if ratio > 0.8:
            suggestions.append(
                f"[HIGH] {component} filter blocks {int(ratio*100)}% of setups — consider relaxing threshold slightly"
            )
        elif ratio > 0.5:
            suggestions.append(
                f"[MEDIUM] {component} filter blocks {int(ratio*100)}% of setups — monitor closely"
            )
        else:
            suggestions.append(
                f"[LOW] {component} filter healthy ({int(ratio*100)}%)"
            )

    return suggestions
