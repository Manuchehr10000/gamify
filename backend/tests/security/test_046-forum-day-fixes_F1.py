import asyncio
import time

import httpx

from app.main import app


def test_guest_feed_is_not_held_up_by_a_wrong_password_flood():
    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://api.test") as c:
            t0 = time.monotonic()
            r = await c.get("/api/feed")
            baseline = time.monotonic() - t0

            async def wrong(i):
                return await c.post("/api/moderator/login", json={"secret": f"bad{i}"})

            flood = [asyncio.create_task(wrong(i)) for i in range(40)]
            await asyncio.sleep(0.3)
            t1 = time.monotonic()
            r2 = await c.get("/api/feed")
            during = time.monotonic() - t1
            await asyncio.gather(*flood)
            return baseline, during, r.status_code, r2.status_code

    baseline, during, _, _ = asyncio.run(run())
    # Safe behaviour: a guest's read is not queued behind the login flood
    assert during < max(1.0, baseline * 20), f"feed took {during:.2f}s during flood vs {baseline:.3f}s"
