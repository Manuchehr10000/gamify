# Security review: 054-id-sign-in
<!-- Written by the Ship kit (review-write, review-skip, review-waive). Don't edit it by hand. -->
Contract: 054-id-sign-in
Stamp: dae22a9976703dec
Scope: reviewed
Spend: standard (reviewer opus, checker sonnet)
Date: 2026-12-09

## Findings

### F1 · minor · fixed
What: GET /b/{code}?via=r had no rate limit or lockout on wrong 8-character ID guesses (200 in a row all answered, no 429). Rerun: repeated wrong guesses are now throttled.
Where: backend/app/routers/badge.py:35 (open_badge), backend/app/guests.py:26 (BLANK_LENGTH = 8)
Proof: backend/tests/security/test_054-id-sign-in_F1.py::test_repeated_wrong_id_guesses_get_throttled
