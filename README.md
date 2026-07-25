# Raxi Council

Raxi Council is an early-stage research framework for coordinating multiple
language models to answer a prompt, then having a separate panel of models
score the answers blind. It is an orchestration layer, not a chat model.

## Status

**This is a research prototype, not a validated system.** The pipeline runs
end to end, but its central premise — that blind, multi-evaluator scoring
produces better or more reliable answers than a single model — has **not** been
tested. No experiments have been run. The `results/` directory is empty, the
repository contains no benchmark, no dataset, and no automated tests. Nothing in
this repository currently supports or refutes any claim about output quality,
reliability, or hallucination reduction.

Read the three sections below carefully: they separate what the code does today
from what is hypothesized and what is planned. Do not treat the architecture
description as evidence that the architecture works.

## Motivation and research questions

The framework is built to investigate a set of open questions. None are answered
here; they are the questions the design is intended to make testable:

- If several models answer the same prompt and a separate panel scores the
  answers without knowing which model produced which, does removing model
  identity change which answer is selected, and does it change it for the
  better?
- Does aggregating scores across multiple evaluator personas yield a more stable
  ranking than relying on a single evaluator?
- Can meaning-level agreement between generators (semantic clustering) serve as a
  useful signal of answer uncertainty?

These are hypotheses under investigation, not findings.

## (a) What the code currently does

The following is implemented in `src/` and runs when you execute `main.py`. It
has been exercised manually during development but is not covered by any
automated test, and "runs" is not the same as "produces correct or useful
output."

1. **Prompt safety pre-check** (`safety.py`) — a regular-expression keyword
   classifier scans the prompt for a fixed list of harmful-content patterns
   (weapons, cyber abuse, self-harm, violent harm, fraud, illegal drug
   production). If a pattern matches, the run is blocked before any model is
   called. This is a crude lexical filter, not a trained safety model, and its
   accuracy (false positives / false negatives) has not been measured.
2. **Generation** — the generator models listed in `config.py` are each sent the
   prompt in parallel via a thread pool (`council.py`, `send_requests.py`). If
   fewer than two respond, the run stops.
3. **Anonymization** (`anonymize.py`) — the responses are shuffled and relabeled
   `model-01`, `model-02`, … The label-to-model mapping is kept aside and is not
   included in the text sent to evaluators. In addition to relabeling, each
   response body is scrubbed for explicit self-identification: a list of regular
   expressions detects self-naming phrases ("As Claude,", "I'm ChatGPT", "As an
   AI developed by OpenAI"), first-person model/version references ("I'm running
   on GPT-4", "I'm Claude 3.5 Sonnet"), and knowledge-cutoff statements ("my
   training data goes up to …"), and replaces each match with a neutral
   equivalent ("As an AI assistant,"). Model and maker names are only rewritten
   inside a self-referential frame, so a topical mention ("GPT-4 scored well on
   MMLU") is left unchanged. Every substitution is recorded per response in an
   audit table in the saved report (not shown to evaluators) so the firing rate
   and any false positives/negatives can be reviewed. This addresses explicit
   self-identification only; it does not address stylistic fingerprinting (see
   Current limitations).
4. **Evaluation** — three evaluator personas (Expert, Logician, Sceptic), each
   backed by a model from `config.py`, are asked to score every anonymized
   response against a three-part rubric (factual accuracy, completeness,
   reasoning quality) and to return a `hallucination_flag`. Personas are defined
   by the system prompts in `prompts/`. A fourth call performs semantic
   clustering (below). Malformed or missing evaluator output is tolerated: that
   evaluator is dropped for the run.
5. **Aggregation / scoring** (`orchestrator.py`) — each evaluator's per-dimension
   scores are combined using the dimension weights in `config.py` (factual
   accuracy 0.5, completeness 0.25, reasoning quality 0.25), then combined across
   evaluators using the arbiter weights in `config.py` (sceptic 0.5, expert 0.25,
   logician 0.25), renormalized if an evaluator is missing, and scaled to /100.
   The highest-scoring response is selected as the winner. Hallucination flags
   are collected per response. These weights are hand-chosen defaults; they have
   not been tuned or validated against any ground truth.
6. **Semantic clustering** (`semantic_entropy.py`) — a single model call groups
   the generator responses into meaning-equivalent clusters; the code then
   computes the Shannon entropy over cluster sizes and reports a normalized
   entropy and an "agreement score." If the clustering call fails or returns
   invalid JSON, it falls back to treating every response as its own cluster.
   This is inspired by semantic-entropy work but is not the sampling-based method
   from that literature, and it has not been validated as an uncertainty measure.
7. **Budget and usage tracking** (`budget.py`) — per-call token counts and, where
   pricing is configured, estimated cost are logged. An optional token budget can
   halt the run before or during evaluation.
8. **Reporting** (`main.py`) — a verdict summary is printed to the console and a
   full Markdown report is written to `results/`, including every response, every
   evaluator's scores and written reasoning, hallucination flags, the semantic
   clustering result, and a token/cost/timing table.

## (b) Hypothesized but untested

These are design intentions. No experimental results in this repository support
or refute any of them:

- **Blind evaluation is intended to test whether** removing model identity from
  scoring reduces model-identity bias. Whether it does is unmeasured.
- **Multi-evaluator aggregation is intended to test whether** using several
  evaluators produces a more stable or less biased ranking than a single
  evaluator. Unmeasured.
- **The rubric and weights are intended to** approximate answer quality. Whether
  the resulting scores correlate with any external notion of correctness is
  unmeasured.
- **Hallucination flagging is intended to** surface fabricated content. Whether
  the evaluator models actually detect hallucinations, and at what rate, is
  unmeasured.
- **The semantic agreement score is intended to** act as a signal of generator
  uncertainty. Whether it correlates with actual answer correctness is
  unmeasured.

There is currently no evidence that the pipeline improves reliability, reduces
hallucinations, or selects better answers than a single model would.

## (c) Planned / future work

Not implemented in this repository:

- Retry logic on failed or rate-limited API calls (`send_requests.py` makes a
  single attempt per call).
- Response caching.
- Any evaluation harness, benchmark dataset, or ground-truth comparison that
  would let the questions in the Motivation section be answered.
- Automated tests beyond the anonymization scrubber (`tests/test_anonymize.py`);
  the rest of the pipeline has no test coverage.
- A dependency manifest (`requirements.txt` / `pyproject.toml`).
- Tuning or ablation of the evaluator and dimension weights.

## Design principles

These describe how the code is structured, not outcomes it achieves:

- **Model-agnostic** — generator and evaluator model lists are configuration in
  `config.py`.
- **Blind by construction** — evaluators receive relabeled responses with
  explicit self-identification scrubbed from the bodies; the label-to-model
  mapping is withheld from them. This is partial: it does not remove stylistic
  cues (see Current limitations).
- **Multiple evaluators** — scoring is spread across several persona/model pairs
  rather than one.
- **Auditable output** — every score is accompanied by the evaluator's written
  reasoning in the saved report.
- **Modular** — generators, evaluators, and personas are independently
  configurable.

## Project structure

```
prompts/                persona system prompts (expert, logician, sceptic,
                        semantic_entropy)
src/
  config.py             model lists, API endpoint, pricing, weights, persona paths
  send_requests.py      API calls to the generator/evaluator models
  safety.py             regex-based prompt safety pre-check
  anonymize.py          shuffles and relabels responses before evaluation
  orchestrator.py       parses evaluator output, weights/scores responses, picks winner
  semantic_entropy.py   LLM clustering + entropy computation over generator answers
  budget.py             tracks tokens and cost per call, per stage, per run
  colors.py             terminal color helpers
  council.py            orchestration layer that wires the pipeline together
  main.py               entry point — prompts the user, runs the pipeline, saves the report
results/                output reports are written here (currently empty)
```

## Setup

The code targets an OpenAI-compatible chat-completions endpoint configured in
`config.py` (`AIAND_ENDPOINT`) using the model names listed there. It does not
verify that those models or that endpoint are available to you; you must supply a
working key and reachable models.

Copy the example environment file and add your API key:

```bash
cp .env.example .env
```

```
AIAND_API_KEY=your_actual_key
```

There is no dependency manifest. Install the two required packages directly
(developed against Python 3.13):

```bash
pip install requests python-dotenv
```

## Usage

The persona prompt paths in `config.py` are relative, so run from the `src`
directory:

```bash
cd src
python3 main.py
```

You will be prompted for:
- A prompt
- An optional report name
- An optional token budget (leave blank for no cap)

The pipeline prints live per-model progress, prints a verdict summary, and saves
a full report to `results/`. The verdict reflects only the evaluator models'
scoring for that run; it is not a measure of correctness.

## Current limitations

What a reader should **not** assume this project has shown:

- It has **not** been benchmarked against single-model answering, or against any
  other baseline.
- It has **not** been shown to improve reliability, accuracy, or transparency of
  outputs.
- It has **not** been shown to reduce or reliably detect hallucinations.
- The blind-evaluation, multi-evaluator, and semantic-agreement mechanisms have
  **not** been shown to have any measurable effect on which answer is chosen or
  on answer quality.
- The evaluator weights, dimension weights, rubric, and safety patterns are
  hand-chosen and **unvalidated**.
- The safety pre-check is a keyword filter with **unmeasured** false-positive and
  false-negative rates; it is not a substitute for a real safety system.
- Anonymization is **not** the same as fully blind evaluation. The scrubber
  removes explicit self-identification (self-naming phrases, first-person
  model/version references, knowledge-cutoff statements) via a fixed list of
  regular expressions. It does **not** address stylistic fingerprinting —
  formatting habits, phrasing patterns, characteristic sentence structure — which
  can still let an evaluator infer the source model. Normalizing style was
  deliberately left out because rewriting tone risks distorting the content being
  evaluated. The regex list also has its own **unmeasured** false-positive and
  false-negative rates; the per-response audit table in each report exists so
  those can be reviewed manually. Do not assume evaluation is fully blind.

Known functional gaps: no retry logic, no caching, no evaluation harness, no
dependency manifest, and no automated tests outside the anonymization scrubber
(see Planned / future work).
