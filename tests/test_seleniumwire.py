"""proxyhat_seleniumwire_options — the optional selenium-wire path.

Only the returned dict shape is asserted; selenium-wire itself is never imported
or installed. Credentials live in the upstream-proxy URL.
"""

from urllib.parse import urlsplit

from selenium_proxyhat import proxyhat_seleniumwire_options


def test_dict_shape_http():
    opts = proxyhat_seleniumwire_options(username="ph-1", password="pw", country="us")
    proxy = opts["proxy"]
    assert set(proxy) == {"http", "https", "no_proxy"}
    # Same URL for http and https keeps the session on one residential IP.
    assert proxy["http"] == proxy["https"]
    assert proxy["no_proxy"] == "localhost,127.0.0.1"

    parts = urlsplit(proxy["http"])
    assert parts.scheme == "http"
    assert parts.hostname == "gate.proxyhat.com"
    assert parts.port == 8080
    assert parts.username.startswith("ph-1-country-us")
    assert parts.password == "pw"


def test_default_sticky_pins_session():
    opts = proxyhat_seleniumwire_options(username="ph-1", password="pw")
    user = urlsplit(opts["proxy"]["http"]).username
    assert "-sid-" in user
    assert "-ttl-30m" in user


def test_sticky_false_rotates():
    opts = proxyhat_seleniumwire_options(username="ph-1", password="pw", sticky=False)
    user = urlsplit(opts["proxy"]["http"]).username
    assert "-sid-" not in user


def test_socks5_protocol():
    opts = proxyhat_seleniumwire_options(username="ph-1", password="pw", protocol="socks5")
    parts = urlsplit(opts["proxy"]["http"])
    assert parts.scheme == "socks5h"
    assert parts.port == 1080


def test_geo_targeting():
    opts = proxyhat_seleniumwire_options(
        username="ph-1",
        password="pw",
        country="de",
        region="berlin",
        city="berlin",
        filter="high",
        sticky=False,
    )
    user = urlsplit(opts["proxy"]["http"]).username
    assert user == "ph-1-country-de-region-berlin-city-berlin-filter-high"
