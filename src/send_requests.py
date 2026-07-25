import requests as r # type: ignore
from config import AIAND_API_KEY, GENERATION_MODELS, EVALUATION_MODELS, MAX_TOKENS_EVALUATOR, MAX_TOKENS_GENERATOR, AIAND_ENDPOINT, HEADERS, PERSONA_ENDPOINTS

original_mapping_generator = {}
original_mapping_evaluator = {}

def extractUsage(model, data):
    raw_usage = data.get("usage", {})
    return {
        "model": model,
        "prompt_tokens": raw_usage.get("prompt_tokens", 0),
        "completion_tokens": raw_usage.get("completion_tokens", 0),
        "total_tokens": raw_usage.get("total_tokens", 0),
    }

def sendRequestGen(model, prompt, max_tokens=MAX_TOKENS_GENERATOR):
    PAYLOAD = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}]
    }
    res = r.post(AIAND_ENDPOINT, headers=HEADERS, json=PAYLOAD)
    if res.status_code != 200:
        print(f"Generation request failed: HTTP {res.status_code}")
        try:
            print(res.json())
        except ValueError:
            print(res.text)
        return None, None

    data = res.json()

    actual_content = data["choices"][0]["message"]["content"]
    original_mapping_generator[model] = actual_content
    return actual_content, extractUsage(model, data)

def personaLoader(persona):
    text_endpoint = PERSONA_ENDPOINTS[persona]
    file = open(text_endpoint, "r")
    content = file.read()
    file.close()
    return content

def sendRequestEval(model, prompt, persona_instructions, max_tokens=MAX_TOKENS_EVALUATOR):
    PAYLOAD = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": persona_instructions},
            {"role": "user", "content": prompt}
        ]
    }
    res = r.post(AIAND_ENDPOINT, headers=HEADERS, json=PAYLOAD)
    if res.status_code != 200:
        print(f"Evaluation request failed: HTTP {res.status_code}")
        try:
            print(res.json())
        except ValueError:
            print(res.text)
        return None, None

    data = res.json()
    actual_content = data["choices"][0]["message"]["content"]
    original_mapping_evaluator[model] = actual_content
    return actual_content, extractUsage(model, data)