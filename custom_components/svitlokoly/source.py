import asyncio
from datetime import datetime, timezone
import aiohttp
from .regions import REGIONS
from .schedule import KYIV, parse


async def fetch(session, region, group=None):
    now = datetime.now(timezone.utc)
    best = {}
    reached = False
    for path in REGIONS[region][1]:
        try:
            async with asyncio.timeout(10):
                async with session.get("https://raw.githubusercontent.com/" + path) as response:
                    response.raise_for_status()
                    obj = await response.json(content_type=None)
            rows = parse(obj, now)
            reached = True
            if group and group not in rows:
                continue
            if rows:
                if now.astimezone(KYIV).date() in (rows[group] if group else set().union(*rows.values())):
                    return rows, now
                best = rows
        except (TimeoutError, aiohttp.ClientError, LookupError, TypeError, AttributeError, ValueError, OverflowError, OSError):
            continue
    if not reached:
        raise ConnectionError("Schedule sources unavailable")
    return best, now
