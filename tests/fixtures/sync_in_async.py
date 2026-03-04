"""Fixture: sync I/O in async functions."""
import time
import requests

async def fetch_data(url):
    response = requests.get(url)
    return response.json()

async def slow_handler():
    time.sleep(5)
    data = open("config.json").read()
    return data
