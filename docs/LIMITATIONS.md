# Limitations

Living document. Add to it the moment you find a weakness — do not wait until the end.
This file is a deliverable, not an afterthought.

## Data
- All data is synthetic. Real abuse rings adapt; this generator does not.
- The generator and the detector were written by the same person, so the detector may be
  fitting the generator's assumptions rather than abuse itself. **State this plainly.**
- 2% label noise is injected and never corrected.
- Address corruption covers a fixed set of patterns; real Indian addresses are worse.

## Model
- (fill in after P3.6)

## Decision engine
- Assumes analysts are always correct on REVIEW. They are not.
- LTV is a single global constant; in reality it varies enormously by segment.
- Cost parameters are guesses. The whole money figure moves with them — which is exactly
  why the panel lets a judge change them live.

## Where this would break in production
- (fill in during P9.2)
