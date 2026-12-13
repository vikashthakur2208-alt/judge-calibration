"""Agreement metrics for comparing human scores with automated scores.

Cohen's kappa is implemented directly here (standard formula) so the repo
does not need scikit-learn just to compute one number. The implementation
is covered by tests with hand-checked examples.
"""

LABELS = (1, 2, 3, 4, 5)


def _valid_pairs(human_scores, predicted_scores):
    if len(human_scores) != len(predicted_scores):
        raise ValueError("human and predicted score lists must have the same length")
    pairs = []
    invalid = 0
    for human, predicted in zip(human_scores, predicted_scores):
        if isinstance(human, bool) or human not in LABELS:
            raise ValueError(f"human score must be an integer from 1 to 5, got {human!r}")
        if predicted is None:
            invalid += 1
            continue
        if isinstance(predicted, bool) or predicted not in LABELS:
            raise ValueError(f"predicted score must be an integer from 1 to 5 or None, got {predicted!r}")
        pairs.append((human, predicted))
    if not pairs:
        raise ValueError("no valid score pairs to compare")
    return pairs, invalid


def exact_match_rate(human_scores, predicted_scores):
    """Fraction of pairs where both scores are exactly equal."""
    pairs, _ = _valid_pairs(human_scores, predicted_scores)
    return sum(1 for human, predicted in pairs if human == predicted) / len(pairs)


def within_one_rate(human_scores, predicted_scores):
    """Fraction of pairs where the scores differ by at most one point."""
    pairs, _ = _valid_pairs(human_scores, predicted_scores)
    return sum(1 for human, predicted in pairs if abs(human - predicted) <= 1) / len(pairs)


def cohens_kappa(human_scores, predicted_scores):
    """Cohen's kappa: agreement beyond what chance agreement would give."""
    pairs, _ = _valid_pairs(human_scores, predicted_scores)
    n = len(pairs)
    observed = sum(1 for human, predicted in pairs if human == predicted) / n
    human_counts = {label: 0 for label in LABELS}
    predicted_counts = {label: 0 for label in LABELS}
    for human, predicted in pairs:
        human_counts[human] += 1
        predicted_counts[predicted] += 1
    expected = sum(
        (human_counts[label] / n) * (predicted_counts[label] / n) for label in LABELS
    )
    if expected == 1.0:
        return 1.0 if observed == 1.0 else 0.0
    return (observed - expected) / (1.0 - expected)


def confusion_matrix(human_scores, predicted_scores, labels=LABELS):
    """Rows are human scores, columns are predicted scores."""
    pairs, _ = _valid_pairs(human_scores, predicted_scores)
    index = {label: i for i, label in enumerate(labels)}
    matrix = [[0 for _ in labels] for _ in labels]
    for human, predicted in pairs:
        matrix[index[human]][index[predicted]] += 1
    return matrix


def agreement_summary(human_scores, predicted_scores):
    """Return the headline agreement numbers for one automated scorer."""
    pairs, invalid = _valid_pairs(human_scores, predicted_scores)
    human_valid = [human for human, _ in pairs]
    predicted_valid = [predicted for _, predicted in pairs]
    return {
        "n_valid": len(pairs),
        "n_invalid": invalid,
        "exact_match_rate": exact_match_rate(human_valid, predicted_valid),
        "within_one_rate": within_one_rate(human_valid, predicted_valid),
        "cohens_kappa": cohens_kappa(human_valid, predicted_valid),
        "mean_absolute_error": sum(abs(h - p) for h, p in pairs) / len(pairs),
        "confusion_matrix": confusion_matrix(human_valid, predicted_valid),
    }
