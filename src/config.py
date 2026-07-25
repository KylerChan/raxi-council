from dotenv import load_dotenv # type: ignore
import os

load_dotenv()

AIAND_ENDPOINT = "https://api.aiand.com/v1/chat/completions"
AIAND_API_KEY = os.getenv("AIAND_API_KEY", "").strip()
GENERATION_MODELS = ['deepseek-ai/deepseek-v4-flash', 'google/gemma-4-31b-it', 'qwen/qwen3.6-27b']
EVALUATION_MODELS = ['deepseek-ai/deepseek-v4-pro', 'zai-org/glm-5.2', 'openai/gpt-oss-120b']
MAX_TOKENS_GENERATOR = 1024
MAX_TOKENS_EVALUATOR = 768

PERSONA_ENDPOINTS = { # filepaths of where the different persona files reside
    "expert": "../prompts/expert.txt",
    "logician": "../prompts/logician.txt",
    "sceptic": "../prompts/sceptic.txt",
    "semantic_entropy": "../prompts/semantic_entropy.txt"
}

ARBITER_WEIGHTS = { # how much each evaluator's score counts toward the final weighted score
    "sceptic": 0.5,
    "expert": 0.25,
    "logician": 0.25
}

DIMENSION_WEIGHTS = { # how much each rubric dimension counts toward a single evaluator's score
    "factual_accuracy": 0.5,
    "completeness": 0.25,
    "reasoning_quality": 0.25
}

SEMANTIC_ENTROPY_MODEL = 'qwen/qwen3.6-27b' # free tier, used for the extra semantic clustering call

HEADERS = { # preset headers so that I don't have to keep typing it out, designed for modularity
    "Authorization": f"Bearer {AIAND_API_KEY}",
    "Content-Type": "application/json"
}

MODEL_PRICING = { 
    'qwen/qwen3.6-27b': {'input': 0, 'output': 0},
    'deepseek-ai/deepseek-v4-flash': {'input': 0.15, 'output': 0.25},
    'google/gemma-4-31b-it': {'input': 0.20, 'output': 0.50},
    'openai/gpt-oss-120b': {'input': 0.15, 'output': 0.60},
    'deepseek-ai/deepseek-v4-pro': {'input': 1.00, 'output': 2.50},
    'moonshotai/kimi-k2.7-code': {'input': 0.75, 'output': 3.50},
    'moonshotai/kimi-k2.6': {'input': 0.85, 'output': 3.50},
    'zai-org/glm-5.2': {'input': 1.00, 'output': 4.00},
    'zai-org/glm-5.1': {'input': 1.40, 'output': 4.40}
}