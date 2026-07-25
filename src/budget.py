from config import MODEL_PRICING

def calculateCost(model, usage):
    pricing = MODEL_PRICING.get(model)
    if pricing == None or usage == None:
        return None
    if pricing["input"] == None or pricing["output"] == None:
        return None

    prompt_cost = usage["prompt_tokens"] * pricing["input"]
    completion_cost = usage["completion_tokens"] * pricing["output"]
    return round((prompt_cost + completion_cost) / 1_000_000, 6)

def logUsage(usage_log, stage, persona, usage, duration_seconds=None):
    if usage == None:
        return

    usage_log.append({
        "stage": stage,
        "persona": persona,
        "model": usage["model"],
        "prompt_tokens": usage["prompt_tokens"],
        "completion_tokens": usage["completion_tokens"],
        "total_tokens": usage["total_tokens"],
        "cost_usd": calculateCost(usage["model"], usage),
        "duration_seconds": duration_seconds,
    })

def totalTokens(usage_log):
    total = 0
    for entry in usage_log:
        total += entry["total_tokens"]
    return total

def totalCost(usage_log):
    total = 0.0
    has_pricing = False

    for entry in usage_log:
        if entry["cost_usd"] != None:
            total += entry["cost_usd"]
            has_pricing = True

    if not has_pricing:
        return None
    return round(total, 6)

def budgetExceeded(usage_log, token_budget):
    if token_budget == None:
        return False
    return totalTokens(usage_log) >= token_budget
