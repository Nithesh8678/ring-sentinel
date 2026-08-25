# BACKLOG.md — Phased Plan

Mirrors the Jira board. Work top to bottom. **Do not skip ahead** — P2 before P3 is the
whole point (harness before model).

Legend: `[ ]` todo · `[~]` in progress · `[x]` done
Suggested time budget assumes a 36-hour hackathon; scale to yours.

---

## P0 — Foundation  *(~2h)*

- [ ] **P0.1** Repo scaffold, venv, pinned `requirements.txt`, `Makefile` targets
      *AC: `make setup` works from a clean clone on Python 3.11.*
- [ ] **P0.2** Commit `CLAUDE.md` + `SPEC.md` as the source of truth
      *AC: both present; README links to them.*
- [ ] **P0.3** DuckDB schema DDL exactly per SPEC §1.1 + connect/load helpers
      *AC: `python -m src.data.schema --init` creates all 7 tables.*
- [ ] **P0.4** Config loader for `config/config.yaml` + `config/costs.yaml`
      *AC: no magic numbers anywhere else in the codebase; seed is read from config.*
- [ ] **P0.5** pytest harness + `make test` green on an empty suite

## P1 — Synthetic data generator  *(~4h)*

- [ ] **P1.1** Customer / device / address population with messy Indian addresses (SPEC §1.3)
      *AC: `address_cluster_id` ground truth stored; ≥5 corruption types applied.*
- [ ] **P1.2** Legit order behaviour: seasonality, category mix, payment mix, legit returns
      *AC: overall legit return rate lands within ±1pp of 11%.*
- [ ] **P1.3** Abuse ring generator per SPEC §1.2
      *AC: each ring uses a random subset of signatures, never all of them.*
- [ ] **P1.4** Order event lifecycle + returns/refunds + **delayed** `label_confirmed_ts`
      *AC: every label confirmed 30–45 days after `order_ts`.*
- [ ] **P1.5** Label noise injection (2% symmetric) + `rings_truth` registry
- [ ] **P1.6** `make data` end to end + validation report
      *AC: prints row counts, abuse rate, ring count, return rates; reruns identical with the same seed.*

## P2 — Evaluation harness  *(~3h)*  ⚠️ **Build this BEFORE the model**

- [ ] **P2.1** Temporal split module with hard assertions
      *AC: raises if any train row has `order_ts >= cutoff` or `label_confirmed_ts >= cutoff`.*
- [ ] **P2.2** Ranking + threshold metrics (PR-AUC, ROC-AUC, precision, recall, confusion)
- [ ] **P2.3** Calibration metrics: Brier, ECE, reliability bins
- [ ] **P2.4** Money metrics: net ₹ saved, FP cost, precision@budget, three baselines
- [ ] **P2.5** `scripts/evaluate.py` CLI → `reports/metrics.json` per SPEC §4
      *AC: runs against a random-scores dummy model and produces a valid file.*

## P3 — Features & baseline model  *(~5h)*

- [ ] **P3.1** Point-in-time feature store contract — every function takes `as_of`
- [ ] **P3.2** Customer & order behavioural features (history counts, value stats, category mix)
- [ ] **P3.3** Velocity / recency features over 1d, 7d, 30d as-of windows
- [ ] **P3.4** `tests/test_leakage.py` — for a sample of orders, assert no feature value
      changes when all post-`order_ts` events are deleted
      *AC: this test is the most important test in the repo; it must genuinely fail on a
      deliberately leaky feature.*
- [ ] **P3.5** LightGBM training script + saved booster
- [ ] **P3.6** First honest metrics committed to `reports/`
      *AC: PR-AUC recorded even if it's mediocre. Do not tune to the test set.*

## P4 — Entity resolution & ring detection  *(~5h)*

- [ ] **P4.1** `graph/address.py` normaliser + cluster key
      *AC: cluster accuracy vs `address_cluster_id` reported.*
- [ ] **P4.2** Blocking + fuzzy match scoring across phone, device, address, VPA stem, BIN
- [ ] **P4.3** Identity graph build (networkx), typed weighted edges
- [ ] **P4.4** Community detection → ring candidates + ring risk score
- [ ] **P4.5** Ring-derived features fed back into the model, **as-of safe**
      *AC: `test_leakage.py` still passes after this — a ring edge formed after `order_ts`
      must not be visible.*
- [ ] **P4.6** Ring eval vs `rings_truth`: member precision / recall

## P5 — Calibration & decision engine  *(~4h)*

- [ ] **P5.1** Isotonic calibration fitted on the March calibration slice only
      *AC: ECE improves vs uncalibrated; both numbers recorded.*
- [ ] **P5.2** Cost matrix loader + expected-cost calculator per SPEC §3.1
- [ ] **P5.3** Action policy + review-budget allocator ranked by **cost gap**
- [ ] **P5.4** SHAP reason extraction, top-5 contributions per decision
- [ ] **P5.5** Batch decision run → `decisions.parquet` + append-only audit log
      *AC: every row records inputs, p, all four expected costs, action, and reason.*

## P6 — API  *(~2h)*

- [ ] **P6.1** FastAPI skeleton, config, `/health`, CORS
- [ ] **P6.2** Read endpoints: `/queue`, `/case/{id}`, `/graph/{ring_id}`, `/metrics`
- [ ] **P6.3** `POST /whatif` (recompute under new cost params) and `POST /score`
- [ ] **P6.4** `make snapshot` → static `reports/snapshot.json`
      *AC: frontend runs fully from the snapshot with the API down. Demo insurance.*

## P7 — Frontend  *(~6h)*

- [ ] **P7.1** Vite + React + Tailwind + shadcn/ui scaffold, design tokens, layout shell
- [ ] **P7.2** Review queue screen — top-N by ₹ at risk, action chips
- [ ] **P7.3** Case detail — decision, the four expected costs side by side, SHAP reasons,
      LLM narrative
- [ ] **P7.4** Ring graph view (react-force-graph) — nodes light up into a cluster
- [ ] **P7.5** **Cost control panel** — live sliders for LTV, capacity, block cost;
      decisions and ₹ saved recompute instantly
      *AC: this is the single most memorable screen. Budget real time for it.*
- [ ] **P7.6** Metrics + model card screen — reliability diagram, PR curve, exception list

## P8 — LLM layer  *(~3h)*

- [ ] **P8.1** Claude client wrapper: retries, timeout, token/cost logging
- [ ] **P8.2** Case narrative from SHAP + graph facts
      *AC: prompt forbids inventing facts not in the payload; spot-check 10 outputs.*
- [ ] **P8.3** Customer message drafting for challenge / appeal, English + Hinglish toggle
- [ ] **P8.4** Investigator agent: DuckDB + graph tools, hard turn limit, read-only

## P9 — Hardening & demo  *(~4h)*

- [ ] **P9.1** Appeal path end to end — a wrongly flagged customer verifies and is cleared
      *AC: this is the graceful-failure story the track explicitly asks for.*
- [ ] **P9.2** `docs/LIMITATIONS.md` + model card screen content
- [ ] **P9.3** README with methodology and a real "what we got wrong" section
- [ ] **P9.4** Reproducibility: `make setup && make data && make train && make eval` from clean clone
- [ ] **P9.5** `docs/DEMO.md` — 5-minute script + replay mode + offline fallback rehearsed
- [ ] **P9.6** Freeze metrics, tag the commit, assemble the submission package

---

## Cut list (drop in this order if time runs short)

1. P8.4 investigator agent
2. P8.3 Hinglish drafting
3. P7.4 ring graph view *(painful to lose — it's the visual hook; cut P7.6 first if possible)*
4. P4.6 ring eval
5. P6.3 `/score`

**Never cut:** P2 (harness), P3.4 (leakage test), P5 (decision engine), P9.2/P9.3
(limitations + README). Those four are the submission.
