"""Fixture: clean code with no perf issues."""
import re

PATTERN = re.compile(r"ERROR:\s+(.*)")

def process_lines(lines):
    return [m.group(1) for line in lines if (m := PATTERN.search(line))]

def get_users(session, limit=50):
    return session.query(User).limit(limit).all()

async def async_fetch(client, url):
    resp = await client.get(url)
    return resp.json()
