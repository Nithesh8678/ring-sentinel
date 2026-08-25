# SPEC.md — Technical Specification

This is the contract. Code conforms to this document; if the code needs to differ,
change this document first, in its own commit.

---

## 1. Dataset

Synthetic, seeded, reproducible. Span: **2025-01-01 → 2025-04-30** (120 days).

Target scale: ~8,000 customers · ~45,000 orders · ~180 abuse rings.

### 1.1 Tables (DuckDB — `data/sentinel.duckdb`)

**`customers`**
| column | type | notes |
|---|---|---|
| customer_id | VARCHAR PK | `CUST_000123` |
| signup_ts | TIMESTAMP | |
| phone | VARCHAR | 10-digit, synthetic |
| email | VARCHAR | |
| primary_address_raw | VARCHAR | deliberately messy, see §1.3 |
| city | VARCHAR | |
| pincode | VARCHAR | |

**`devices`**
| column | type | notes |
|---|---|---|
| device_id | VARCHAR PK | |
| os | VARCHAR | android / ios / windows |
| screen_res | VARCHAR | |
| tz_offset | INTEGER | |

**`orders`**
| column | type | notes |
|---|---|---|
| order_id | VARCHAR PK | |
| customer_id | VARCHAR FK | |
| device_id | VARCHAR FK | |
| order_ts | TIMESTAMP | |
| ship_address_raw | VARCHAR | |
| pincode | VARCHAR | |
| payment_method | VARCHAR | COD / UPI / CARD / NETBANKING |
| vpa_handle | VARCHAR | nullable, e.g. `xxxx@okhdfcbank` |
| card_bin | VARCHAR | nullable, 6 digits |
| order_value_inr | DOUBLE | |
| item_count | INTEGER | |
| category | VARCHAR | apparel / electronics / beauty / home |
| promo_code | VARCHAR | nullable |
| promo_discount_inr | DOUBLE | |

**`order_events`** — the lifecycle, one row per event
| column | type | notes |
|---|---|---|
| order_id | VARCHAR FK | |
| event_type | VARCHAR | placed / shipped / delivered / rto / return_requested / return_received / refunded |
| event_ts | TIMESTAMP | |

**`returns`**
| column | type | notes |
|---|---|---|
| return_id | VARCHAR PK | |
| order_id | VARCHAR FK | |
| request_ts | TIMESTAMP | |
| reason_code | VARCHAR | damaged / wrong_item / size_issue / not_as_described / changed_mind |
| resolution_ts | TIMESTAMP | nullable |
| resolved_as | VARCHAR | accepted / rejected / pending |
| refund_inr | DOUBLE | |

**`labels`** — ground truth, **delayed**
| column | type | notes |
|---|---|---|
| order_id | VARCHAR PK | |
| is_abuse | INTEGER | 0/1 |
| ring_id | VARCHAR | nullable — null for lone-wolf abuse |
| label_confirmed_ts | TIMESTAMP | **30–45 days after order_ts**. A label is only usable in training if `label_confirmed_ts < train_cutoff`. |

**`rings_truth`** — ring registry for evaluating ring detection
| ring_id | member_customer_ids | formed_ts | shared_device_ids | address_cluster_id |

### 1.2 Generative process (document this honestly in the README)

- Base abuse rate: **3.2%** of orders.
- **~65%** of abuse is ring-driven; **35%** is lone-wolf. Rings are the interesting part;
  lone wolves exist so the graph isn't a magic solution.
- Ring size: 3–15 members, drawn from a truncated power law.
- Ring signatures (each ring uses a *subset*, never all — this is what makes it hard):
  - 1–3 shared `device_id`s across members
  - address cluster: same building, written 4–7 different ways
  - VPA handles sharing a stem (`ravi.k1@`, `ravi.k2@`)
  - card BIN overlap
  - accounts created within a 3–20 day window
- Ring behaviour: return rate 45–80%, skew to electronics/apparel, COD preference,
  reorder within 7 days of refund, `reason_code` skew to `damaged`/`not_as_described`.
- **Legit customers also return things.** Baseline legit return rate 11%, and ~4% of
  legit customers are high-returners (>40%) who are genuinely good customers. These are
  the false positives that cost real money.
- Seasonality: order volume +40% in a 10-day festive window; abuse +70% in that window.
- **Label noise: 2%** symmetric flips, applied after generation and *not* corrected in
  evaluation. Report this in the model card.

### 1.3 Address messiness (Indian-specific — this is a differentiator)

Every stored address is a corruption of a canonical address. Corruptions applied
randomly: `No.` / `No ` / `#` / bare number · `Street`/`St`/`St.`/`Steet` ·
`Cross`/`Crs` · case flips · missing/extra commas · pincode omitted or wrong by one
digit · Tamil/Hindi transliteration variants of locality names · floor/flat written as
`2B` vs `Flat 2-B` vs `II-B`.

`src/graph/address.py` must recover the canonical cluster. Report normalisation accuracy
against `address_cluster_id` as its own metric.

---

## 2. Splits

| slice | dates | use |
|---|---|---|
| train | 2025-01-01 → 2025-02-28 | model fitting |
| calibration | 2025-03-01 → 2025-03-31 | isotonic calibration only |
| **test (held out)** | 2025-04-01 → 2025-04-30 | touched **once**, at the end, by `evaluate.py` |

Training rows must additionally satisfy `label_confirmed_ts < 2025-03-01` — you cannot
train on labels that had not been confirmed yet. This shrinks the training set and that
is correct.

---

## 3. Cost model (`config/costs.yaml`)

Defaults, all overridable live from the frontend panel:

```yaml
avg_customer_ltv_inr: 8900
analyst_review_cost_inr: 45
analyst_daily_capacity: 50
challenge_abandon_prob_legit: 0.09     # good customers who drop off when challenged
challenge_deter_prob_abuse: 0.72       # abusers who give up when challenged
block_appeal_recovery_prob: 0.40       # legit blocked customers won back via appeal
forward_shipping_inr: 70
reverse_shipping_inr: 90
restock_loss_rate: 0.55                # fraction of item value unrecoverable on abuse return
```

### 3.1 Expected cost of each action

Let `p` = calibrated P(abuse), `v` = order_value_inr, `L` = LTV.

```
loss_if_abuse_allowed = v * restock_loss_rate + forward_shipping + reverse_shipping

ALLOW     = p * loss_if_abuse_allowed
CHALLENGE = p * (1 - challenge_deter_prob_abuse) * loss_if_abuse_allowed
          + (1 - p) * challenge_abandon_prob_legit * L
REVIEW    = analyst_review_cost + (assume analyst is correct) 0
          # REVIEW also consumes one unit of scarce daily capacity
BLOCK     = (1 - p) * L * (1 - block_appeal_recovery_prob)
```

Chosen action = `argmin`. REVIEW is only available while daily capacity remains, and
capacity is allocated to the orders with the **largest cost gap between the best and
second-best action** — i.e. where a human changes the outcome most, not simply where
`p` is highest. Say this out loud in the demo; it is the sharpest idea in the project.

---

## 4. Metrics contract (`reports/metrics.json`)

`evaluate.py` must emit exactly these keys. Nothing else may compute them.

```json
{
  "run_id": "...", "git_sha": "...", "generated_at": "...",
  "split": {"train": [...], "calib": [...], "test": [...]},
  "n_test_orders": 0, "n_test_abuse": 0,
  "ranking":    {"pr_auc": 0.0, "roc_auc": 0.0},
  "threshold":  {"value": 0.0, "precision": 0.0, "recall": 0.0,
                 "tp": 0, "fp": 0, "tn": 0, "fn": 0},
  "budget":     {"capacity_per_day": 50, "precision_at_budget": 0.0,
                 "recall_at_budget": 0.0, "inr_at_risk_surfaced": 0.0},
  "calibration":{"brier": 0.0, "ece": 0.0, "bins": []},
  "money":      {"net_inr_saved": 0.0,
                 "vs_baseline_do_nothing": 0.0,
                 "vs_baseline_block_over_0.5": 0.0,
                 "false_positive_cost_inr": 0.0,
                 "false_positive_count": 0},
  "rings":      {"n_truth": 0, "n_detected": 0,
                 "member_precision": 0.0, "member_recall": 0.0,
                 "address_cluster_accuracy": 0.0},
  "exceptions": [{"order_id": "...", "reason": "..."}]
}
```

**Baselines are mandatory.** A number with nothing to compare it to proves nothing.
Report against (a) do nothing, (b) block everything over 0.5, (c) a rules baseline
(`return_rate > 0.5 AND payment_method = 'COD'`).

---

## 5. Module contracts

| module | input | output |
|---|---|---|
| `data/generate.py` | seed, config | populated DuckDB |
| `features/build.py` | order rows + `as_of` ts | feature frame, no future data |
| `graph/address.py` | raw address str | normalised str + cluster key |
| `graph/resolve.py` | orders/customers/devices | identity graph (networkx) |
| `graph/rings.py` | identity graph | ring_id → members, ring score |
| `model/train.py` | train frame | LightGBM booster + isotonic calibrator |
| `decision/policy.py` | calibrated p, order value, costs | action + expected costs + gap |
| `llm/narrative.py` | SHAP + graph facts + decision | plain-English case file |
| `api/main.py` | — | FastAPI JSON |

## 6. API surface

```
GET  /health
GET  /queue?date=&capacity=          → today's review queue, ranked by cost gap
GET  /case/{order_id}                → decision, cost math, SHAP reasons, narrative
GET  /graph/{ring_id}                → nodes + edges for the force graph
GET  /metrics                        → reports/metrics.json passthrough
POST /whatif                         → recompute decisions under new cost params
POST /score                          → score a single synthetic order
```
