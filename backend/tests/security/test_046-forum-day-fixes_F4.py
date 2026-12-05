import asyncio
import time

import httpx

from app.main import app


def test_admin_login_is_not_held_up_by_a_wrong_admin_password_flood():
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://api.test") as c:
            t0 = time.monotonic()
            await c.post("/api/staff/login", json={"role": "admin", "secret": "wrong"})
            baseline = time.monotonic() - t0
            flood = [asyncio.create_task(c.post("/api/staff/login", json={"role": "admin", "secret": f"bad{i}"})) for i in range(150)]
            await asyncio.sleep(0.3)
            t1 = time.monotonic()
            await c.post("/api/staff/login", json={"role": "admin", "secret": "wrong"})
            during = time.monotonic() - t1
            await asyncio.gather(*flood)
            return baseline, during

    baseline, during = asyncio.run(run())
    assert during < max(2.0, baseline * 10), f"login took {during:.2f}s during flood vs {baseline:.3f}s"
