"""proxyhat_chrome_options — proxy-server flag + generated auth extension.

No browser is launched: we build ``ChromeOptions`` (cheap, offline), then read
back the ``--proxy-server`` argument and decode the packed auth extension that
Selenium stored, asserting the embedded targeting username (geo + sticky
reflected) and password are correct.
"""

import base64
import io
import json
import zipfile
from types import SimpleNamespace

from selenium_proxyhat import proxyhat_chrome_options


def _extension_files(options):
    """Decode the single packed auth extension Selenium stored on the options."""
    encoded = options.extensions
    assert len(encoded) == 1, "expected exactly one generated auth extension"
    raw = base64.b64decode(encoded[0])
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return {name: archive.read(name).decode("utf-8") for name in archive.namelist()}


def _background(options):
    return _extension_files(options)["background.js"]


class TestProxyServerArg:
    def test_sets_http_gateway_proxy_server(self):
        options = proxyhat_chrome_options(username="ph-1", password="pw", country="us")
        assert "--proxy-server=gate.proxyhat.com:8080" in options.arguments

    def test_adds_exactly_one_auth_extension(self):
        options = proxyhat_chrome_options(username="ph-1", password="pw")
        assert len(options.extensions) == 1

    def test_reuses_caller_options(self):
        from selenium.webdriver.chrome.options import Options as ChromeOptions

        supplied = ChromeOptions()
        supplied.add_argument("--headless=new")
        returned = proxyhat_chrome_options(username="ph-1", password="pw", options=supplied)
        assert returned is supplied
        assert "--headless=new" in returned.arguments
        assert "--proxy-server=gate.proxyhat.com:8080" in returned.arguments


class TestGeneratedExtension:
    def test_manifest_is_v3_service_worker_with_auth_permission(self):
        options = proxyhat_chrome_options(username="ph-1", password="pw")
        manifest = json.loads(_extension_files(options)["manifest.json"])
        assert manifest["manifest_version"] == 3
        assert manifest["background"]["service_worker"] == "background.js"
        # MV3 blocking onAuthRequired needs webRequestAuthProvider.
        assert "webRequestAuthProvider" in manifest["permissions"]
        assert "webRequest" in manifest["permissions"]

    def test_background_embeds_password(self):
        options = proxyhat_chrome_options(username="ph-1", password="s3cr3t")
        assert '"s3cr3t"' in _background(options)

    def test_background_username_reflects_geo(self):
        options = proxyhat_chrome_options(
            username="ph-1",
            password="pw",
            country="de",
            region="berlin",
            city="berlin",
            filter="high",
            sticky=False,
        )
        bg = _background(options)
        assert '"ph-1-country-de-region-berlin-city-berlin-filter-high"' in bg

    def test_background_username_reflects_sticky_default(self):
        options = proxyhat_chrome_options(username="ph-1", password="pw", country="us")
        bg = _background(options)
        # Default sticky: a session id + 30m TTL is pinned inside the username.
        assert "ph-1-country-us-sid-" in bg
        assert "-ttl-30m" in bg

    def test_background_username_rotates_when_sticky_false(self):
        options = proxyhat_chrome_options(username="ph-1", password="pw", country="us", sticky=False)
        bg = _background(options)
        assert '"ph-1-country-us"' in bg
        assert "-sid-" not in bg

    def test_custom_sticky_ttl(self):
        options = proxyhat_chrome_options(username="ph-1", password="pw", sticky="2h")
        assert "-ttl-2h" in _background(options)

    def test_onauthrequired_listener_present(self):
        options = proxyhat_chrome_options(username="ph-1", password="pw")
        bg = _background(options)
        assert "chrome.webRequest.onAuthRequired.addListener" in bg
        assert "authCredentials" in bg


class TestCredentialResolution:
    def test_resolves_via_api_key(self, monkeypatch):
        user = SimpleNamespace(
            uuid="u",
            name=None,
            proxy_username="good",
            proxy_password="secret",
            traffic_limit=0,
            used_traffic=0,
            suspended_at=None,
        )
        fake_client = SimpleNamespace(sub_users=SimpleNamespace(list=lambda: [user]))
        monkeypatch.setattr("selenium_proxyhat._resolve.ProxyHat", lambda **kw: fake_client)
        options = proxyhat_chrome_options(api_key="ph_key", country="us", sticky=False)
        bg = _background(options)
        assert '"good-country-us"' in bg
        assert '"secret"' in bg
