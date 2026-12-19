"""selenium-proxyhat — route Selenium Chrome through ProxyHat residential proxies.

Authenticated gateway proxies "just work" in vanilla Selenium via an
auto-generated Manifest V3 auth extension. selenium-wire is an optional
alternative.
"""

from selenium_proxyhat._resolve import ProxyHatConfigError, resolve_credentials
from selenium_proxyhat.proxy import (
    proxyhat_chrome_options,
    proxyhat_driver,
    proxyhat_seleniumwire_options,
)

__all__ = [
    "ProxyHatConfigError",
    "proxyhat_chrome_options",
    "proxyhat_driver",
    "proxyhat_seleniumwire_options",
    "resolve_credentials",
]
__version__ = "0.2.1"
