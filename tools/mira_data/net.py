"""Minimal stdlib HTTP helper for Mira data adapters.

No third-party dependencies: just ``urllib``. A descriptive User-Agent is
required by some official endpoints (notably SEC), so it is configurable via
``MIRA_HTTP_UA`` and defaults to a contactable string.
"""

from __future__ import annotations

import http.client
import json
import math
import posixpath
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib

from . import config

DEFAULT_TIMEOUT = 30


class FetchError(RuntimeError):
    """Raised when an adapter cannot retrieve usable data.

    Adapters catch this and degrade the conclusion to a ``source_gap`` token
    rather than fabricating data.
    """

    def __init__(self, message: str, *, status: int | None = None, url: str | None = None):
        super().__init__(message)
        self.status = status
        self.url = url


# Acquisition posture is independent of source credibility (R12).
# The denied list is a local operational boundary, not a legal opinion or
# permission to access any other host. Stooq remains manual-only because the
# registry records its scripted-access challenge.
_AUTOMATION_BLOCKED_HOSTS = (
    "yahoo.com", "stockanalysis.com", "macrotrends.net", "finviz.com", "stooq.com",
)
_GOOGLE_REGIONAL_HOST = re.compile(
    r"(?:[a-z0-9-]+\.)*google\.(?:com|[a-z]{2}|(?:com|co)\.[a-z]{2})\Z"
)
_YAHOO_REGIONAL_HOST = re.compile(
    r"(?:[a-z0-9-]+\.)*yahoo\.(?:com|[a-z]{2}|(?:com|co)\.[a-z]{2})\Z"
)


def require_automated_source(url: str) -> None:
    """Reject known restricted automated acquisition before each transport hop."""
    try:
        parsed = urllib.parse.urlsplit(url)
        host = (parsed.hostname or "").lower().rstrip(".")
    except (TypeError, ValueError) as exc:
        raise FetchError("source_gap: invalid source URL", url=url) from exc
    if (_YAHOO_REGIONAL_HOST.fullmatch(host) or
            any(host == domain or host.endswith("." + domain) for domain in _AUTOMATION_BLOCKED_HOSTS)):
        raise FetchError("source_gap: R12 automated source blocked pending entitlement", url=url)
    if _GOOGLE_REGIONAL_HOST.fullmatch(host):
        # Google Finance uses regional domains, path aliases, and redirects.
        # Do not block unrelated Google search or maps, or suffix-lookalike hosts.
        path = parsed.path
        for _ in range(3):
            decoded = urllib.parse.unquote(path)
            if decoded == path:
                break
            path = decoded
        parts = [re.split(r"[;?#]", segment, maxsplit=1)[0] for segment in
                 posixpath.normpath("/" + path.replace("\\", "/").lstrip("/")).lower().split("/")
                 if segment]
        finance_path = bool(parts and (parts[0] == "finance" or
            (parts[0] in ("intl", "m") and "finance" in parts[1:3])))
        finance_host = any(label == "finance" for label in host.split(".")[:-2])
        if finance_path or finance_host:
            raise FetchError("source_gap: R12 automated Google Finance access blocked", url=url)


class _SourceRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # urllib has resolved relative and scheme-relative locations here.
        require_automated_source(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open_url(req, *, timeout):
    # No global opener mutation: urllib still handles ordinary HTTPS redirects,
    # but every destination is checked before urllib issues the follow-up.
    return urllib.request.build_opener(_SourceRedirectHandler()).open(req, timeout=timeout)


def get(url: str, *, headers: dict | None = None, timeout: int = DEFAULT_TIMEOUT,
        retries: int = 2, backoff: float = 1.5) -> bytes:
    """GET ``url`` and return raw bytes, retrying transient failures.

    Retries on 429 and 5xx; raises :class:`FetchError` on a hard failure so the
    caller can degrade gracefully.
    """
    require_automated_source(url)
    hdrs = {"User-Agent": config.contact_ua()[0], "Accept-Encoding": "gzip, deflate"}
    if headers:
        hdrs.update(headers)

    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=hdrs)
        try:
            with _open_url(req, timeout=timeout) as resp:
                try:
                    return _read_body(resp)
                except http.client.IncompleteRead as exc:
                    try:
                        partial = _decode_body(exc.partial, resp.headers.get("Content-Encoding"))
                    except BODY_DECODE_ERRORS:
                        raise
                    else:
                        if _is_complete_json(partial, url, resp.headers.get("Content-Type")):
                            return partial
                    raise
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if exc.code in (429, 500, 502, 503, 504) and attempt < retries:
                _sleep(backoff * (attempt + 1))
                continue
            raise FetchError(f"HTTP {exc.code} for {url}", status=exc.code, url=url) from exc
        except urllib.error.URLError as exc:
            last_exc = exc
            if attempt < retries:
                _sleep(backoff * (attempt + 1))
                continue
            raise FetchError(f"network error for {url}: {exc.reason}", url=url) from exc
        except BODY_READ_ERRORS as exc:
            last_exc = exc
            if attempt < retries:
                _sleep(backoff * (attempt + 1))
                continue
            raise FetchError(f"incomplete or invalid response from {url}: {exc}", url=url) from exc

    raise FetchError(f"exhausted retries for {url}: {last_exc}", url=url)


def get_json(url: str, **kwargs) -> dict:
    """GET ``url`` and parse JSON, raising :class:`FetchError` on bad payloads."""
    raw = get(url, **kwargs)
    try:
        payload = _strict_json(raw)
        if not isinstance(payload, dict):
            raise ValueError("JSON response root is not an object")
        return payload
    except (ValueError, UnicodeDecodeError) as exc:
        # A JS anti-bot challenge or HTML error page lands here (e.g. Stooq).
        raise FetchError(f"non-JSON response from {url}: {exc}", url=url) from exc


def _strict_json(body: bytes):
    def reject_constant(value):
        raise ValueError(f"nonfinite JSON constant: {value}")

    def finite_float(value):
        result=float(value)
        if not math.isfinite(result):
            raise ValueError("JSON numeric overflow")
        return result

    def unique_keys(pairs):
        result={}
        for key,value in pairs:
            if key in result:
                raise ValueError("duplicate JSON object key")
            result[key]=value
        return result

    return json.loads(body.decode("utf-8"),parse_constant=reject_constant,
                      parse_float=finite_float,object_pairs_hook=unique_keys)


def _read_body(resp) -> bytes:
    body = resp.read()
    return _decode_body(body, resp.headers.get("Content-Encoding"))


def _decode_body(body: bytes, content_encoding: str | None) -> bytes:
    encoding = (content_encoding or "").lower()
    if encoding == "gzip":
        import gzip

        body = gzip.decompress(body)
    elif encoding == "deflate":
        body = zlib.decompress(body)
    return body


def _is_complete_json(body: bytes, url: str, content_type: str | None) -> bool:
    if "json" not in (content_type or "").lower() and not url.split("?", 1)[0].endswith(".json"):
        return False
    try:
        _strict_json(body)
    except (ValueError, UnicodeDecodeError):
        return False
    return True


def _sleep(seconds: float) -> None:
    # Wrapped so tests can monkeypatch; kept tiny and bounded.
    time.sleep(min(seconds, 10.0))


BODY_DECODE_ERRORS = (OSError, EOFError, zlib.error)
BODY_READ_ERRORS = (http.client.HTTPException, *BODY_DECODE_ERRORS)
