import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from config import GENERATION_MODELS, EVALUATION_MODELS, PERSONA_ENDPOINTS
from send_requests import sendRequestGen, sendRequestEval, personaLoader
from anonymize import randomize
from orchestrator import parseEvaluation, scoreResponses, pickWinner
from budget import logUsage, totalTokens, totalCost, budgetExceeded
from colors import colorize, BOLD, CYAN, GREEN, RED, YELLOW

PERSONAS = list(PERSONA_ENDPOINTS.keys()) # order matches EVALUATION_MODELS by index

def buildSchemaHint(response_ids):
    evaluations = {}
    for response_id in response_ids:
        evaluations[response_id] = {
            "evaluator_confidence": "HIGH/MEDIUM/LOW/UNKNOWN",
            "dimensions": {
                "factual_accuracy": {"score": 0, "reason": "brief reason"},
                "completeness": {"score": 0, "reason": "brief reason"},
                "reasoning_quality": {"score": 0, "reason": "brief reason"},
            },
            "total_score": 0,
            "hallucination_flag": False,
            "hallucination_detail": None,
            "hallucination_assessment": {"flag": False, "severity": None, "issues": []},
            "evaluation_notes": None,
        }

    schema = {"arbiter_id": "ARBITER-ID", "evaluations": evaluations}
    return json.dumps(schema, indent=2)

def buildEvaluationPrompt(user_prompt, responses, response_ids):
    parts = []
    for response_id, text in responses.items():
        parts.append(f"{response_id}:\n{text}")
    formatted = "\n\n".join(parts)

    return (
        f"Original question: {user_prompt}\n\n"
        f"Evaluate each of the following anonymous responses:\n\n{formatted}\n\n"
        f"Return JSON in this exact top-level shape, using exactly these response ids "
        f"({', '.join(response_ids)}) and no others:\n{buildSchemaHint(response_ids)}"
    )

def runCouncil(user_prompt, token_budget=None):
    start_time = time.time()
    usage_log = []

    print(colorize(f"\n[1/3] Generation - calling {len(GENERATION_MODELS)} models in parallel", BOLD + CYAN))
    stage_start = time.time()
    generator_outputs = {}
    with ThreadPoolExecutor(max_workers=len(GENERATION_MODELS)) as executor:
        futures = {}
        for model in GENERATION_MODELS:
            print(f"  -> {model} sent")
            futures[executor.submit(sendRequestGen, model, user_prompt)] = (model, time.time())

        for future in as_completed(futures):
            model, call_start = futures[future]
            content, usage = future.result()
            duration = round(time.time() - call_start, 2)
            logUsage(usage_log, "generation", None, usage, duration_seconds=duration)
            if content:
                tokens = usage["total_tokens"] if usage else "?"
                print(colorize(f"  <- {model} responded ({tokens} tokens, {duration}s)", GREEN))
                generator_outputs[model] = content
            else:
                print(colorize(f"  <- {model} failed ({duration}s)", RED))
    generation_seconds = round(time.time() - stage_start, 2)
    print(colorize(f"[1/3] Generation done in {generation_seconds}s", CYAN))

    if len(generator_outputs) < 2:
        print(colorize("Not enough generators responded to run an evaluation.", RED))
        return None

    if budgetExceeded(usage_log, token_budget):
        print(colorize(f"Token budget of {token_budget} exhausted during generation. Stopping before evaluation.", YELLOW))
        return None

    anonymized, id_to_model = randomize(generator_outputs)
    response_ids = list(anonymized.keys())
    evaluation_prompt = buildEvaluationPrompt(user_prompt, anonymized, response_ids)

    print(colorize(f"\n[2/3] Evaluation - calling {len(EVALUATION_MODELS)} arbiters in parallel", BOLD + CYAN))
    stage_start = time.time()
    evaluations = {}
    with ThreadPoolExecutor(max_workers=len(EVALUATION_MODELS)) as executor:
        futures = {}
        for persona, model in zip(PERSONAS, EVALUATION_MODELS):
            instructions = personaLoader(persona)
            print(f"  -> {persona} ({model}) sent")
            futures[executor.submit(sendRequestEval, model, evaluation_prompt, instructions)] = (persona, time.time())

        for future in as_completed(futures):
            persona, call_start = futures[future]
            raw, usage = future.result()
            duration = round(time.time() - call_start, 2)
            logUsage(usage_log, "evaluation", persona, usage, duration_seconds=duration)

            if raw == None:
                print(colorize(f"  <- {persona} failed ({duration}s)", RED))
                evaluations[persona] = None
                continue

            try:
                evaluations[persona] = parseEvaluation(raw)
                tokens = usage["total_tokens"] if usage else "?"
                print(colorize(f"  <- {persona} responded ({tokens} tokens, {duration}s)", GREEN))
            except json.JSONDecodeError:
                print(colorize(f"  <- {persona} returned invalid JSON, skipping it", YELLOW))
                evaluations[persona] = None
    evaluation_seconds = round(time.time() - stage_start, 2)
    print(colorize(f"[2/3] Evaluation done in {evaluation_seconds}s", CYAN))

    budget_hit = budgetExceeded(usage_log, token_budget)
    if budget_hit:
        print(colorize(f"Token budget of {token_budget} reached during evaluation.", YELLOW))

    print(colorize("\n[3/3] Aggregating scores", BOLD + CYAN))
    scores, hallucinations = scoreResponses(evaluations, response_ids)
    winner_id = pickWinner(scores)

    if winner_id == None:
        print(colorize("No evaluator produced a usable score.", RED))
        return None

    return {
        "prompt": user_prompt,
        "responses": anonymized,
        "id_to_model": id_to_model,
        "evaluations": evaluations,
        "scores": scores,
        "hallucinations": hallucinations,
        "winner_id": winner_id,
        "winner_response": anonymized[winner_id],
        "winner_model": id_to_model[winner_id],
        "usage_log": usage_log,
        "total_tokens": totalTokens(usage_log),
        "total_cost_usd": totalCost(usage_log),
        "token_budget": token_budget,
        "budget_exceeded": budget_hit,
        "elapsed_seconds": round(time.time() - start_time, 2),
        "generation_seconds": generation_seconds,
        "evaluation_seconds": evaluation_seconds,
    }
