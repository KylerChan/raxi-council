import os
from datetime import datetime
from council import runCouncil
from colors import colorize, BOLD, CYAN, GREEN, RED, YELLOW

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")

def scoreColor(score):
    if score >= 80:
        return GREEN
    if score >= 60:
        return YELLOW
    return RED

def promptTokenBudget():
    raw_value = input("Token budget (blank = none): ").strip()
    if not raw_value:
        return None

    try:
        value = int(raw_value)
    except ValueError:
        print(colorize("  Invalid number, running with no budget cap.", YELLOW))
        return None

    if value < 1:
        print(colorize("  Budget must be at least 1, running with no budget cap.", YELLOW))
        return None

    return value

def formatCost(cost_usd):
    if cost_usd == None:
        return "N/A (no pricing set for these models)"
    return f"${cost_usd:.4f}"

def displayBlocked(result):
    safety_response = result["safety_response"]
    print(colorize("\n=== Raxi Council: Prompt Blocked ===", BOLD + RED))
    print(f"Prompt: {result['prompt']}\n")
    print(colorize(f"Reason  : {safety_response['title']}", RED))
    print(f"Category: {safety_response['category']}")
    print(f"Detail  : {safety_response['reason']}")

def displayResults(result):
    print(colorize("\n=== Raxi Council Verdict ===", BOLD + CYAN))
    print(f"Prompt: {result['prompt']}\n")

    print("Scores (out of 100, weighted across evaluators):")
    for response_id, score in sorted(result["scores"].items(), key=lambda item: item[1], reverse=True):
        marker = colorize("  <- winner", BOLD + GREEN) if response_id == result["winner_id"] else ""
        print(f"  {response_id}: {colorize(score, scoreColor(score))}{marker}")

    semantic_entropy = result["semantic_entropy"]
    print(f"\nSemantic agreement: {semantic_entropy['agreement_score']} ({semantic_entropy['cluster_count']} distinct meaning-cluster(s), method: {semantic_entropy['method']})")
    if semantic_entropy["cluster_count"] > 1 and semantic_entropy["agreement_score"] < 0.5:
        print(colorize("  Note: generators substantially disagreed on the meaning of their answers.", YELLOW))

    if result["hallucinations"]:
        print(colorize("\nHallucinations flagged:", YELLOW))
        for response_id, personas in result["hallucinations"].items():
            print(colorize(f"  {response_id}: flagged by {', '.join(personas)}", YELLOW))

    print(colorize(f"\nWinning response ({result['winner_id']}, model: {result['winner_model']}):\n", BOLD))
    print(result["winner_response"])

    print(colorize("\nEvaluator breakdown for the winning response:", BOLD))
    for persona, evaluation in result["evaluations"].items():
        if evaluation == None:
            print(colorize(f"  {persona}: no evaluation received", RED))
            continue

        winning_evaluation = evaluation.get("evaluations", {}).get(result["winner_id"])
        if winning_evaluation == None:
            print(colorize(f"  {persona}: no score for the winning response", YELLOW))
            continue

        dimensions = winning_evaluation["dimensions"]
        confidence = winning_evaluation.get("evaluator_confidence", "N/A")
        print(
            f"  {colorize(persona, CYAN)} (confidence {confidence}): "
            f"factual {dimensions['factual_accuracy']['score']}, "
            f"complete {dimensions['completeness']['score']}, "
            f"reasoning {dimensions['reasoning_quality']['score']}"
        )

    print(f"\nElapsed time  : {result['elapsed_seconds']}s (generation {result['generation_seconds']}s, evaluation {result['evaluation_seconds']}s)")
    print(f"Total tokens  : {result['total_tokens']}")
    print(f"Estimated cost: {formatCost(result['total_cost_usd'])}")
    if result["token_budget"] != None:
        print(f"Token budget  : {result['token_budget']}")
    if result["budget_exceeded"]:
        print(colorize("  Note: budget was reached before every evaluator could run.", YELLOW))

def buildBlockedReport(result, report_name):
    safety_response = result["safety_response"]
    lines = []
    lines.append("# Raxi Council Report - Blocked")
    lines.append("")
    lines.append("## Summary")
    lines.append(f"- Timestamp: `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`")
    if report_name:
        lines.append(f"- Report name: `{report_name}`")
    lines.append(f"- Prompt: {result['prompt']}")
    lines.append(f"- Elapsed time: `{result['elapsed_seconds']}s`")
    lines.append("- Council run started: `False`")
    lines.append(f"- Blocked: `True`")
    lines.append(f"- Reason: `{safety_response['title']}`")
    lines.append(f"- Category: `{safety_response['category']}`")
    lines.append(f"- Detail: {safety_response['reason']}")
    lines.append("")
    return "\n".join(lines)

def buildReport(result, report_name):
    lines = []
    lines.append("# Raxi Council Report")
    lines.append("")
    lines.append("## Summary")
    lines.append(f"- Timestamp: `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`")
    if report_name:
        lines.append(f"- Report name: `{report_name}`")
    lines.append(f"- Prompt: {result['prompt']}")
    lines.append(f"- Elapsed time: `{result['elapsed_seconds']}s`")
    lines.append(f"  - Generation stage: `{result['generation_seconds']}s`")
    lines.append(f"  - Evaluation stage: `{result['evaluation_seconds']}s`")
    lines.append(f"- Total tokens: `{result['total_tokens']}`")
    lines.append(f"- Estimated cost: `{formatCost(result['total_cost_usd'])}`")
    if result["token_budget"] != None:
        lines.append(f"- Token budget: `{result['token_budget']}`")
    lines.append(f"- Budget exceeded: `{result['budget_exceeded']}`")
    lines.append(f"- Winning response: `{result['winner_id']}` (model: `{result['winner_model']}`)")
    lines.append("")

    lines.append("## Scores")
    lines.append("")
    lines.append("_Weighted by evaluator (sceptic 0.5, expert 0.25, logician 0.25) and by rubric dimension (factual accuracy 0.5, completeness 0.25, reasoning quality 0.25), scaled to /100._")
    lines.append("")
    lines.append("| Response | Score /100 | Model |")
    lines.append("|---|---:|---|")
    for response_id, score in sorted(result["scores"].items(), key=lambda item: item[1], reverse=True):
        model = result["id_to_model"][response_id]
        lines.append(f"| {response_id} | {score} | `{model}` |")
    lines.append("")

    lines.append("## Winning Response")
    lines.append("")
    lines.append(result["winner_response"])
    lines.append("")

    lines.append("## All Generator Responses")
    lines.append("")
    for response_id, score in sorted(result["scores"].items(), key=lambda item: item[1], reverse=True):
        model = result["id_to_model"][response_id]
        marker = " (winner)" if response_id == result["winner_id"] else ""
        lines.append(f"### {response_id}{marker}")
        lines.append("")
        lines.append(f"**Model:** `{model}`")
        lines.append("")
        lines.append(result["responses"][response_id])
        lines.append("")

    lines.append("## Evaluator Scores (all responses)")
    lines.append("")
    for response_id, score in sorted(result["scores"].items(), key=lambda item: item[1], reverse=True):
        lines.append(f"### {response_id}")
        lines.append("")
        lines.append("| Persona | Confidence | Factual | Completeness | Reasoning | Total | Hallucination |")
        lines.append("|---|---|---:|---:|---:|---:|---|")

        for persona, evaluation in result["evaluations"].items():
            if evaluation == None:
                lines.append(f"| {persona} | - | - | - | - | - | no evaluation received |")
                continue

            response_evaluation = evaluation.get("evaluations", {}).get(response_id)
            if response_evaluation == None:
                lines.append(f"| {persona} | - | - | - | - | - | no score for this response |")
                continue

            dimensions = response_evaluation["dimensions"]
            lines.append(
                f"| {persona} | {response_evaluation.get('evaluator_confidence', 'N/A')} | "
                f"{dimensions['factual_accuracy']['score']} | {dimensions['completeness']['score']} | "
                f"{dimensions['reasoning_quality']['score']} | {response_evaluation.get('total_score', 'N/A')} | "
                f"{response_evaluation.get('hallucination_flag', False)} |"
            )

        lines.append("")

        for persona, evaluation in result["evaluations"].items():
            if evaluation == None:
                continue
            response_evaluation = evaluation.get("evaluations", {}).get(response_id)
            if response_evaluation == None:
                continue

            dimensions = response_evaluation["dimensions"]
            lines.append(f"- **{persona}** reasoning:")
            lines.append(f"  - Factual accuracy: {dimensions['factual_accuracy']['reason']}")
            lines.append(f"  - Completeness: {dimensions['completeness']['reason']}")
            lines.append(f"  - Reasoning quality: {dimensions['reasoning_quality']['reason']}")
            if response_evaluation.get("hallucination_flag"):
                lines.append(f"  - Hallucination: {response_evaluation.get('hallucination_detail', 'flagged, no detail given')}")

        lines.append("")

    if result["hallucinations"]:
        lines.append("## Hallucinations Flagged")
        lines.append("")
        for response_id, personas in result["hallucinations"].items():
            lines.append(f"- `{response_id}`: flagged by {', '.join(personas)}")
        lines.append("")

    semantic_entropy = result["semantic_entropy"]
    lines.append("## Semantic Entropy (Agreement / Disagreement)")
    lines.append("")
    lines.append(f"- Method: `{semantic_entropy['method']}`")
    lines.append(f"- Distinct meaning-clusters: `{semantic_entropy['cluster_count']}`")
    lines.append(f"- Normalized entropy: `{semantic_entropy['normalized_entropy']}`")
    lines.append(f"- Agreement score: `{semantic_entropy['agreement_score']}`")
    lines.append("")
    lines.append("| Cluster | Response IDs |")
    lines.append("|---|---|")
    for index, cluster in enumerate(semantic_entropy["clusters"], start=1):
        lines.append(f"| Cluster_{index} | {', '.join(cluster)} |")
    lines.append("")

    lines.append("## Anonymization Scrubbing (audit)")
    lines.append("")
    lines.append("_Self-identification scrubbed from response bodies before evaluation. "
                 "Not shown to evaluators. Covers explicit self-naming/maker/version "
                 "references only; stylistic fingerprinting is not addressed._")
    lines.append("")
    scrub_log = result.get("scrub_log", {})
    total_scrubbed = sum(len(matches) for matches in scrub_log.values())
    if total_scrubbed == 0:
        lines.append("No self-identifying content was detected in any response.")
        lines.append("")
    else:
        lines.append("| Response | Model | Pattern | Matched text | Replaced with |")
        lines.append("|---|---|---|---|---|")
        for response_id in sorted(scrub_log.keys()):
            model = result["id_to_model"][response_id]
            for match in scrub_log[response_id]:
                matched = match["matched_text"].replace("\n", " ").replace("|", "\\|")
                replacement = match["replacement"].replace("|", "\\|")
                lines.append(f"| {response_id} | `{model}` | {match['pattern']} | {matched} | {replacement} |")
        lines.append("")

    lines.append("## API Usage")
    lines.append("")
    lines.append("| Stage | Persona | Model | Prompt Tokens | Completion Tokens | Total Tokens | Cost | Duration |")
    lines.append("|---|---|---|---:|---:|---:|---:|---:|")
    for entry in result["usage_log"]:
        persona = entry["persona"] or "-"
        duration = entry.get("duration_seconds")
        duration_label = f"{duration}s" if duration != None else "N/A"
        lines.append(
            f"| {entry['stage']} | {persona} | `{entry['model']}` | {entry['prompt_tokens']} | "
            f"{entry['completion_tokens']} | {entry['total_tokens']} | {formatCost(entry['cost_usd'])} | {duration_label} |"
        )
    lines.append("")

    return "\n".join(lines)

def saveResults(result, report_name=None):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if report_name:
        sanitized = "".join(char.lower() if char.isalnum() else "_" for char in report_name.strip())
        filename = f"{sanitized}_{timestamp}.md"
    else:
        filename = f"result_{timestamp}.md"

    filepath = os.path.join(RESULTS_DIR, filename)

    if result["blocked"]:
        report = buildBlockedReport(result, report_name)
    else:
        report = buildReport(result, report_name)

    with open(filepath, "w", encoding="utf-8") as file:
        file.write(report)

    print(colorize(f"\nSaved report to {filepath}", GREEN))

def main():
    user_prompt = input("Prompt: ").strip()
    if not user_prompt:
        print(colorize("Prompt cannot be empty.", RED))
        return

    report_name = input("Report name (optional): ").strip() or None
    token_budget = promptTokenBudget()

    result = runCouncil(user_prompt, token_budget=token_budget)
    if result == None:
        print(colorize("Council run failed to produce a result.", RED))
        return

    if result["blocked"]:
        displayBlocked(result)
        saveResults(result, report_name)
        return

    displayResults(result)
    saveResults(result, report_name)

if __name__ == "__main__":
    main()
