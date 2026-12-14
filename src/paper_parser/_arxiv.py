"""Download a paper's HTML by arXiv id and convert it: `convert_arxiv` and its errors.

This is the only module that uses the network. Converter modules never import it.
"""

import http.client
import re
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.metadata import version

from paper_parser._convert import convert
from paper_parser._svg import require_svg_extra

_ARXIV_HTML = "https://arxiv.org/html/"
_AR5IV_HTML = "https://ar5iv.labs.arxiv.org/html/"
# Names the library and its version only: nothing about the caller or the machine.
_HEADERS = {"User-Agent": f"paper-parser/{version('paper-parser')}"}

# New-style ids only, exactly as given: `2305.18290` or `2305.18290v3`. ASCII digits only, since
# the id goes into a URL; a version is a positive number without a leading zero.
_ARXIV_ID_RE = re.compile(r"(?P<base>[0-9]{4}\.[0-9]{4,5})(?P<version>v[1-9][0-9]*)?")

# The version stamp arxiv.org/html puts in the page's top-right watermark, outside the document
# (arXiv 2305.18290): `<div id="watermark-tr">\narXiv:2305.18290v3 [cs.LG] 29 Jul 2024</div>`.
_WATERMARK_RE = re.compile(
    r'<div id="watermark-tr">\s*arXiv:(?P<base>[0-9]{4}\.[0-9]{4,5})(?P<version>v[1-9][0-9]*)\s'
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
    """The result of `convert_arxiv`: the Markdown, its PNG figures, and the page it came from."""

    markdown: str
    # PNG bytes by filename (`svg_<16 hex digits>.png`); empty unless `render_svg=True`.
    figures: Mapping[str, bytes]
    # The id of the paper converted, with its version when the page states one.
    arxiv_id: str
    # The final URL of the page fetched, after redirects; relative image links resolve against it.
    url: str


@dataclass(frozen=True)
class _Page:
    """An HTML page as fetched: its final URL after redirects, and its decoded text."""

    url: str
    html: str


def _fetch(url: str, timeout: float) -> _Page | None:
    """Fetch one https page; None when it answers 404, `ArxivError` on any other failure."""
    # S310 warns that urlopen also opens file: and other schemes. Every URL here is one of the two
    # https constants above followed by a validated id.
    request = urllib.request.Request(url, headers=_HEADERS)  # noqa: S310  # see above
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:  # noqa: S310  # see above
            final_url = reply.geturl()
            charset = reply.headers.get_content_charset("utf-8")
            body = reply.read()
    except urllib.error.HTTPError as error:
        error.close()
        # arxiv.org answers 404 "No document for '2305.18290v9'" or "No article for ...", ar5iv
        # 404 "404 - No such document!".
        if error.code == 404:
            return None
        raise ArxivError(f"Fetching {url} failed: {error}") from error
    # OSError covers URLError, timeouts and dropped connections; HTTPException covers a
    # malformed or truncated HTTP response.
    except (OSError, http.client.HTTPException) as error:
        raise ArxivError(f"Fetching {url} failed: {error}") from error
    try:
        html = body.decode(charset)
    except (UnicodeDecodeError, LookupError) as error:
        raise ArxivError(f"Fetching {url} failed: cannot decode as {charset}: {error}") from error
    return _Page(url=final_url, html=html)


def _stamped_id(html: str, base: str) -> str | None:
    """Return the versioned id the page's watermark states for paper `base`, if it states one."""
    match = _WATERMARK_RE.search(html)
    if match is None or match["base"] != base:
        return None
    return match["base"] + match["version"]


def _is_ar5iv_paper(page: _Page) -> bool:
    # For a paper it lacks, ar5iv redirects to the abs page (real: ar5iv.labs.arxiv.org/html/
    # 2611.00001 answers 307 to https://arxiv.org/abs/2611.00001) or shows its no-content page.
    return page.url.startswith(_AR5IV_HTML) and _AR5IV_NO_CONTENT_MARKER not in page.html


def _find_page(paper: str, base: str, versioned: bool, timeout: float) -> tuple[_Page, str]:
    """Fetch the paper's HTML page; return it with the id of the paper it shows."""
    arxiv_url = _ARXIV_HTML + paper
    page = _fetch(arxiv_url, timeout)
    if page is not None:
        # Some real arxiv.org pages carry no stamp (arXiv 2503.23058v1); the id requested is then
        # the best statement of which paper this is.
        return page, _stamped_id(page.html, base) or paper
    if versioned:
        # ar5iv ignores the version in its URL and states none on the page: every version of
        # a paper, even one that does not exist, gets the same page. It cannot answer a request
        # for one particular version.
        raise ArxivHtmlNotFound(f"No HTML for arXiv {paper} at {arxiv_url}")
    ar5iv_url = _AR5IV_HTML + paper
    page = _fetch(ar5iv_url, timeout)
    if page is None or not _is_ar5iv_paper(page):
        raise ArxivHtmlNotFound(f"No HTML for arXiv {paper} at {arxiv_url} or {ar5iv_url}")
    return page, paper


def convert_arxiv(
    paper: str, *, render_svg: bool = False, figure_prefix: str = "", timeout: float = 30.0
) -> ArxivConversion:
    """Download one paper's HTML from arxiv.org/html, falling back to ar5iv, and convert it.

    Args:
        paper: A new-style arXiv id, `2305.18290` or `2305.18290v3`, exactly as given.
        render_svg: As for `convert`.
        figure_prefix: As for `convert`.
        timeout: Seconds to wait on each request.

    Raises:
        InvalidArxivId: `paper` is not a new-style id; nothing is fetched.
        ArxivHtmlNotFound: Neither site has HTML for the paper. A versioned id is only looked
            up on arxiv.org/html, since ar5iv cannot serve a particular version.
        ArxivError: Any other failure: a timeout, a network error, another HTTP error, or a
            body that cannot be decoded.
        ImportError: `render_svg=True` without PyMuPDF (the `paper-parser[svg]` extra); raised
            before anything is fetched.
    """
    match = _ARXIV_ID_RE.fullmatch(paper)
    if match is None:
        raise InvalidArxivId(f"Not a new-style arXiv id (2305.18290 or 2305.18290v3): {paper!r}")
    if render_svg:
        require_svg_extra()
    page, arxiv_id = _find_page(paper, match["base"], match["version"] is not None, timeout)
    result = convert(
        page.html, base_url=page.url, render_svg=render_svg, figure_prefix=figure_prefix
    )
    return ArxivConversion(
        markdown=result.markdown, figures=result.figures, arxiv_id=arxiv_id, url=page.url
    )
