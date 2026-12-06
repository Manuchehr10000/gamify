# Contract: Fast market rush
Status: building
Lesson: test backend/tests/test_fast_market_rush.py
Base: ecaac2a813
Approved: 2026-12-06 by Manu
Repo: gamify
Depends on: Room for 100 guests
Tracker: https://app.notion.com/p/42ec62b4be6081aeb3c8c6c6eaf3e75b
Claim: d43776f3

Fixes: when the market opens for 100 guests, a buy takes 5.6 s median and 21 s for the slowest 5%, and a feed can wait 20 s meanwhile: every buy holds the prize's lock for its whole run (about 20 trips to Neon), and sold-out buyers wait in the same line
Owner's words: «Yes, spec it» — after the 049 rerun on 2026-12-06

## What users see

- When 100 guests rush the market at once, each buy answers within a few seconds, success or «sold out».
- The rest of the app stays quick during the rush.

## What's built

- A buy checks the guest's own conditions and writes the purchase first, and takes the prize's lock only for the final stock count and the commit.
- A prize already sold out answers «sold out» without waiting for the lock.

## What's out

- A stock counter column or any table change.
- Changes to prices, limits or what a purchase gives.
- The buy resend after a dropped request (F2).

## How to check it

- When I rerun the 100-guest test on dev, then buys in the market rush answer within 5 s for the slowest 5%.
- When I rerun it, then no other request in the market rush takes over 5 s.
- When the rerun ends, then no prize is sold over its stock, the purchases each guest saw match Neon, and the ledger checks are clean.

## Size

Screens: 0

Endpoints: 0

Tables: 0
