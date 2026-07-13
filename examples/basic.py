"""Minimal Selenium + ProxyHat example.

    PROXYHAT_API_KEY=ph_xxx python examples/basic.py

Chrome runs through a US residential IP, pinned for the whole session (sticky by
default) so cookies and fingerprint stay consistent. Authentication is handled
automatically by a generated Manifest V3 extension — no page.authenticate, no CDP.
"""

from selenium_proxyhat import proxyhat_driver


def main() -> None:
    # api_key defaults to PROXYHAT_API_KEY; auto-selects an active sub-user.
    driver = proxyhat_driver(country="us")
    try:
        driver.get("https://httpbin.org/ip")
        print(driver.find_element("tag name", "body").text)
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
