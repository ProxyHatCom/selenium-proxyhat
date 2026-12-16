"""Route Selenium Chrome through the ProxyHat residential gateway.

The hard part of a credentialed proxy in Selenium is that Chrome's
``--proxy-server`` flag can't carry a username/password. Two ways around it:

- **Generated auth extension (default, dependency-light).** ``proxyhat_chrome_options``
  sets ``--proxy-server=gate.proxyhat.com:8080`` and auto-adds a Manifest V3
  extension whose service worker answers the proxy's auth challenge with the
  ProxyHat targeting username + sub-user password. Works with vanilla Selenium.
- **selenium-wire (optional).** ``proxyhat_seleniumwire_options`` returns the
  ``seleniumwire_options`` dict for users who already run selenium-wire; it puts
  the credentials in the upstream-proxy URL. selenium-wire is an optional extra.

``proxyhat_driver`` is a convenience that returns a configured ``webdriver.Chrome``
using the extension path.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from proxyhat import (
    PROXYHAT_GATEWAY,
    PROXYHAT_PORT_HTTP,
    build_connection_url,
    build_proxy_username,
)

from selenium_proxyhat._extension import write_auth_extension
from selenium_proxyhat._resolve import require_region_for_city, resolve_credentials

if TYPE_CHECKING:
    from selenium.webdriver import Chrome
    from selenium.webdriver.chrome.options import Options as ChromeOptions

# A browser session takes many steps against the same site, so pin one
# residential IP for the whole session by default — keeps cookies and
# fingerprint consistent. sticky=False rotates a fresh IP per connection.
DEFAULT_STICKY = "30m"

# localhost never needs the proxy (selenium-wire path).
_NO_PROXY = "localhost,127.0.0.1"


def proxyhat_chrome_options(
    *,
    api_key: str | None = None,
    username: str | None = None,
    password: str | None = None,
    sub_user: str | None = None,
    country: str | None = None,
    region: str | None = None,
    city: str | None = None,
    sticky: bool | str | None = DEFAULT_STICKY,
    filter: str | None = None,
    options: ChromeOptions | None = None,
) -> ChromeOptions:
    """Return ``ChromeOptions`` wired to the ProxyHat gateway with auth handled.

    Sets ``--proxy-server=gate.proxyhat.com:8080`` and auto-adds an in-memory
    Manifest V3 auth extension that answers the proxy's basic-auth challenge with
    the SDK-built targeting username and the sub-user password — so vanilla
    Selenium authenticates with no ``page.authenticate`` / CDP dance.

    Pass your own ``options`` to keep other Chrome flags; otherwise a fresh
    ``ChromeOptions`` is created. Hand the result to ``webdriver.Chrome(options=...)``.

    Sticky vs rotating:

    - ``sticky="30m"`` (default) or ``sticky=True`` pins one residential IP for
      the session — recommended for a browser.
    - ``sticky=False`` (or ``None``) rotates: a fresh residential IP per connection.
    - ``sticky="2h"`` sets a custom session lifetime.

    Geo/quality targeting: ``country`` (ISO code or ``"any"``), ``region``,
    ``city``, ``filter`` (AI IP-quality tier).

    This path uses the HTTP gateway (port 8080); the auth extension answers
    HTTP-proxy challenges. For an authenticated SOCKS5 upstream, use
    ``proxyhat_seleniumwire_options`` instead.
    """
    user, pw = resolve_credentials(
        api_key=api_key,
        username=username,
        password=password,
        sub_user=sub_user,
    )
    # Build the targeting username once so a sticky session mints a single sid
    # that is shared by the --proxy-server auth and the whole browser session.
    require_region_for_city(region, city)
    gateway_username = build_proxy_username(
        user,
        country=country,
        region=region,
        city=city,
        sticky=sticky,
        filter=filter,
    )

    if options is None:
        from selenium.webdriver.chrome.options import Options as ChromeOptions

        options = ChromeOptions()

    options.add_argument(f"--proxy-server={PROXYHAT_GATEWAY}:{PROXYHAT_PORT_HTTP}")
    options.add_extension(write_auth_extension(gateway_username, pw))
    return options


def proxyhat_seleniumwire_options(
    *,
    api_key: str | None = None,
    username: str | None = None,
    password: str | None = None,
    sub_user: str | None = None,
    country: str | None = None,
    region: str | None = None,
    city: str | None = None,
    sticky: bool | str | None = DEFAULT_STICKY,
    filter: str | None = None,
    protocol: str = "http",
) -> dict[str, Any]:
    """Return a ``seleniumwire_options`` dict for the ProxyHat gateway.

    Shape: ``{"proxy": {"http": url, "https": url, "no_proxy": ...}}`` where
    ``url`` is ``http://<targeting-user>:<pass>@gate.proxyhat.com:8080`` (or
    ``socks5://…:1080``). Pass it as
    ``webdriver.Chrome(seleniumwire_options=proxyhat_seleniumwire_options(...))``.

    selenium-wire is an optional extra — this function only builds the dict and
    does not import it. Same sticky/rotating/geo semantics as
    ``proxyhat_chrome_options``; ``protocol`` may be ``"http"`` or ``"socks5"``.
    """
    user, pw = resolve_credentials(
        api_key=api_key,
        username=username,
        password=password,
        sub_user=sub_user,
    )
    # Build one URL (one sid when sticky) and reuse it for http and https so the
    # session stays on a single residential IP.
    require_region_for_city(region, city)
    url = build_connection_url(
        username=user,
        password=pw,
        country=country,
        region=region,
        city=city,
        sticky=sticky,
        filter=filter,
        protocol=protocol,
    )
    return {"proxy": {"http": url, "https": url, "no_proxy": _NO_PROXY}}


def proxyhat_driver(
    *,
    api_key: str | None = None,
    username: str | None = None,
    password: str | None = None,
    sub_user: str | None = None,
    country: str | None = None,
    region: str | None = None,
    city: str | None = None,
    sticky: bool | str | None = DEFAULT_STICKY,
    filter: str | None = None,
    options: ChromeOptions | None = None,
    **driver_kwargs: Any,
) -> Chrome:
    """Return a ``webdriver.Chrome`` routed through ProxyHat (extension path).

    Convenience wrapper over ``proxyhat_chrome_options`` — resolves credentials,
    builds the auth extension, and launches Chrome. Extra keyword arguments
    (``service``, ``keep_alive``, …) are forwarded to ``webdriver.Chrome``.
    """
    chrome_options = proxyhat_chrome_options(
        api_key=api_key,
        username=username,
        password=password,
        sub_user=sub_user,
        country=country,
        region=region,
        city=city,
        sticky=sticky,
        filter=filter,
        options=options,
    )
    from selenium import webdriver

    return webdriver.Chrome(options=chrome_options, **driver_kwargs)
