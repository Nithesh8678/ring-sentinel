"""
The most important test in this repository.

The idea: take a sample of orders. For each one, compute its features twice —
  (a) against the full database
  (b) against a database with every event at or after `order_ts` deleted
If any feature value differs, that feature is reading the future. That is leakage, and
it silently inflates every metric downstream.

This test must genuinely fail on a leaky feature. Before trusting it, verify that by
temporarily adding a feature like `customer_lifetime_return_count` computed with no
`as_of` filter, and confirming this test goes red. A test that has never failed proves
nothing.

Implement in P3.4. Re-run after P4.5 — ring edges formed after `order_ts` are the most
likely place leakage sneaks back in.
"""

import pytest

SAMPLE_SIZE = 200


@pytest.mark.skip(reason="implement in P3.4")
def test_no_feature_reads_the_future():
    """
    for order in sample(SAMPLE_SIZE):
        full   = build_features(order_id, as_of=order.order_ts, db=full_db)
        masked = build_features(order_id, as_of=order.order_ts, db=truncate(full_db, order.order_ts))
        assert full.equals(masked), f"leaky features: {diff(full, masked)}"
    """
    raise NotImplementedError


@pytest.mark.skip(reason="implement in P3.4")
def test_leakage_detector_actually_catches_a_leak():
    """
    Deliberately construct a leaky feature and assert the check above flags it.
    Guards against the test silently passing because it compares nothing.
    """
    raise NotImplementedError


@pytest.mark.skip(reason="implement in P2.1")
def test_train_split_excludes_unconfirmed_labels():
    """
    No training row may have label_confirmed_ts >= train cutoff. In the real world you
    would not have known the label yet. This shrinks the training set — that is correct,
    not a bug to work around.
    """
    raise NotImplementedError


@pytest.mark.skip(reason="implement in P2.1")
def test_no_random_split_anywhere():
    """
    Grep the source tree for `train_test_split`. Fail if found. Banned by CLAUDE.md RULE 1.
    """
    raise NotImplementedError
