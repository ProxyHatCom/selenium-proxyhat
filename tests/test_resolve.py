"""Credential resolution — options win over env; api_key picks an active sub-user.

Mirrors the other ProxyHat integrations. The SDK ``sub_users.list()`` call is
mocked; nothing here touches the network.
"""

from types import SimpleNamespace

import pytest

from selenium_proxyhat import ProxyHatConfigError, resolve_credentials


def sub_user(**kw):
    base = dict(
        uuid="u",
        name=None,
        proxy_username="ph-1",
        proxy_password="pw",
        traffic_limit=0,
        used_traffic=0,
        suspended_at=None,
    )
    base.update(kw)
    return SimpleNamespace(**base)


def test_explicit_username_password():
    assert resolve_credentials(username="ph-1", password="pw") == ("ph-1", "pw")


def test_raises_without_credentials(monkeypatch):
    for var in ("PROXYHAT_API_KEY", "PROXYHAT_USERNAME", "PROXYHAT_PASSWORD", "PROXYHAT_SUBUSER"):
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(ProxyHatConfigError):
        resolve_credentials()


def test_env_username_password(monkeypatch):
    monkeypatch.setenv("PROXYHAT_USERNAME", "env-user")
    monkeypatch.setenv("PROXYHAT_PASSWORD", "env-pw")
    assert resolve_credentials() == ("env-user", "env-pw")


def test_api_key_picks_active_sub_user(monkeypatch):
    users = [
        sub_user(uuid="s", proxy_username="susp", suspended_at="2026-01-01"),
        sub_user(uuid="g", proxy_username="good", is_traffic_limited=True, traffic_limit=100, used_traffic=100),
        sub_user(uuid="ok", proxy_username="ok", is_traffic_limited=True, traffic_limit=100, used_traffic=1),
    ]
    fake_client = SimpleNamespace(sub_users=SimpleNamespace(list=lambda: users))
    monkeypatch.setattr("selenium_proxyhat._resolve.ProxyHat", lambda **kw: fake_client)
    assert resolve_credentials(api_key="ph_key") == ("ok", "pw")


def test_api_key_named_sub_user(monkeypatch):
    users = [sub_user(uuid="a", proxy_username="a"), sub_user(uuid="b", name="prod", proxy_username="b")]
    fake_client = SimpleNamespace(sub_users=SimpleNamespace(list=lambda: users))
    monkeypatch.setattr("selenium_proxyhat._resolve.ProxyHat", lambda **kw: fake_client)
    assert resolve_credentials(api_key="ph_key", sub_user="prod") == ("b", "pw")


def test_api_key_no_usable_sub_user(monkeypatch):
    users = [sub_user(is_traffic_limited=True, traffic_limit=100, used_traffic=100)]
    fake_client = SimpleNamespace(sub_users=SimpleNamespace(list=lambda: users))
    monkeypatch.setattr("selenium_proxyhat._resolve.ProxyHat", lambda **kw: fake_client)
    with pytest.raises(ProxyHatConfigError):
        resolve_credentials(api_key="ph_key")
