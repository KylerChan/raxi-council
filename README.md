# Raxi Council

A multi-agent AI evaluation framework that improves the reliability of LLM outputs by separating generation from judgment.

Instead of trusting a single model's response, Raxi Council asks multiple independent models to answer the same prompt. Their responses are anonymized and evaluated by a separate panel of evaluator models, so no evaluator knows which model produced which response. This removes model-identity bias from scoring and lets the strongest response win on merit.

Raxi Council is not another chat model — it's an orchestration and verification layer that coordinates multiple models to produce a more transparent, auditable result.

## How it works

1. **Prompt submission** — the user provides a prompt.
2. **Generation** — three generator models answer the prompt independently, in parallel.
3. **Anonymization** — responses are shuffled and rekeyed (`model-01`, `model-02`, ...) before being passed downstream. The mapping back to the original model is kept aside and never shown to the evaluators.
4. **Evaluation** — three evaluator personas (Expert, Logician, Sceptic), each backed by its own model, independently score every anonymized response against a shared rubric: factual accuracy, completeness, and reasoning quality. Evaluators also flag hallucinations.
5. **Aggregation** — scores are averaged across evaluators, a winning response is selected, and any hallucination flags or scoring disagreements are surfaced.
6. **Report** — results are written to `/results`, including every response, every evaluator's full reasoning, and a token/cost/timing usage breakdown.

## Design principles

- **Model-agnostic** — works with any combination of models.
- **Blind evaluation** — evaluators never know which model produced a given response.
- **Independent judgment** — multiple evaluators reduce reliance on any single model's bias.
- **Transparency** — every score is accompanied by written reasoning, not just a number.
- **Modularity** — generators, evaluators, and personas are all independently configurable.

## Project structure

```
prompts/               persona system prompts (expert, logician, sceptic)
src/
  config.py             models, API endpoint, pricing, persona file paths
  send_requests.py      API calls to the generator/evaluator models
  anonymize.py          shuffles and rekeys responses before evaluation
  orchestrator.py       parses evaluator output, scores responses, picks a winner
  budget.py             tracks tokens and cost per call, per stage, per run
  colors.py             terminal color helpers
  council.py            orchestration layer that wires the pipeline together
  main.py               entry point — prompts the user, runs the pipeline, saves the report
results/                generated reports from each run
```

## Setup

Copy the example environment file and add your API key:

```bash
cp .env.example .env
```

```
AIAND_API_KEY=your_actual_key
```

Install dependencies:

```bash
pip install requests python-dotenv
```

## Usage

```bash
cd src
python3 main.py
```

You'll be prompted for:
- A prompt
- An optional report name
- An optional token budget (leave blank for no cap)

The pipeline runs with live progress output per model, prints a verdict summary to the console, and saves a full report to `/results`.

## Output

Each saved report includes:
- Every response from every generator model
- Every evaluator's score and written reasoning for every response
- Any hallucination flags
- A full usage table with tokens, cost, and per-call timing

## Current limitations

This is a lean, from-scratch implementation. It does not currently include:
- Retry logic on failed API calls
- Response caching
- Semantic entropy clustering
- Prompt safety pre-checks

These are present in more hardened reference implementations of this idea but were intentionally left out of this build to keep the pipeline simple and easy to follow.
