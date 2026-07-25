import json
from colors import colorize, YELLOW

def parseEvaluation(raw):
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text)

def scoreResponses(evaluations, valid_ids):
    valid_id_set = set(valid_ids)
    totals = {}
    counts = {}
    hallucinations = {}

    for persona, evaluation in evaluations.items():
        if evaluation is None:
            continue

        for response_id, result in evaluation.get("evaluations", {}).items():
            if response_id not in valid_id_set:
                print(colorize(f"{persona} referenced an unknown response id ({response_id}), ignoring it.", YELLOW))
                continue

            score = 0
            for dimension in result["dimensions"].values():
                score += dimension["score"]

            totals[response_id] = totals.get(response_id, 0) + score
            counts[response_id] = counts.get(response_id, 0) + 1

            if result.get("hallucination_flag"):
                hallucinations.setdefault(response_id, []).append(persona)

    averages = {}
    for response_id in totals:
        averages[response_id] = round(totals[response_id] / counts[response_id], 2)

    return averages, hallucinations

def pickWinner(averages):
    if not averages:
        return None
    return max(averages, key=averages.get)
