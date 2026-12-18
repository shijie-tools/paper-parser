"""Download a paper's HTML by arXiv id and convert it: `convert_arxiv` and its errors.

This is the only module that uses the network. Converter modules never import it.
"""

import http.client
import math
import re
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from email.message import Message
from importlib.metadata import version
from time import monotonic
from typing import IO
from urllib.parse import urljoin, urlsplit

from paper_parser._blocks import Block
from paper_parser._convert import convert
from paper_parser._svg import require_svg_extra

_ARXIV_HTML = "https://arxiv.org/html/"
_AR5IV_HTML = "https://ar5iv.labs.arxiv.org/html/"
# Names the library and its version only: nothing about the caller or the machine.
_HEADERS = {"User-Agent": f"paper-parser/{version('paper-parser')}"}

# Redirects are followed only to these hosts, over https on the default port. The live sites need
# at most one hop: ar5iv sends a paper it lacks to the abs page on arxiv.org.
_REDIRECT_HOSTS = frozenset({"arxiv.org", "ar5iv.labs.arxiv.org"})
_REDIRECT_CODES = frozenset({301, 302, 303, 307, 308})
_MAX_REDIRECTS = 5
# The most a body read asks for at once; `read1` may hand back less.
_READ_BYTES = 65_536
# The most `timeout` and `total_timeout` may be: one day. A socket refuses a timeout that does not
# fit its C type (OverflowError above about 2.1e9 s on Windows), and a longer limit is no limit.
_MAX_SECONDS = 86_400

# New-style ids only, exactly as given: `2305.18290` or `2305.18290v3`. ASCII digits only, since
# the id goes into a URL; a version is a positive number without a leading zero.
_ARXIV_ID_RE = re.compile(r"(?P<base>[0-9]{4}\.[0-9]{4,5})(?P<version>v[1-9][0-9]*)?")

# The version stamp arxiv.org/html puts in the page's top-right watermark, outside the document
# (arXiv 2305.18290): `<div id="watermark-tr">\narXiv:2305.18290v3 [cs.LG] 29 Jul 2024</div>`.
_WATERMARK_RE = re.compile(
    r'<div id="watermark-tr">\s*arXiv:(?P<base>[0-9]{4}\.[0-9]{4,5})(?P<version>v[1-9][0-9]*)\s'
)

# Older arxiv.org/html pages (LaTeXML 0.8.8) carry no watermark; the `<base>` in their head names
# the version instead (arXiv 2503.23058): `<base href="/html/2503.23058v1/"/>`.
_BASE_HREF_RE = re.compile(
    r'<base href="/html/(?P<base>[0-9]{4}\.[0-9]{4,5})(?P<version>v[1-9][0-9]*)/"'
)

# For some papers it cannot show, ar5iv answers 200 with a page saying this (seen on the live
# site); the page is not the paper.
_AR5IV_NO_CONTENT_MARKER = "No content available"


class ArxivError(Exception):
    """Fetching a paper's HTML from arXiv failed."""


class InvalidArxivId(ArxivError, ValueError):
    """The input is not a new-style arXiv id such as `2305.18290` or `2305.18290v3`."""


class ArxivHtmlNotFound(ArxivError):
    """Neither arxiv.org/html nor ar5iv has an HTML version of the paper."""


@dataclass(frozen=True)
class ArxivConversion:
    """The result of `convert_arxiv`: the Markdown, its blocks and PNG figures, and the page."""

    markdown: str
    # PNG bytes by filename (`svg_<16 hex digits>.png`); empty unless `render_svg=True`.
    figures: Mapping[str, bytes]
    # The id of the paper converted, with its version when the page states one.
    arxiv_id: str
    # The final URL of the page fetched, after redirects; relative image links resolve against it.
    url: str
    # The top-level blocks in document order; joined by `\n\n`, they equal `markdown`.
    blocks: tuple[Block, ...] = ()


@dataclass(frozen=True)
class _Page:
    """An HTML page as fetched: its final URL after redirects, and its decoded text."""

    url: str
    html: str


@dataclass(frozen=True)
class _Limits:
    """The limits of one `convert_arxiv` call; `deadline` is on the `monotonic` clock."""

    timeout: float
    total_timeout: float
    max_bytes: int
    deadline: float


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    """Hands every redirect back unfollowed, as an `HTTPError` carrying its headers.

    `_fetch` checks each target itself. The stock handler would follow any http(s) target, and
    parses `Location` before deciding, so a malformed one raises ValueError out of urllib.
    """

    def http_error_302(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: http.client.HTTPMessage,
    ) -> None:
        return None

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


_OPENER = urllib.request.build_opener(_NoRedirects())


def _open(request: urllib.request.Request, timeout: float) -> http.client.HTTPResponse:
    """Open one hop of a request, without following redirects.

    The only place a socket is opened. A non-2xx answer, a redirect included, raises `HTTPError`.
    """
    reply: http.client.HTTPResponse = _OPENER.open(request, timeout=timeout)
    return reply


def _time_left(url: str, limits: _Limits, doing: str) -> float:
    """Seconds left before the deadline; when none are, `ArxivError` saying what was cut short."""
    remaining = limits.deadline - monotonic()
    if remaining <= 0:
        raise ArxivError(
            f"Fetching {url} failed: total_timeout={limits.total_timeout} s used up {doing}"
        )
    return remaining


def _redirect_target(url: str, hop_url: str, headers: Message) -> str:
    """The URL a redirect from `hop_url` points to, if it is allowed; else `ArxivError`."""
    location = headers.get("Location")
    if location is None:
        raise ArxivError(f"Fetching {url} failed: {hop_url} redirected without a Location header")
    try:
        target = urljoin(hop_url, location)
        parts = urlsplit(target)
        port = parts.port
    except ValueError as error:
        raise ArxivError(
            f"Fetching {url} failed: cannot parse redirect Location {location!r}: {error}"
        ) from error
    # A non-ASCII target would fail inside http.client with UnicodeEncodeError.
    allowed = (
        target.isascii()
        and parts.scheme == "https"
        and parts.hostname in _REDIRECT_HOSTS
        and "@" not in parts.netloc
        and port in (None, 443)
    )
    if not allowed:
        raise ArxivError(f"Fetching {url} failed: refused redirect to {target}")
    return target


def _read_body(url: str, hop_url: str, reply: http.client.HTTPResponse, limits: _Limits) -> bytes:
    """Read the body within `max_bytes` and the deadline; `ArxivError` when either is broken."""
    # http.client's view of Content-Length: None when absent, invalid or the body is chunked.
    declared = reply.length
    if declared is not None and declared > limits.max_bytes:
        raise ArxivError(
            f"Fetching {url} failed: Content-Length {declared} is over max_bytes={limits.max_bytes}"
        )
    chunks: list[bytes] = []
    received = 0
    # `read1`, not `read(n)`: `read(n)` waits until it has n bytes, so a trickling body would never
    # hand control back for the checks below.
    while True:
        chunk = reply.read1(_READ_BYTES)
        # Checked after the read that finds the end too: the end of a chunked body (its last-chunk
        # line and trailer) can arrive long after its data, and a late body is not returned.
        _time_left(url, limits, f"while reading {hop_url}")
        if not chunk:
            break
        received += len(chunk)
        if received > limits.max_bytes:
            raise ArxivError(f"Fetching {url} failed: body is over max_bytes={limits.max_bytes}")
        chunks.append(chunk)
    # Unlike `read()`, `read1` does not raise IncompleteRead when the connection ends early.
    if declared is not None and received < declared:
        raise ArxivError(f"Fetching {url} failed: body truncated at {received} of {declared} bytes")
    return b"".join(chunks)


def _fetch(url: str, limits: _Limits) -> _Page | None:
    """Fetch one https page, following allowed redirects.

    None when a hop answers 404; `ArxivError` on any other failure.
    """
    hop_url = url
    for _ in range(_MAX_REDIRECTS + 1):
        timeout = min(limits.timeout, _time_left(url, limits, f"before requesting {hop_url}"))
        # S310 warns that urlopen also opens file: and other schemes. The first URL is one of the
        # two https constants above followed by a validated id; every later one passed
        # `_redirect_target`.
        request = urllib.request.Request(hop_url, headers=_HEADERS)  # noqa: S310  # see above
        try:
            with _open(request, timeout) as reply:
                charset = reply.headers.get_content_charset("utf-8")
                body = _read_body(url, hop_url, reply, limits)
        except urllib.error.HTTPError as error:
            error.close()
            if error.code in _REDIRECT_CODES:
                hop_url = _redirect_target(url, hop_url, error.headers)
                continue
            # arxiv.org answers 404 "No document for '2305.18290v9'" or "No article for ...",
            # ar5iv 404 "404 - No such document!".
            if error.code == 404:
                return None
            raise ArxivError(f"Fetching {url} failed: {error}") from error
        # OSError covers URLError, timeouts and dropped connections; HTTPException covers a
        # malformed response or a broken chunked body.
        except (OSError, http.client.HTTPException) as error:
            raise ArxivError(f"Fetching {url} failed: {error}") from error
        try:
            html = body.decode(charset)
        except (UnicodeDecodeError, LookupError) as error:
            raise ArxivError(
                f"Fetching {url} failed: cannot decode as {charset}: {error}"
            ) from error
        return _Page(url=hop_url, html=html)
    raise ArxivError(f"Fetching {url} failed: more than {_MAX_REDIRECTS} redirects")


def _stamped_id(html: str, base: str) -> str | None:
    """Return the versioned id the page states for paper `base`, if it states one.

    The page states it in its watermark, or else in its `<base>`.
    """
    for stamp in (_WATERMARK_RE, _BASE_HREF_RE):
        match = stamp.search(html)
        if match is not None and match["base"] == base:
            return match["base"] + match["version"]
    return None


def _is_ar5iv_paper(page: _Page) -> bool:
    # For a paper it lacks, ar5iv redirects to the abs page (real: ar5iv.labs.arxiv.org/html/
    # 2611.00001 answers 307 to https://arxiv.org/abs/2611.00001) or shows its no-content page.
    return page.url.startswith(_AR5IV_HTML) and _AR5IV_NO_CONTENT_MARKER not in page.html


def _fetch_arxiv_page(arxiv_url: str, limits: _Limits) -> _Page | None:
    """Fetch the paper's page on arxiv.org/html; None when arxiv.org has no HTML for it."""
    page = _fetch(arxiv_url, limits)
    # Live arxiv.org/html answers directly, without redirecting (10 probes): 200 for an id without
    # a version, 404 "No HTML for '2611.00001'" for a paper without HTML, 404 "No document for
    # '2305.18290v9'" for a missing version. Nothing shows that a redirect elsewhere means "no
    # HTML", so it is an error, not "not found".
    if page is not None and not page.url.startswith(_ARXIV_HTML):
        raise ArxivError(f"Fetching {arxiv_url} ended outside {_ARXIV_HTML}, at {page.url}")
    return page


def _find_page(paper: str, base: str, versioned: bool, limits: _Limits) -> tuple[_Page, str]:
    """Fetch the paper's HTML page; return it with the id of the paper it shows."""
    arxiv_url = _ARXIV_HTML + paper
    arxiv_failure: ArxivError | None = None
    try:
        page = _fetch_arxiv_page(arxiv_url, limits)
    except ArxivError as error:
        # ar5iv is another site, so a failure of arxiv.org is no reason to give up; but ar5iv
        # cannot answer for a version (below), and without time left nothing more is opened.
        if versioned or limits.deadline - monotonic() <= 0:
            raise
        arxiv_failure = error
        page = None
    if page is not None:
        # When the page states no version for this paper, the id requested is the best statement
        # of which paper this is.
        return page, _stamped_id(page.html, base) or paper
    if versioned:
        # ar5iv ignores the version in its URL and states none on the page: every version of
        # a paper, even one that does not exist, gets the same page. It cannot answer a request
        # for one particular version.
        raise ArxivHtmlNotFound(f"No HTML for arXiv {paper} at {arxiv_url}")
    ar5iv_url = _AR5IV_HTML + paper
    try:
        page = _fetch(ar5iv_url, limits)
    except ArxivError as error:
        if arxiv_failure is None:
            raise
        raise ArxivError(f"{arxiv_failure}; then {error}") from arxiv_failure
    if page is not None and _is_ar5iv_paper(page):
        return page, paper
    if arxiv_failure is None:
        raise ArxivHtmlNotFound(f"No HTML for arXiv {paper} at {arxiv_url} or {ar5iv_url}")
    # arxiv.org did not say it has no HTML: it failed. That is not "not found".
    raise ArxivError(
        f"{arxiv_failure}; and no HTML for arXiv {paper} at {ar5iv_url}"
    ) from arxiv_failure


def _check_limit(name: str, value: float) -> None:
    # The chained comparison refuses NaN too. Infinity is refused because no limit can be switched
    # off, and a socket cannot take an infinite timeout.
    if not 0 < value < math.inf:
        raise ValueError(f"{name} must be a finite number > 0, got {value!r}")


def convert_arxiv(
    paper: str,
    *,
    render_svg: bool = False,
    figure_prefix: str = "",
    link_internal_refs: bool = False,
    timeout: float = 30.0,
    total_timeout: float = 60.0,
    max_bytes: int = 25_000_000,
) -> ArxivConversion:
    """Download one paper's HTML from arxiv.org/html, falling back to ar5iv, and convert it.

    Args:
        paper: A new-style arXiv id, `2305.18290` or `2305.18290v3`, exactly as given.
        render_svg: As for `convert`.
        figure_prefix: As for `convert`.
        link_internal_refs: As for `convert`.
        timeout: Seconds to wait on each socket operation of a request.
        total_timeout: Upper bound in seconds on all requests of the call, redirects included.
        max_bytes: Upper bound on the size of one response body as received.

    Raises:
        InvalidArxivId: `paper` is not a new-style id; nothing is fetched.
        ValueError: A limit is not a finite number > 0, or a time limit is over one day
            (86400 s); nothing is fetched.
        ArxivHtmlNotFound: Neither site has HTML for the paper. A versioned id is only looked
            up on arxiv.org/html, since ar5iv cannot serve a particular version.
        ArxivError: Any other failure: a timeout, `total_timeout` running out, a network error,
            another HTTP error, a refused redirect or too many of them, a body over `max_bytes`
            or truncated, or a body that cannot be decoded. For an id without a version, ar5iv
            is tried before a failure on arxiv.org is raised.
        ImportError: `render_svg=True` without PyMuPDF (the `paper-parser[svg]` extra); raised
            before anything is fetched.
    """
    match = _ARXIV_ID_RE.fullmatch(paper)
    if match is None:
        raise InvalidArxivId(f"Not a new-style arXiv id (2305.18290 or 2305.18290v3): {paper!r}")
    for name, seconds in (("timeout", timeout), ("total_timeout", total_timeout)):
        _check_limit(name, seconds)
        if seconds > _MAX_SECONDS:
            raise ValueError(f"{name} must be at most {_MAX_SECONDS} s, got {seconds!r}")
    _check_limit("max_bytes", max_bytes)
    if render_svg:
        require_svg_extra()
    limits = _Limits(timeout, total_timeout, max_bytes, deadline=monotonic() + total_timeout)
    page, arxiv_id = _find_page(paper, match["base"], match["version"] is not None, limits)
    result = convert(
        page.html,
        base_url=page.url,
        render_svg=render_svg,
        figure_prefix=figure_prefix,
        link_internal_refs=link_internal_refs,
    )
    return ArxivConversion(
        markdown=result.markdown,
        figures=result.figures,
        arxiv_id=arxiv_id,
        url=page.url,
        blocks=result.blocks,
    )
