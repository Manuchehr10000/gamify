# Security review: 046-forum-day-fixes-load-bursts-stage-safety-bad-inp
<!-- Written by the Ship kit (review-write, review-skip, review-waive). Don't edit it by hand. -->
Contract: 046-forum-day-fixes-load-bursts-stage-safety-bad-inp
Stamp: 49a88b51a524cb8a
Scope: reviewed
Spend: standard (reviewer opus, checker sonnet)
Date: 2026-12-05

## Findings

### F1 · minor · fixed
What: The new 10-slot database gate has no timeout and is taken before sign-in, so a flood of wrong staff passwords could hold every slot and stall guests. Rechecked: the proof passes.
Where: backend/app/db.py:32
Proof: backend/tests/security/test_046-forum-day-fixes_F1.py::test_guest_feed_is_not_held_up_by_a_wrong_password_flood

### F2 · minor · not reproduced
What: The global id check crashed with a 500 on unusual digit characters or very long ids — not reproduced: ids_in_range (backend/app/main.py:30-38) matches ASCII digits only and compares by length before int().
Where: backend/app/main.py:30
Proof: 

### F3 · minor · fixed
What: All staff and moderator logins shared 3 worker threads, so a stream of wrong PINs could block admin login. Each role has its own login pool and the proof passes.
Where: backend/app/auth.py:34
Proof: backend/tests/security/test_046-forum-day-fixes_F3.py::test_admin_login_is_not_held_up_by_a_wrong_pin_flood

### F4 · minor · fixed
What: A flood of wrong admin passwords from one address could lock out the real admin. Logins in flight are now capped per client address and the proof passes. A flood spread over many addresses is still open, see F5.
Where: backend/app/auth.py:35
Proof: backend/tests/security/test_046-forum-day-fixes_F4.py::test_admin_login_is_not_held_up_by_a_wrong_admin_password_flood

### F5 · minor · waived
What: Each role's login uses two threads with an unbounded waiting line, and the cap of 5 counts per IP address. A flood of wrong passwords from many addresses still delays the real admin's login. Waived by the owner (2026-12-05, Manu). The proof test still fails as expected and is marked xfail (strict) with the waiver reason, so the suite stays green.
Where: backend/app/auth.py:60 and backend/app/auth.py:71-88
Proof: backend/tests/security/test_046-forum-day-fixes_F5.py::test_admin_login_is_not_held_up_by_a_wrong_password_flood_from_many_addresses
Waiver: 2026-12-05, Manu: first logins happen at setup, before the event; known phones skip the flood
