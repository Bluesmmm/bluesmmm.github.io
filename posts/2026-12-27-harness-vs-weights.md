---
title: Harness vs. Weights: Where Should Intelligence Live?
date: 2026-12-27
slug: harness-vs-weights
summary: A practical decision frame for choosing between data synthesis, post-training weights, and tightening the surrounding agent harness.
---

When an LLM system falls short in production, teams usually reach for whichever lever they know best. Modeling teams jump straight to fine-tuning; product teams keep layering prompts, tools, and heuristics around a frozen model. Both habits waste months when applied to the wrong bottleneck.

A cleaner way to think about the stack is to ask **where a capability naturally belongs**.

## Put it in the harness first when the failure is structural

Many failures that look like "the model isn't smart enough" turn out to be context, state, or verification bugs:

- Missing or noisy context fed into the window.
- Ambiguous tool schemas that invite malformed calls.
- No deterministic check before an agent commits a change or returns an answer.

Training a model to compensate for a sloppy harness is expensive and fragile. Tightening boundaries, adding structured feedback, and enforcing regression gates around a fixed model often deliver larger gains in hours rather than weeks.

## Move to data and weights when the failure is perceptual or behavioral

Harnesses hit a clear ceiling when the bottleneck lives inside the model's core representation or reasoning distribution:

- Domain-specific visual or structured judgment that prompting cannot stabilize.
- Consistent latency or token-budget requirements where long multi-step scaffolding is too slow or expensive.
- Repeated error modes across diverse inputs where targeted synthetic data and post-training permanently shift the base behavior.

Once you can describe a failure mode cleanly enough to synthesize hard examples and verify them automatically, distilling that capability into weights compounds across every downstream workflow.

## Treat the boundary as dynamic

The right split between weights and harness is not fixed. As base models improve, brittle harness workarounds should be deleted rather than preserved. Conversely, as tasks grow longer and more open-ended, new verification and coordination layers become necessary around the model.

Good system judgment is mostly knowing which layer to edit next — and resisting the urge to fine-tune away a harness bug.
