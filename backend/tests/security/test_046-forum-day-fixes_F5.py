import asyncio
import time

import httpx
import pytest

from app.main import app


# Waived by Manu (contracts/reviews/046-…): "first logins happen at setup, before the event; known phones skip the
# flood". A phone with no device key still waits; strict, so this goes red if that ever changes
@pytest.mark.xfail(strict=True, reason="F5 waived: a first login still waits behind a flood from many addresses")
def test_admin_login_is_not_held_up_by_a_wrong_password_flood_from_many_addresses():
    async def post(c, secret, n):
        return await c.post("/api/staff/login", json={"role": "admin", "secret": secret},
                            headers={"CF-Connecting-IP": f"2001:db8::{n}"})

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://api.test") as c:
            t0 = time.monotonic()
            await post(c, "wrong", 9999)
            baseline = time.monotonic() - t0
            flood = [asyncio.create_task(post(c, f"bad{i}", i)) for i in range(200)]
            await asyncio.sleep(0.3)
            t1 = time.monotonic()
            await post(c, "wrong", 9998)
            during = time.monotonic() - t1
            await asyncio.gather(*flood)
            return baseline, during

    baseline, during = asyncio.run(run())
    assert during < max(2.0, baseline * 10), f"login took {during:.2f}s during flood vs {baseline:.3f}s"
