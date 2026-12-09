# Security review: 053-points-only
<!-- Written by the Ship kit (review-write, review-skip, review-waive). Don't edit it by hand. -->
Contract: 053-points-only
Stamp: c417f6e08581e99a
Scope: reviewed
Spend: standard (reviewer opus, checker sonnet)
Date: 2026-12-09

## Findings

### F1 · major · fixed
What: With «Coins and market» off, POST /api/market/{prize_id}/buy used to return 200 and create a Redemption. The proof now sets coins_market to 0 itself (UPDATE via SessionLocal after load(), then settings.forget_version()), because conftest clean() sets it to 1. Rerun on the current code: the buy is refused (409 market_off, from the new check at market.py:90) and the guest's points are unchanged, so the test passes. My earlier failing run had the switch on, so it did not show the hole. I did not rerun the new test against the old code, so I haven't shown that it fails without the check.
Where: backend/app/routers/market.py:90
Proof: backend/tests/security/test_053-points-only_F1.py::test_buy_is_refused_when_coins_and_market_is_off
