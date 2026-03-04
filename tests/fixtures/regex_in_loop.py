"""Fixture: regex compilation in loop."""
import re

def process_lines(lines):
    results = []
    for line in lines:
        match = re.search(r"ERROR:\s+(.*)", line)
        if match:
            results.append(match.group(1))
    return results
