"""proxyhat_driver — convenience over proxyhat_chrome_options.

We monkeypatch ``webdriver.Chrome`` with a recorder so no real browser or
chromedriver is needed; the test only checks that the configured options and any
extra kwargs are forwarded.
"""

import selenium.webdriver

from selenium_proxyhat import proxyhat_driver


def test_forwards_options_and_kwargs(monkeypatch):
    captured = {}

    class FakeChrome:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(selenium.webdriver, "Chrome", FakeChrome)

    driver = proxyhat_driver(username="ph-1", password="pw", country="us", keep_alive=False)
    assert isinstance(driver, FakeChrome)

    options = captured["options"]
    assert "--proxy-server=gate.proxyhat.com:8080" in options.arguments
    assert len(options.extensions) == 1
    # Extra webdriver.Chrome kwargs pass through untouched.
    assert captured["keep_alive"] is False
