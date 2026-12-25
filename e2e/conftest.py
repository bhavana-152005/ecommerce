"""Starts the shop on a spare port with an empty database, and drives it with Selenium WebDriver.

Set SITE_URL to test a site that is already running (only the smoke tests are safe there).
"""
import os
import secrets
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from selenium import webdriver

ROOT = Path(__file__).parent.parent
ADMIN_PASSWORD = secrets.token_urlsafe(16)


@pytest.fixture(scope="session")
def site(tmp_path_factory):
    if os.getenv("SITE_URL"):
        yield os.environ["SITE_URL"].rstrip("/")
        return
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{(tmp_path_factory.mktemp('db') / 'e2e.db').as_posix()}", "ADMIN_PASSWORD": ADMIN_PASSWORD}
    for name in ("GEMINI_API_KEY", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "BREVO_API_KEY"):
        env.pop(name, None)  # the same answers every time, and nothing leaves this computer
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port), "--log-level", "warning"], cwd=ROOT, env=env)
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(url + "/api/health", timeout=2)
                break
            except OSError:
                time.sleep(.2)
        yield url
    finally:
        server.terminate()
        server.wait(10)


@pytest.fixture(scope="session")
def chrome():
    options = webdriver.ChromeOptions()
    for flag in ("--headless=new", "--window-size=1366,900", "--force-prefers-reduced-motion", "--mute-audio", "--no-first-run"):
        options.add_argument(flag)
    if os.getenv("CI"):
        options.add_argument("--no-sandbox")
    driver = webdriver.Chrome(options=options)
    yield driver
    driver.quit()


@pytest.fixture
def browser(chrome, site):
    """A clean visitor for every test: no cookies and nothing saved."""
    chrome.set_window_size(1366, 900)
    chrome.get(site + "/privacy")
    chrome.execute_cdp_cmd("Network.clearBrowserCookies", {})
    chrome.execute_script("localStorage.clear(); sessionStorage.clear()")
    yield chrome
