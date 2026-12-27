"""SSRF-safe URL fetching and clean text snapshotting."""

from __future__ import annotations

import gzip
import hashlib
import ipaddress
import re
import socket
from dataclasses import dataclass, field
from urllib import error as urlerror
from urllib import parse as urlparse
from urllib import request as urlrequest

from bs4 import BeautifulSoup
from django.conf import settings

BLOCKED_HOST_SUFFIXES = (
    ".localhost",
    ".local",
    ".internal",
    ".home.arpa",
)
ALLOWED_CONTENT_PREFIXES = "text/"
REDIRECT_STATUSES = {301, 302, 303, 307, 308}


class URLFetchError(Exception):
    def __init__(self, message: str, *, code: str = "url_fetch_failed") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


@dataclass
class URLFetchResult:
    url: str
    final_url: str
    status_code: int = 200
    content_type: str = "text/plain"
    filename: str = "source.txt"
    title: str = ""
    kind: str = "text"
    text: str = ""
    data: bytes | None = None
    etag: str = ""
    last_modified: str = ""
    not_modified: bool = False
    headers: dict[str, str] = field(default_factory=dict)

    @property
    def sha256(self) -> str:
        payload = (
            self.data if self.kind == "pdf" and self.data is not None else self.text.encode("utf-8")
        )
        return hashlib.sha256(payload).hexdigest()


class _NoRedirectHandler(urlrequest.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _normalize_hostname(hostname: str) -> str:
    try:
        return hostname.rstrip(".").encode("idna").decode("ascii").lower()
    except (UnicodeError, ValueError) as exc:
        raise URLFetchError("The URL hostname is invalid.", code="invalid_url") from exc


def validate_url(url: str) -> urlparse.ParseResult:
    """Validate scheme, origin and every resolved IP before any request is made."""
    try:
        parsed = urlparse.urlsplit((url or "").strip())
    except ValueError as exc:
        raise URLFetchError("The URL is not valid.", code="invalid_url") from exc
    if parsed.scheme not in {"http", "https"}:
        raise URLFetchError("Only http and https URLs are supported.", code="invalid_url")
    if parsed.username or parsed.password:
        raise URLFetchError("URLs with embedded credentials are not allowed.", code="invalid_url")
    if not parsed.hostname:
        raise URLFetchError("The URL must include a hostname.", code="invalid_url")
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError as exc:
        raise URLFetchError("The URL port is invalid.", code="invalid_url") from exc
    allowed_ports = set(getattr(settings, "URL_FETCH_ALLOWED_PORTS", [80, 443]))
    if port not in allowed_ports:
        raise URLFetchError(f"Port {port} is not allowed for URL fetching.", code="url_blocked")

    hostname = _normalize_hostname(parsed.hostname)
    allow_private = bool(getattr(settings, "URL_FETCH_ALLOW_PRIVATE_HOSTS", False))
    if not allow_private:
        if hostname == "localhost" or hostname.endswith(BLOCKED_HOST_SUFFIXES):
            raise URLFetchError("Local and internal hostnames are not allowed.", code="url_blocked")
        try:
            addresses = {
                item[4][0] for item in socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
            }
        except socket.gaierror as exc:
            raise URLFetchError(
                "The URL hostname could not be resolved.", code="url_fetch_failed"
            ) from exc
        if not addresses:
            raise URLFetchError("The URL hostname could not be resolved.", code="url_fetch_failed")
        for raw_address in addresses:
            address_text = raw_address.split("%", 1)[0]
            try:
                address = ipaddress.ip_address(address_text)
            except ValueError as exc:
                raise URLFetchError(
                    "The URL resolved to an invalid address.", code="url_blocked"
                ) from exc
            if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
                address = address.ipv4_mapped
            if not address.is_global:
                raise URLFetchError(
                    "URLs pointing to private, local or reserved networks are not allowed.",
                    code="url_blocked",
                )
    return parsed._replace(netloc=f"{hostname}:{port}" if port not in {80, 443} else hostname)


def _filename_from_url(url: str, content_type: str, kind: str) -> str:
    path = urlparse.urlsplit(url).path
    name = urlparse.unquote(path.rsplit("/", 1)[-1]).strip()
    if not name:
        name = "source.pdf" if kind == "pdf" else "source.txt"
    if kind == "text":
        stem = name.rsplit(".", 1)[0] if "." in name else name
        return f"{stem or 'source'}.txt"
    if kind == "pdf" and not name.lower().endswith(".pdf"):
        return f"{name}.pdf"
    return name


def _normalize_text(text: str) -> str:
    lines = [re.sub(r"[ \t\f\v]+", " ", line).strip() for line in text.splitlines()]
    output: list[str] = []
    for line in lines:
        if line:
            output.append(line)
        elif output and output[-1] != "":
            output.append("")
    return "\n".join(output).strip()


def clean_html(html: str, *, base_url: str = "") -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    title = ""
    if soup.title and soup.title.string:
        title = " ".join(soup.title.string.split())
    for tag in soup(
        ["script", "style", "noscript", "iframe", "svg", "canvas", "template", "form", "button"]
    ):
        tag.decompose()
    for tag in soup(["nav", "footer", "aside"]):
        # Keep main educational content; navigation chrome adds no study value.
        tag.decompose()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    text = root.get_text(separator="\n")
    return _normalize_text(text), title


def _decode_body(body: bytes, charset: str | None) -> str:
    encodings = [charset] if charset else []
    encodings.extend(["utf-8-sig", "utf-8", "latin-1"])
    for encoding in encodings:
        try:
            return body.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return body.decode("utf-8", errors="replace")


def fetch_url(
    url: str,
    *,
    etag: str = "",
    last_modified: str = "",
    timeout: float | None = None,
) -> URLFetchResult:
    """Fetch a URL with SSRF validation on every redirect and bounded body size."""
    max_bytes = int(getattr(settings, "URL_FETCH_MAX_BYTES", 5 * 1024 * 1024))
    max_redirects = int(getattr(settings, "URL_FETCH_MAX_REDIRECTS", 5))
    timeout = float(timeout or getattr(settings, "URL_FETCH_TIMEOUT_SECONDS", 15))
    user_agent = getattr(settings, "URL_FETCH_USER_AGENT", "VibeStudyAI-DocumentFetcher/1.0")
    current = (url or "").strip()
    opener = urlrequest.build_opener(_NoRedirectHandler())
    conditional_headers = {}
    if etag:
        conditional_headers["If-None-Match"] = etag
    if last_modified:
        conditional_headers["If-Modified-Since"] = last_modified

    for redirect_index in range(max_redirects + 1):
        validate_url(current)
        headers = {
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,text/plain,application/pdf;q=0.9,*/*;q=0.1",
            "Accept-Encoding": "identity",
            **conditional_headers,
        }
        request = urlrequest.Request(current, headers=headers, method="GET")
        try:
            response = opener.open(request, timeout=timeout)
        except urlerror.HTTPError as exc:
            if exc.code == 304:
                return URLFetchResult(
                    url=url,
                    final_url=current,
                    status_code=304,
                    etag=etag,
                    last_modified=last_modified,
                    not_modified=True,
                )
            location = exc.headers.get("Location") if exc.headers else None
            if exc.code in REDIRECT_STATUSES and location:
                if redirect_index >= max_redirects:
                    raise URLFetchError(
                        "Too many redirects while fetching the URL.", code="too_many_redirects"
                    ) from exc
                current = urlparse.urljoin(current, location)
                exc.close()
                continue
            detail = f"HTTP {exc.code}"
            exc.close()
            raise URLFetchError(f"The URL returned {detail}.", code="url_fetch_failed") from exc
        except (urlerror.URLError, TimeoutError, OSError) as exc:
            raise URLFetchError("The URL could not be fetched.", code="url_fetch_failed") from exc

        try:
            status_code = response.status
            final_url = response.geturl()
            validate_url(final_url)
            response_headers = response.headers
            content_type_header = response_headers.get("Content-Type", "") or ""
            content_type = content_type_header.split(";", 1)[0].strip().lower()
            charset = response_headers.get_content_charset()
            encoding = (response_headers.get("Content-Encoding") or "").lower()
            content_length = response_headers.get("Content-Length")
            if content_length and content_length.isdigit() and int(content_length) > max_bytes:
                raise URLFetchError("The URL content exceeds the size limit.", code="too_large")
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = response.read(64 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise URLFetchError("The URL content exceeds the size limit.", code="too_large")
                chunks.append(chunk)
            body = b"".join(chunks)
        finally:
            response.close()

        if encoding == "gzip":
            try:
                body = gzip.decompress(body)
            except OSError as exc:
                raise URLFetchError(
                    "The URL returned invalid compressed content.", code="url_fetch_failed"
                ) from exc
            if len(body) > max_bytes:
                raise URLFetchError("The URL content exceeds the size limit.", code="too_large")
        elif encoding not in {"", "identity"}:
            raise URLFetchError("Unsupported content encoding.", code="url_fetch_failed")

        if not body:
            raise URLFetchError("The URL returned an empty response.", code="url_fetch_failed")
        etag_value = response_headers.get("ETag", "") or ""
        last_modified_value = response_headers.get("Last-Modified", "") or ""

        if content_type == "application/pdf" or body.startswith(b"%PDF-"):
            if len(body) > max_bytes:
                raise URLFetchError("The URL content exceeds the size limit.", code="too_large")
            filename = _filename_from_url(final_url, "application/pdf", "pdf")
            return URLFetchResult(
                url=url,
                final_url=final_url,
                status_code=status_code,
                content_type="application/pdf",
                filename=filename,
                kind="pdf",
                data=body,
                etag=etag_value,
                last_modified=last_modified_value,
            )

        is_html = content_type in {"text/html", "application/xhtml+xml"} or (
            content_type in {"", "application/octet-stream"} and b"<html" in body[:2048].lower()
        )
        if content_type and not is_html and not content_type.startswith(ALLOWED_CONTENT_PREFIXES):
            raise URLFetchError(
                f"Unsupported URL content type: {content_type}.", code="unsupported_content"
            )
        decoded = _decode_body(body, charset)
        title = ""
        if is_html:
            text, title = clean_html(decoded, base_url=final_url)
        else:
            text = _normalize_text(decoded)
        if not text.strip():
            raise URLFetchError("The URL did not contain readable text.", code="empty_content")
        filename = _filename_from_url(final_url, content_type, "text")
        return URLFetchResult(
            url=url,
            final_url=final_url,
            status_code=status_code,
            content_type="text/plain",
            filename=filename,
            title=title,
            kind="text",
            text=text,
            etag=etag_value,
            last_modified=last_modified_value,
        )

    raise URLFetchError("Too many redirects while fetching the URL.", code="too_many_redirects")
