# CLAUDE.md — Project Constitution

Read this file **in full** at the start of every session. If anything you are about to
do conflicts with this file, stop and say so instead of doing it.

---

## 1. What this project is

**Sentinel** — a cost-sensitive decision engine for return / COD / promo abuse rings
in Indian e-commerce. Built for the Razorpay hackathon, **Track 02 — AI Risk Manager**.

The one-line pitch:

> Most systems output a fraud score. Sentinel outputs a *decision* — allow, challenge,
> review, or block — chosen by which mistake costs the merchant less money, with a
> calibrated probability and an auditable reason.

**Strictly defense-only.** Nothing in this repo may generate, simulate for export, or
assist abuse. The synthetic data generator exists solely to create a labelled test set
and never leaves the repo.

---

## 2. The five hard rules

These are non-negotiable. Violating any one of them invalidates the submission.

### RULE 1 — Temporal split. Never random.
Train on `2025-01-01` → `2025-03-31`. Test on `2025-04-01` → `2025-04-30`.
`sklearn.model_selection.train_test_split` is **banned** in this repo. If you catch
yourself importing it, stop.

### RULE 2 — No target leakage. Every feature is point-in-time.
A feature computed for an order placed at time `T` may only use data with
`event_ts < T`. Lifetime aggregates that sweep in post-`T` returns are leakage even
though they look innocent. Every feature function takes an `as_of` timestamp and must
pass `tests/test_leakage.py`.

### RULE 3 — Metrics come only from `scripts/evaluate.py`.
That file is deliberately short, boring and hand-verified. Do not make it clever, do not
add abstractions to it, do not let it import from `src/model`. Never quote a number in
the README, the deck or a Jira comment that did not come out of `reports/metrics.json`.
No estimated, illustrative or remembered numbers. Ever.

### RULE 4 — The LLM explains. It never decides.
Claude generates case narratives and customer messages. The action (ALLOW / CHALLENGE /
REVIEW / BLOCK) is always computed by `src/decision/policy.py` from the calibrated
probability and the cost matrix. No LLM output is ever parsed into a money decision.

### RULE 5 — Scope is frozen. Simpler beats fancier.
The model is **LightGBM**. Not a graph neural network, not a transformer, not an
ensemble of six things. The graph is **networkx**, not Neo4j. The store is **DuckDB**,
not Postgres. If you think something needs upgrading, write it in `docs/FUTURE.md` and
move on.

---

## 3. Definition of done for any task

A task is not complete until all five hold:

1. Code runs from a clean clone via the documented `make` target.
2. Tests pass: `make test`.
3. If it touches features or the model, `make eval` runs and `reports/metrics.json` is
   regenerated and committed.
4. No new dependency was added without adding it to `requirements.txt` with a pin.
5. Any number you report is copied from a generated artifact, not typed from memory.

---

## 4. Working agreement with the human

- Work **one Jira task at a time**. Read the task, restate the acceptance criteria in
  your own words, get a "go", then implement.
- **Never** start work on a task that isn't the one requested, even if you spot a bug.
  Note the bug, finish the task, then raise it.
- If a task's acceptance criteria are ambiguous, ask **before** writing code. A wrong
  guess costs more than a question.
- When you finish, post a comment on the Jira issue with: what changed, files touched,
  test result, and the metric delta if any.

## 5. Honesty rules

- If a number got worse, say it got worse. Regressions are information, not failure.
- If you did not run something, do not describe its output.
- If you are unsure whether a feature leaks, assume it does and write the test.
- `docs/LIMITATIONS.md` is a first-class deliverable. Add to it whenever you find a
  weakness — that file is what the judges will respect most.

---

## 6. Repo map

```
config/costs.yaml        cost + capacity parameters (single source of truth)
config/config.yaml       seeds, paths, split dates
src/data/                synthetic data generator + DuckDB schema
src/features/            point-in-time feature functions
src/graph/               address normalisation, entity resolution, ring detection
src/model/               LightGBM training + calibration
src/decision/            cost matrix, expected-cost policy, review budget allocator
src/llm/                 Claude client, narratives, drafts, investigator agent
src/api/                 FastAPI read + score endpoints
scripts/evaluate.py      THE evaluation harness — keep it dumb
tests/                   pytest, incl. test_leakage.py
reports/                 generated metrics + figures (committed)
docs/                    LIMITATIONS.md, FUTURE.md, DEMO.md
frontend/                Vite + React + Tailwind + shadcn/ui
```

## 7. Commands

```
make setup      create venv, install pinned deps
make data       regenerate synthetic dataset into data/sentinel.duckdb
make train      train + calibrate, write artifacts/
make eval       run scripts/evaluate.py, write reports/metrics.json
make test       pytest
make api        run FastAPI on :8000
make snapshot   export reports/snapshot.json for the offline demo fallback
```

## 8. Non-goals (do not build these)

Real payment integration · user auth · multi-tenancy · Docker/K8s · a database
migration system · real-time streaming · model retraining pipelines · anything
offense-capable.
