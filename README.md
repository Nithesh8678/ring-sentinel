# Sentinel — cost-sensitive abuse-ring detection

Razorpay Hackathon · Track 02 — AI Risk Manager · **defense-only**

> Most systems output a fraud score. Sentinel outputs a *decision* — allow, challenge,
> review, or block — chosen by which mistake costs the merchant less money, with a
> calibrated probability and an auditable reason.

**Status: scaffolding. No results yet.** Numbers appear here only when they come out of
`reports/metrics.json`.

- [`CLAUDE.md`](CLAUDE.md) — project constitution, hard rules
- [`SPEC.md`](SPEC.md) — data schema, cost model, metrics contract
- [`BACKLOG.md`](BACKLOG.md) — phased plan
- [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md) — what this gets wrong

## Quickstart
```bash
make setup && make data && make train && make eval
```

## Sections to write at P9.3
Problem · Data & generative process · Method · Results vs baselines · Calibration ·
Cost model · What we got wrong · Reproducibility
