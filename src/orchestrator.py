import json
from colors import colorize, YELLOW
from config import ARBITER_WEIGHTS, DIMENSION_WEIGHTS

def parseEvaluation(raw):
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text)

def weightedDimensionScore(dimensions):
    score = 0.0
    for dimension, weight in DIMENSION_WEIGHTS.items():
        score += dimensions[dimension]["score"] * weight
    return score # 0-10 scale, weighted by dimension importance

def scoreResponses(evaluations, valid_ids):
    valid_id_set = set(valid_ids)
    weighted_totals = {}
    weight_sums = {}
    hallucinations = {}

    for persona, evaluation in evaluations.items():
        if evaluation is None:
            continue

        arbiter_weight = ARBITER_WEIGHTS.get(persona, 0)

        for response_id, result in evaluation.get("evaluations", {}).items():
            if response_id not in valid_id_set:
                print(colorize(f"{persona} referenced an unknown response id ({response_id}), ignoring it.", YELLOW))
                continue

            score = weightedDimensionScore(result["dimensions"])

            weighted_totals[response_id] = weighted_totals.get(response_id, 0.0) + score * arbiter_weight
            weight_sums[response_id] = weight_sums.get(response_id, 0.0) + arbiter_weight

            if result.get("hallucination_flag"):
                hallucinations.setdefault(response_id, []).append(persona)

    scores = {}
    for response_id, weight_sum in weight_sums.items():
        if weight_sum <= 0:
            continue
        normalized = weighted_totals[response_id] / weight_sum # renormalize in case an arbiter is missing
        scores[response_id] = round(normalized * 10, 2) # scale from /10 to /100

    return scores, hallucinations

def pickWinner(averages):
    if not averages:
        return None
    return max(averages, key=averages.get)
