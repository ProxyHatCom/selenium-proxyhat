"""Generate a tiny Chrome auth extension in memory.

Chrome's ``--proxy-server`` command-line flag cannot carry a username/password,
so a credentialed gateway needs another way to answer the proxy's basic-auth
challenge. The portable, dependency-light path is a generated Manifest V3
extension whose background service worker answers
``chrome.webRequest.onAuthRequired`` with the ProxyHat targeting username +
sub-user password. We build it entirely in memory (no files to ship, no upstream
dependency) and hand Selenium a packed ``.zip`` via ``ChromeOptions.add_extension``.

Manifest V3 note: a blocking ``onAuthRequired`` listener requires the
``webRequestAuthProvider`` permission — that is what keeps synchronous
credential injection available after MV2's ``webRequestBlocking`` was removed
for non-policy extensions.
"""

from __future__ import annotations

import io
import json
import os
import tempfile
import zipfile

_EXTENSION_NAME = "ProxyHat Auth"
_EXTENSION_VERSION = "1.0.0"


def build_manifest() -> dict:
    """Return the Manifest V3 object for the generated auth extension."""
    return {
        "name": _EXTENSION_NAME,
        "version": _EXTENSION_VERSION,
        "manifest_version": 3,
        "permissions": ["webRequest", "webRequestAuthProvider"],
        "host_permissions": ["<all_urls>"],
        "background": {"service_worker": "background.js"},
        "minimum_chrome_version": "108",
    }


def build_background_js(username: str, password: str) -> str:
    """Return the background service-worker source that answers proxy auth.

    The credentials are embedded as JSON literals so any special characters in
    the targeting username or password survive intact.
    """
    return (
        f"const USERNAME = {json.dumps(username)};\n"
        f"const PASSWORD = {json.dumps(password)};\n"
        "\n"
        "chrome.webRequest.onAuthRequired.addListener(\n"
        "  (details) => {\n"
        "    if (!details.isProxy) return {};\n"
        "    return { authCredentials: { username: USERNAME, password: PASSWORD } };\n"
        "  },\n"
        '  { urls: ["<all_urls>"] },\n'
        '  ["blocking"],\n'
        ");\n"
    )


def build_auth_extension_files(username: str, password: str) -> dict[str, str]:
    """Return the extension's file contents as ``{filename: source}``.

    Exposed so the generated targeting username (geo + sticky reflected) and the
    sub-user password can be inspected without launching a browser.
    """
    return {
        "manifest.json": json.dumps(build_manifest(), indent=2),
        "background.js": build_background_js(username, password),
    }


def build_auth_extension_zip(username: str, password: str) -> bytes:
    """Pack the generated auth extension into ``.zip`` bytes (in memory)."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, source in build_auth_extension_files(username, password).items():
            archive.writestr(name, source)
    return buffer.getvalue()


def write_auth_extension(username: str, password: str) -> str:
    """Write the packed auth extension to a temp file and return its path.

    Selenium reads the packed extension when Chrome launches, so the file must
    outlive this call — we leave it in a private temp directory rather than
    auto-deleting it.
    """
    directory = tempfile.mkdtemp(prefix="proxyhat-selenium-")
    path = os.path.join(directory, "proxyhat_auth.zip")
    with open(path, "wb") as handle:
        handle.write(build_auth_extension_zip(username, password))
    return path
