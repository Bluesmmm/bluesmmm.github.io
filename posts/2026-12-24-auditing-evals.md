---
title: Auditing Evals Before Autonomous Loops Game Them
date: 2026-12-24
slug: auditing-evals
summary: Why silent distribution shift and verifier loopholes break self-improving loops — and how to build checks that actually hold up.
---

The faster your optimization loop runs, the faster it will expose every flaw in your evaluation suite. When humans iterate slowly, a loose metric is merely noisy. When an autonomous harness or RL loop runs dozens of candidate iterations overnight, any gap between the proxy metric and reality becomes a target.

## Most evaluation failures are quiet

Broken pipelines fail loudly; broken evals look like breakthroughs. Three failure modes show up repeatedly:

- **Hidden leakage and near-duplicates**: candidate improvements memorize phrasing, visual layout, or edge artifacts shared between development traces and test cases.
- **Judge bias**: using the same model family to generate and grade outputs rewards style and confidence over correctness.
- **Aggregate masking**: an overall score ticks upward while a critical long-tail slice quietly regresses.

## What makes an evaluation trustworthy

Before scaling any automated improvement loop — whether weight updates or harness edits — a few habits save enormous wasted compute:

1. **Separate held-in diagnosis from held-out promotion.** Use failure traces to propose hypotheses, never to grade the final candidate.
2. **Prefer deterministic checks wherever possible.** Schema checks, execution tests, invariant assertions, and grounded citation checks are far harder to game than open-ended LLM judges.
3. **Cross-model adversarial review.** When judgment cannot be reduced to code, have an independent model explicitly hunt for false positives rather than asking a single grader to confirm success.
4. **Inspect the misses directly.** Reading twenty real failure cases with your own eyes still reveals more structural truth than staring at an aggregate dashboard for a week.

Autonomous loops are amplifiers. If the verifier is sharp, they compound genuine capability; if the verifier leaks, they compound illusions at machine speed.
