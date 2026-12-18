import http.client
import io
import itertools
import math
import re
import socket
import sys
import urllib.error
import urllib.request
from collections.abc import Buffer
from email.message import Message
from pathlib import Path
from typing import Any, cast
from urllib.parse import urljoin

import pytest

import paper_parser
from paper_parser import ArxivError, ArxivHtmlNotFound, InvalidArxivId, _arxiv, convert_arxiv
from paper_parser._arxiv import _fetch, _Limits, _Page

_ARXIV = "https://arxiv.org/html/"
_AR5IV = "https://ar5iv.labs.arxiv.org/html/"
_TITLE_MD = "# A Synthetic Title"
_SNAPSHOTS = Path(__file__).parent / "snapshots"
_USER_AGENT = f"paper-parser/{paper_parser.__version__}"

# The fake monotonic clock starts here; `_limits()` gives a deadline 60 s later.
_START = 1000.0


def _arxiv_page_html(stamp: str | None, img_src: str = "x1.png", extra: str = "") -> str:
    """A synthetic page in the markup shape of arxiv.org/html (seen on arXiv 2402.18614v1).

    The version stamp sits in the infobox's top-right watermark, outside the document.
    """
    watermark = f'  <div id="watermark-tr">\n{stamp} [cs.LG] 29 Jul 2024</div>\n' if stamp else ""
    return (
        '<html><body><div class="ltx_page_main">\n<div id="infobox" class="infobox">\n'
        f'{watermark}</div><div class="ltx_page_content">\n<article class="ltx_document">\n'
        '<h1 class="ltx_title ltx_title_document">A Synthetic Title</h1>\n'
        f'<div class="ltx_para"><p class="ltx_p">One paragraph.</p></div>\n'
        f'<figure class="ltx_figure"><img src="{img_src}" alt="Plot"/></figure>\n{extra}'
        "</article></div></div></body></html>"
    )


# An inline SVG figure in LaTeXML's shape (<svg class="ltx_picture">), drawn synthetically.
_SVG_FIGURE = (
    '<figure class="ltx_figure"><svg class="ltx_picture" height="20" width="20" version="1.1" '
    'viewBox="0 0 20 20"><path d="M 0 0 L 20 20" stroke="#000000"></path></svg></figure>\n'
)


class _Clock:
    """Stands in for `_arxiv.monotonic`: time moves only when a test or a fake advances it."""

    def __init__(self) -> None:
        self.now = _START

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> _Clock:
    fake = _Clock()
    monkeypatch.setattr(_arxiv, "monotonic", fake)
    return fake


def _limits(
    timeout: float = 30.0,
    total_timeout: float = 60.0,
    max_bytes: int = 25_000_000,
    deadline: float = _START + 60.0,
) -> _Limits:
    return _Limits(
        timeout=timeout, total_timeout=total_timeout, max_bytes=max_bytes, deadline=deadline
    )


class _FakeFetch:
    """Stands in for `_arxiv._fetch`: answers each URL from a table and records every call."""

    def __init__(self, pages: dict[str, _Page | None]) -> None:
        self.pages = pages
        self.calls: list[tuple[str, _Limits]] = []

    def __call__(self, url: str, limits: _Limits) -> _Page | None:
        self.calls.append((url, limits))
        return self.pages[url]

    @property
    def urls(self) -> list[str]:
        return [url for url, _ in self.calls]


def _install_fetch(monkeypatch: pytest.MonkeyPatch, pages: dict[str, _Page | None]) -> _FakeFetch:
    fake = _FakeFetch(pages)
    monkeypatch.setattr(_arxiv, "_fetch", fake)
    return fake


# --- Ids --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "paper",
    [
        "arXiv:2305.18290",
        "hep-th/9711200",
        "https://arxiv.org/abs/2305.18290",
        "arxiv.org/html/2305.18290v3",
        " 2305.18290",
        "2305.18290 ",
        "2305.18290\n",
        "2305.18290v0",
        "2305.18290v01",
        "2305.18290v",
        "2305.18290V3",
        "2305.182",
        "2305.182901",
        "230.518290",
        "２３０５.18290",
        "",
    ],
)
def test_convert_arxiv_rejects_invalid_id_before_fetching(
    monkeypatch: pytest.MonkeyPatch, paper: str
) -> None:
    fake = _install_fetch(monkeypatch, {})

    with pytest.raises(InvalidArxivId, match=re.escape(repr(paper))):
        convert_arxiv(paper)
    assert fake.calls == []


@pytest.mark.parametrize("paper", ["0704.0001", "2305.18290", "2305.18290v3", "1501.00001v12"])
def test_convert_arxiv_fetches_arxiv_html_first_for_new_style_id(
    monkeypatch: pytest.MonkeyPatch, paper: str
) -> None:
    url = _ARXIV + paper
    fake = _install_fetch(monkeypatch, {url: _Page(url=url, html=_arxiv_page_html(None))})

    convert_arxiv(paper)

    assert fake.urls == [url]


def test_invalid_arxiv_id_is_both_arxiv_error_and_value_error() -> None:
    assert issubclass(InvalidArxivId, ArxivError)
    assert issubclass(InvalidArxivId, ValueError)
    assert issubclass(ArxivHtmlNotFound, ArxivError)


# --- arxiv.org/html ---------------------------------------------------------------------------


def test_convert_arxiv_reads_version_from_stamp_when_request_has_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290"
    html = _arxiv_page_html("arXiv:2305.18290v3", img_src="2305.18290v3/x1.png")
    fake = _install_fetch(monkeypatch, {url: _Page(url=url, html=html)})

    result = convert_arxiv("2305.18290")

    assert result.arxiv_id == "2305.18290v3"
    assert result.url == url
    assert result.markdown.startswith(_TITLE_MD)
    assert "![Plot](https://arxiv.org/html/2305.18290v3/x1.png)" in result.markdown
    assert [block.type for block in result.blocks] == ["heading", "paragraph", "figure"]
    assert "\n\n".join(block.markdown for block in result.blocks) == result.markdown
    assert result.figures == {}
    assert fake.urls == [url]


def test_convert_arxiv_keeps_requested_id_when_page_has_no_stamp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290"
    _install_fetch(monkeypatch, {url: _Page(url=url, html=_arxiv_page_html(None))})

    assert convert_arxiv("2305.18290").arxiv_id == "2305.18290"


def _with_base_href(html: str, href: str) -> str:
    """`html` with the `<base>` that older arxiv.org/html pages carry (arXiv 2503.23058)."""
    return html.replace("<html>", f'<html><head><base href="{href}"/></head>', 1)


def test_convert_arxiv_reads_version_from_base_href_when_page_has_no_stamp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290"
    html = _with_base_href(_arxiv_page_html(None), "/html/2305.18290v2/")
    _install_fetch(monkeypatch, {url: _Page(url=url, html=html)})

    result = convert_arxiv("2305.18290")

    assert result.arxiv_id == "2305.18290v2"
    assert result.url == url


def test_convert_arxiv_ignores_base_href_naming_another_paper(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290"
    html = _with_base_href(_arxiv_page_html(None), "/html/2305.18291v2/")
    _install_fetch(monkeypatch, {url: _Page(url=url, html=html)})

    assert convert_arxiv("2305.18290").arxiv_id == "2305.18290"


def test_convert_arxiv_reads_version_of_real_page_without_stamp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # arXiv 2503.23058v1 as arxiv.org/html serves it: no watermark, but
    # `<base href="/html/2503.23058v1/"/>`.
    url = _ARXIV + "2503.23058"
    html = (_SNAPSHOTS / "2503.23058v1" / "input.html").read_text(encoding="utf-8")
    _install_fetch(monkeypatch, {url: _Page(url=url, html=html)})

    assert convert_arxiv("2503.23058").arxiv_id == "2503.23058v1"


def test_convert_arxiv_ignores_stamp_naming_another_paper(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290"
    html = _arxiv_page_html("arXiv:2305.18291v2")
    _install_fetch(monkeypatch, {url: _Page(url=url, html=html)})

    assert convert_arxiv("2305.18290").arxiv_id == "2305.18290"


def test_convert_arxiv_returns_requested_version_when_request_has_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290v2"
    html = _arxiv_page_html("arXiv:2305.18290v2", img_src="2305.18290v2/x1.png")
    fake = _install_fetch(monkeypatch, {url: _Page(url=url, html=html)})

    result = convert_arxiv("2305.18290v2")

    assert result.arxiv_id == "2305.18290v2"
    assert result.url == url
    assert "![Plot](https://arxiv.org/html/2305.18290v2/x1.png)" in result.markdown
    assert fake.urls == [url]


def test_convert_arxiv_resolves_images_against_final_url_after_redirect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290"
    final_url = _ARXIV + "2305.18290v3/"
    html = _arxiv_page_html("arXiv:2305.18290v3")
    _install_fetch(monkeypatch, {url: _Page(url=final_url, html=html)})

    result = convert_arxiv("2305.18290")

    assert result.url == final_url
    assert "![Plot](https://arxiv.org/html/2305.18290v3/x1.png)" in result.markdown


@pytest.mark.parametrize(
    "final_url",
    [
        pytest.param("https://arxiv.org/abs/2305.18290", id="abs-page"),
        pytest.param("https://ar5iv.labs.arxiv.org/html/2305.18290", id="ar5iv"),
        pytest.param("https://arxiv.org/htmlx/2305.18290", id="prefix-lookalike"),
    ],
)
def test_convert_arxiv_raises_arxiv_error_when_arxiv_request_ends_outside_html(
    monkeypatch: pytest.MonkeyPatch, final_url: str
) -> None:
    url = _ARXIV + "2305.18290v3"
    fake = _install_fetch(monkeypatch, {url: _Page(url=final_url, html=_arxiv_page_html(None))})

    with pytest.raises(ArxivError) as excinfo:
        convert_arxiv("2305.18290v3")

    assert not isinstance(excinfo.value, ArxivHtmlNotFound)
    assert url in str(excinfo.value)
    assert final_url in str(excinfo.value)
    assert fake.urls == [url]


def test_convert_arxiv_falls_back_to_ar5iv_when_arxiv_request_ends_outside_html(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290"
    ar5iv_url = _AR5IV + "2305.18290"
    abs_page = _Page(url="https://arxiv.org/abs/2305.18290", html="<html><body>abs</body></html>")
    fake = _install_fetch(
        monkeypatch,
        {url: abs_page, ar5iv_url: _Page(url=ar5iv_url, html=_arxiv_page_html(None))},
    )

    result = convert_arxiv("2305.18290")

    assert result.url == ar5iv_url
    assert result.markdown.startswith(_TITLE_MD)
    assert fake.urls == [url, ar5iv_url]


# --- ar5iv fallback ---------------------------------------------------------------------------


def test_convert_arxiv_falls_back_to_ar5iv_when_arxiv_has_no_html(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ar5iv_url = _AR5IV + "2305.18290"
    # ar5iv pages state no version and link their assets root-relative (arXiv 1701.06639).
    html = _arxiv_page_html(None, img_src="/html/2305.18290/assets/x1.png")
    fake = _install_fetch(
        monkeypatch,
        {_ARXIV + "2305.18290": None, ar5iv_url: _Page(url=ar5iv_url, html=html)},
    )

    result = convert_arxiv("2305.18290")

    assert result.arxiv_id == "2305.18290"
    assert result.url == ar5iv_url
    assert "![Plot](https://ar5iv.labs.arxiv.org/html/2305.18290/assets/x1.png)" in (
        result.markdown
    )
    assert fake.urls == [_ARXIV + "2305.18290", ar5iv_url]


def test_convert_arxiv_raises_not_found_without_ar5iv_when_versioned_id_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290v9"
    fake = _install_fetch(monkeypatch, {url: None})

    with pytest.raises(ArxivHtmlNotFound) as excinfo:
        convert_arxiv("2305.18290v9")

    message = str(excinfo.value)
    assert "2305.18290v9" in message
    assert url in message
    assert "ar5iv" not in message
    assert fake.urls == [url]


@pytest.mark.parametrize(
    "ar5iv_answer",
    [
        pytest.param(None, id="404"),
        pytest.param(
            _Page(url="https://arxiv.org/abs/2611.00001", html="<html><body>abs</body></html>"),
            id="redirect-to-abs",
        ),
        pytest.param(
            _Page(
                url=_AR5IV + "2611.00001",
                html=f"<html><body><p>{_arxiv._AR5IV_NO_CONTENT_MARKER}</p></body></html>",
            ),
            id="no-content-page",
        ),
    ],
)
def test_convert_arxiv_raises_not_found_naming_both_urls_when_neither_site_has_it(
    monkeypatch: pytest.MonkeyPatch, ar5iv_answer: _Page | None
) -> None:
    arxiv_url = _ARXIV + "2611.00001"
    ar5iv_url = _AR5IV + "2611.00001"
    fake = _install_fetch(monkeypatch, {arxiv_url: None, ar5iv_url: ar5iv_answer})

    with pytest.raises(ArxivHtmlNotFound) as excinfo:
        convert_arxiv("2611.00001")

    message = str(excinfo.value)
    assert "2611.00001" in message
    assert arxiv_url in message
    assert ar5iv_url in message
    assert fake.urls == [arxiv_url, ar5iv_url]


# --- Passing options through ------------------------------------------------------------------


def test_convert_arxiv_passes_limits_and_one_deadline_to_every_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ar5iv_url = _AR5IV + "2305.18290"
    fake = _install_fetch(
        monkeypatch,
        {
            _ARXIV + "2305.18290": None,
            ar5iv_url: _Page(url=ar5iv_url, html=_arxiv_page_html(None)),
        },
    )

    convert_arxiv("2305.18290", timeout=5.0, total_timeout=20.0, max_bytes=1000)

    expected = _limits(timeout=5.0, total_timeout=20.0, max_bytes=1000, deadline=_START + 20.0)
    assert [limits for _, limits in fake.calls] == [expected, expected]


def test_convert_arxiv_uses_default_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    url = _ARXIV + "2305.18290"
    fake = _install_fetch(monkeypatch, {url: _Page(url=url, html=_arxiv_page_html(None))})

    convert_arxiv("2305.18290")

    assert fake.calls == [
        (url, _Limits(timeout=30.0, total_timeout=60.0, max_bytes=25_000_000, deadline=1060.0))
    ]


@pytest.mark.parametrize(
    ("name", "value"),
    [
        pytest.param("timeout", 0.0, id="timeout-zero"),
        pytest.param("timeout", -1.0, id="timeout-negative"),
        pytest.param("timeout", math.nan, id="timeout-nan"),
        pytest.param("timeout", math.inf, id="timeout-infinite"),
        pytest.param("total_timeout", 0.0, id="total-timeout-zero"),
        pytest.param("total_timeout", -60.0, id="total-timeout-negative"),
        pytest.param("total_timeout", math.inf, id="total-timeout-infinite"),
        pytest.param("max_bytes", 0, id="max-bytes-zero"),
        pytest.param("max_bytes", -1, id="max-bytes-negative"),
        pytest.param("max_bytes", math.inf, id="max-bytes-infinite"),
    ],
)
def test_convert_arxiv_rejects_non_positive_or_infinite_limit_before_fetching(
    monkeypatch: pytest.MonkeyPatch, name: str, value: float
) -> None:
    fake = _install_fetch(monkeypatch, {})
    options: dict[str, Any] = {name: value}

    expected = f"{name} must be a finite number > 0, got {value!r}"
    with pytest.raises(ValueError, match=re.escape(expected)):
        convert_arxiv("2305.18290", **options)
    assert fake.calls == []


@pytest.mark.parametrize(
    ("name", "value"),
    [
        pytest.param("timeout", 86_401.0, id="timeout"),
        # Too large for a socket timeout: `settimeout` would raise OverflowError.
        pytest.param("total_timeout", 1e10, id="total-timeout"),
    ],
)
def test_convert_arxiv_rejects_time_limit_over_one_day_before_fetching(
    monkeypatch: pytest.MonkeyPatch, name: str, value: float
) -> None:
    fake = _install_fetch(monkeypatch, {})
    options: dict[str, Any] = {name: value}

    with pytest.raises(
        ValueError, match=re.escape(f"{name} must be at most 86400 s, got {value!r}")
    ):
        convert_arxiv("2305.18290", **options)
    assert fake.calls == []


def test_convert_arxiv_accepts_time_limits_of_one_day(monkeypatch: pytest.MonkeyPatch) -> None:
    url = _ARXIV + "2305.18290"
    fake = _install_fetch(monkeypatch, {url: _Page(url=url, html=_arxiv_page_html(None))})

    convert_arxiv("2305.18290", timeout=86_400.0, total_timeout=86_400.0)

    assert fake.urls == [url]


def test_convert_arxiv_checks_id_before_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fetch(monkeypatch, {})

    with pytest.raises(InvalidArxivId):
        convert_arxiv("arXiv:2305.18290", timeout=0.0)


def test_convert_arxiv_checks_limits_before_svg_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "pymupdf", None)
    _install_fetch(monkeypatch, {})

    with pytest.raises(ValueError, match="max_bytes"):
        convert_arxiv("2305.18290", render_svg=True, max_bytes=0)


def test_convert_arxiv_renders_svg_figures_under_figure_prefix(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290"
    html = _arxiv_page_html(None, extra=_SVG_FIGURE)
    _install_fetch(monkeypatch, {url: _Page(url=url, html=html)})

    result = convert_arxiv("2305.18290", render_svg=True, figure_prefix="figures/")

    [(name, png)] = result.figures.items()
    assert png.startswith(b"\x89PNG")
    assert f"![Figure](figures/{name})" in result.markdown


def test_convert_arxiv_marks_svg_figures_unrendered_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290"
    html = _arxiv_page_html(None, extra=_SVG_FIGURE)
    _install_fetch(monkeypatch, {url: _Page(url=url, html=html)})

    result = convert_arxiv("2305.18290")

    assert result.figures == {}
    assert "*[Inline SVG figure not rendered]*" in result.markdown


def test_convert_arxiv_raises_import_error_before_fetching_when_svg_extra_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "pymupdf", None)
    fake = _install_fetch(monkeypatch, {})

    with pytest.raises(ImportError, match=r"paper-parser\[svg\]"):
        convert_arxiv("2305.18290", render_svg=True)
    assert fake.calls == []


# --- The wire, faked below the real _fetch ----------------------------------------------------


class _Wire(io.RawIOBase):
    """One connection's bytes as `http.client` reads them: the head at once, then the body.

    The body goes out at most `piece` bytes per read, and each body read takes `seconds` on
    `clock`, like a server that trickles its reply.
    """

    def __init__(
        self, head: bytes, body: bytes, piece: int, clock: _Clock | None, seconds: float
    ) -> None:
        super().__init__()
        self.head = head
        self.body = body
        self.piece = piece
        self.clock = clock
        self.seconds = seconds
        self.body_sent = 0

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: Buffer) -> int:
        view = memoryview(buffer)
        if self.head:
            data, self.head = self.head, b""
        else:
            if self.clock is not None:
                self.clock.advance(self.seconds)
            size = min(self.piece, len(view))
            data = self.body[self.body_sent : self.body_sent + size]
            self.body_sent += len(data)
        view[: len(data)] = data
        return len(data)


class _Socket:
    """Stands in for the socket `http.client` reads one response from."""

    def __init__(self, wire: _Wire) -> None:
        self.wire = wire

    def makefile(self, mode: str) -> io.BufferedReader:
        return io.BufferedReader(self.wire)


def _wire(
    body: bytes,
    *headers: str,
    status: str = "200 OK",
    piece: int = 65_536,
    clock: _Clock | None = None,
    seconds: float = 0.0,
) -> _Wire:
    head = "".join(f"{line}\r\n" for line in (f"HTTP/1.1 {status}", *headers)) + "\r\n"
    return _Wire(head.encode("latin-1"), body, piece, clock, seconds)


def _parse(wire: _Wire) -> http.client.HTTPResponse:
    """A real `HTTPResponse` read from `wire`, with its head parsed, as urllib returns it."""
    response = http.client.HTTPResponse(cast(socket.socket, _Socket(wire)))
    response.begin()
    return response


def _response(body: bytes, *headers: str) -> http.client.HTTPResponse:
    return _parse(_wire(body, *headers))


_HTML = "Content-Type: text/html; charset=utf-8"


def _html_response(body: bytes) -> http.client.HTTPResponse:
    return _response(body, _HTML, f"Content-Length: {len(body)}")


def _chunked(body: bytes, size: int) -> bytes:
    """`body` in HTTP/1.1 chunked transfer coding, `size` bytes per chunk."""
    chunks = [body[start : start + size] for start in range(0, len(body), size)]
    return b"".join(b"%x\r\n%s\r\n" % (len(chunk), chunk) for chunk in chunks) + b"0\r\n\r\n"


def _http_error(url: str, code: int, reason: str, body: bytes = b"") -> urllib.error.HTTPError:
    return urllib.error.HTTPError(url, code, reason, Message(), io.BytesIO(body))


def _redirect(url: str, location: str | None, code: int = 302) -> urllib.error.HTTPError:
    """A redirect as `_open` hands it back: an `HTTPError` carrying the response headers."""
    headers = Message()
    if location is not None:
        headers["Location"] = location
    return urllib.error.HTTPError(url, code, "Redirect", headers, io.BytesIO(b""))


_Answer = http.client.HTTPResponse | BaseException


class _FakeOpen:
    """Stands in for `_arxiv._open`, one hop: answers each URL from a table and records each hop.

    A hop to a URL in `elapse` takes that many seconds on `clock` before it answers.
    """

    def __init__(
        self, answers: dict[str, _Answer], clock: _Clock | None, elapse: dict[str, float]
    ) -> None:
        self.answers = answers
        self.clock = clock
        self.elapse = elapse
        self.calls: list[tuple[urllib.request.Request, float]] = []

    def __call__(self, request: urllib.request.Request, timeout: float) -> http.client.HTTPResponse:
        self.calls.append((request, timeout))
        if self.clock is not None:
            self.clock.advance(self.elapse.get(request.full_url, 0.0))
        answer = self.answers[request.full_url]
        if isinstance(answer, BaseException):
            raise answer
        return answer

    @property
    def urls(self) -> list[str]:
        return [request.full_url for request, _ in self.calls]


def _install_open(
    monkeypatch: pytest.MonkeyPatch,
    answers: dict[str, _Answer],
    clock: _Clock | None = None,
    elapse: dict[str, float] | None = None,
) -> _FakeOpen:
    fake = _FakeOpen(answers, clock, elapse or {})
    monkeypatch.setattr(_arxiv, "_open", fake)
    return fake


_URL = _ARXIV + "2305.18290"


# --- Failures other than "not found", through the real _fetch ---------------------------------


def _failures() -> list[object]:
    return [
        pytest.param(_http_error(_URL, 503, "Service Unavailable"), id="503"),
        pytest.param(_http_error(_URL, 403, "Forbidden"), id="403"),
        pytest.param(TimeoutError("timed out"), id="read-timeout"),
        pytest.param(urllib.error.URLError(TimeoutError("timed out")), id="connect-timeout"),
        pytest.param(urllib.error.URLError("Name or service not known"), id="url-error"),
        # A malformed response: an HTTPException that is not an OSError.
        pytest.param(http.client.BadStatusLine("garbage"), id="bad-status-line"),
    ]


_AR5IV_URL = _AR5IV + "2305.18290"


@pytest.mark.parametrize("failure", _failures())
def test_convert_arxiv_raises_arxiv_error_without_ar5iv_when_versioned_request_fails(
    monkeypatch: pytest.MonkeyPatch, failure: BaseException
) -> None:
    url = _ARXIV + "2305.18290v3"
    fake = _install_open(monkeypatch, {url: failure})

    with pytest.raises(ArxivError) as excinfo:
        convert_arxiv("2305.18290v3")

    assert not isinstance(excinfo.value, ArxivHtmlNotFound)
    assert excinfo.value.__cause__ is failure
    assert url in str(excinfo.value)
    assert fake.urls == [url]


@pytest.mark.parametrize("failure", _failures())
def test_convert_arxiv_falls_back_to_ar5iv_when_arxiv_request_fails(
    monkeypatch: pytest.MonkeyPatch, failure: BaseException
) -> None:
    page = _html_response(_arxiv_page_html(None).encode())
    fake = _install_open(monkeypatch, {_URL: failure, _AR5IV_URL: page})

    result = convert_arxiv("2305.18290")

    assert result.url == _AR5IV_URL
    assert result.arxiv_id == "2305.18290"
    assert result.markdown.startswith(_TITLE_MD)
    assert fake.urls == [_URL, _AR5IV_URL]


def test_convert_arxiv_falls_back_to_ar5iv_when_arxiv_body_is_over_max_bytes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    html = _arxiv_page_html(None).encode()
    fake = _install_open(
        monkeypatch,
        {_URL: _html_response(html + b" " * 1000), _AR5IV_URL: _html_response(html)},
    )

    result = convert_arxiv("2305.18290", max_bytes=len(html))

    assert result.url == _AR5IV_URL
    assert fake.urls == [_URL, _AR5IV_URL]


def _ar5iv_without_paper(kind: str) -> dict[str, _Answer]:
    """ar5iv's three answers for a paper it lacks, as `_open` hands them back."""
    abs_url = "https://arxiv.org/abs/2305.18290"
    no_content = f"<html><body><p>{_arxiv._AR5IV_NO_CONTENT_MARKER}</p></body></html>"
    answers: dict[str, dict[str, _Answer]] = {
        "404": {_AR5IV_URL: _http_error(_AR5IV_URL, 404, "Not Found")},
        "redirect-to-abs": {
            _AR5IV_URL: _redirect(_AR5IV_URL, abs_url, code=307),
            abs_url: _html_response(b"<html><body>abs</body></html>"),
        },
        "no-content-page": {_AR5IV_URL: _html_response(no_content.encode())},
    }
    return answers[kind]


@pytest.mark.parametrize("kind", ["404", "redirect-to-abs", "no-content-page"])
def test_convert_arxiv_raises_arxiv_error_not_not_found_when_arxiv_fails_and_ar5iv_lacks_paper(
    monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    failure = _http_error(_URL, 503, "Service Unavailable")
    _install_open(monkeypatch, {_URL: failure, **_ar5iv_without_paper(kind)})

    with pytest.raises(ArxivError) as excinfo:
        convert_arxiv("2305.18290")

    # arxiv.org never said it has no HTML, so this is not "not found".
    assert not isinstance(excinfo.value, ArxivHtmlNotFound)
    message = str(excinfo.value)
    assert _URL in message
    assert "503" in message
    assert _AR5IV_URL in message
    arxiv_error = excinfo.value.__cause__
    assert isinstance(arxiv_error, ArxivError)
    assert arxiv_error.__cause__ is failure


def test_convert_arxiv_raises_arxiv_error_naming_both_failures_when_both_sites_fail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    failure = _http_error(_URL, 503, "Service Unavailable")
    ar5iv_failure = _http_error(_AR5IV_URL, 502, "Bad Gateway")
    fake = _install_open(monkeypatch, {_URL: failure, _AR5IV_URL: ar5iv_failure})

    with pytest.raises(ArxivError) as excinfo:
        convert_arxiv("2305.18290")

    assert not isinstance(excinfo.value, ArxivHtmlNotFound)
    message = str(excinfo.value)
    assert _URL in message
    assert "503" in message
    assert _AR5IV_URL in message
    assert "502" in message
    arxiv_error = excinfo.value.__cause__
    assert isinstance(arxiv_error, ArxivError)
    assert arxiv_error.__cause__ is failure
    assert fake.urls == [_URL, _AR5IV_URL]


def test_convert_arxiv_does_not_open_ar5iv_when_failed_arxiv_request_used_all_the_time(
    monkeypatch: pytest.MonkeyPatch, clock: _Clock
) -> None:
    failure = _http_error(_URL, 503, "Service Unavailable")
    fake = _install_open(monkeypatch, {_URL: failure}, clock, elapse={_URL: 60.0})

    with pytest.raises(ArxivError) as excinfo:
        convert_arxiv("2305.18290")

    assert excinfo.value.__cause__ is failure
    assert _URL in str(excinfo.value)
    assert fake.urls == [_URL]


@pytest.mark.parametrize("failure", _failures())
def test_fetch_raises_arxiv_error_naming_url_and_cause(
    monkeypatch: pytest.MonkeyPatch, failure: BaseException
) -> None:
    _install_open(monkeypatch, {_URL: failure})

    with pytest.raises(ArxivError) as excinfo:
        _fetch(_URL, _limits())

    assert excinfo.value.__cause__ is failure
    assert _URL in str(excinfo.value)
    assert str(failure) in str(excinfo.value)


def test_fetch_returns_none_on_404(monkeypatch: pytest.MonkeyPatch) -> None:
    url = _ARXIV + "2305.18290v9"
    _install_open(
        monkeypatch, {url: _http_error(url, 404, "Not Found", b"No document for '2305.18290v9'")}
    )

    assert _fetch(url, _limits()) is None


def test_fetch_returns_none_on_404_after_redirect(monkeypatch: pytest.MonkeyPatch) -> None:
    target = _ARXIV + "2305.18290v9"
    _install_open(
        monkeypatch, {_URL: _redirect(_URL, target), target: _http_error(target, 404, "Not Found")}
    )

    assert _fetch(_URL, _limits()) is None


def test_fetch_returns_url_and_decoded_text(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_open(monkeypatch, {_URL: _html_response("<p>Café α</p>".encode())})

    assert _fetch(_URL, _limits()) == _Page(url=_URL, html="<p>Café α</p>")


def test_fetch_decodes_utf8_when_content_type_names_no_charset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_open(monkeypatch, {_URL: _response("<p>α</p>".encode(), "Content-Type: text/html")})

    page = _fetch(_URL, _limits())

    assert page is not None
    assert page.html == "<p>α</p>"


def test_fetch_decodes_with_charset_from_content_type(monkeypatch: pytest.MonkeyPatch) -> None:
    body = "<p>Café</p>".encode("iso-8859-1")
    _install_open(
        monkeypatch, {_URL: _response(body, "Content-Type: text/html; charset=iso-8859-1")}
    )

    page = _fetch(_URL, _limits())

    assert page is not None
    assert page.html == "<p>Café</p>"


@pytest.mark.parametrize(
    ("body", "content_type", "cause"),
    [
        pytest.param(
            b"<p>\xff\xfe</p>", "text/html; charset=utf-8", UnicodeDecodeError, id="bad-utf8"
        ),
        pytest.param(b"<p></p>", "text/html; charset=no-such-codec", LookupError, id="bad-charset"),
    ],
)
def test_fetch_raises_arxiv_error_when_body_cannot_be_decoded(
    monkeypatch: pytest.MonkeyPatch, body: bytes, content_type: str, cause: type[Exception]
) -> None:
    _install_open(monkeypatch, {_URL: _response(body, f"Content-Type: {content_type}")})

    with pytest.raises(ArxivError, match=re.escape(_URL)) as excinfo:
        _fetch(_URL, _limits())

    assert isinstance(excinfo.value.__cause__, cause)


# --- Redirects --------------------------------------------------------------------------------


@pytest.mark.parametrize("code", [301, 302, 303, 307, 308])
def test_fetch_follows_redirect_and_returns_final_url(
    monkeypatch: pytest.MonkeyPatch, code: int
) -> None:
    target = _ARXIV + "2305.18290v3/"
    _install_open(
        monkeypatch,
        {_URL: _redirect(_URL, target, code), target: _html_response(b"<p>v3</p>")},
    )

    assert _fetch(_URL, _limits()) == _Page(url=target, html="<p>v3</p>")


@pytest.mark.parametrize(
    ("location", "target"),
    [
        pytest.param("/html/2305.18290v3", _ARXIV + "2305.18290v3", id="root-relative"),
        pytest.param("2305.18290v3", _ARXIV + "2305.18290v3", id="path-relative"),
        pytest.param(
            "https://ARXIV.org/html/2305.18290v3",
            "https://ARXIV.org/html/2305.18290v3",
            id="host-case",
        ),
        pytest.param(
            "https://arxiv.org:443/html/2305.18290v3",
            "https://arxiv.org:443/html/2305.18290v3",
            id="port-443",
        ),
        pytest.param(
            "https://ar5iv.labs.arxiv.org/html/2305.18290",
            "https://ar5iv.labs.arxiv.org/html/2305.18290",
            id="ar5iv-host",
        ),
    ],
)
def test_fetch_follows_redirect_inside_allowlist(
    monkeypatch: pytest.MonkeyPatch, location: str, target: str
) -> None:
    fake = _install_open(
        monkeypatch, {_URL: _redirect(_URL, location), target: _html_response(b"<p>v3</p>")}
    )

    page = _fetch(_URL, _limits())

    assert page == _Page(url=target, html="<p>v3</p>")
    assert fake.urls == [_URL, target]


@pytest.mark.parametrize(
    "location",
    [
        pytest.param("https://evil.example/html/2305.18290", id="other-host"),
        pytest.param("http://arxiv.org/html/2305.18290", id="downgrade"),
        pytest.param("ftp://arxiv.org/html/2305.18290", id="other-scheme"),
        pytest.param("https://arxiv.org.evil.example/html/2305.18290", id="suffix-lookalike"),
        pytest.param("https://arxiv.org@evil.example/html/2305.18290", id="userinfo-lookalike"),
        pytest.param("https://user@arxiv.org/html/2305.18290", id="userinfo"),
        pytest.param("https://@arxiv.org/html/2305.18290", id="empty-userinfo"),
        pytest.param("https://arxiv.org:8443/html/2305.18290", id="other-port"),
        pytest.param("https://export.arxiv.org/html/2305.18290", id="subdomain"),
        pytest.param("//evil.example/html/2305.18290", id="scheme-relative"),
        pytest.param("https://arxiv.org/html/2305.18290é", id="non-ascii"),
    ],
)
def test_fetch_refuses_redirect_outside_allowlist(
    monkeypatch: pytest.MonkeyPatch, location: str
) -> None:
    target = urljoin(_URL, location)
    fake = _install_open(monkeypatch, {_URL: _redirect(_URL, location)})

    with pytest.raises(ArxivError) as excinfo:
        _fetch(_URL, _limits())

    assert not isinstance(excinfo.value, ArxivHtmlNotFound)
    assert _URL in str(excinfo.value)
    assert target in str(excinfo.value)
    assert fake.urls == [_URL]


def test_fetch_raises_arxiv_error_on_redirect_without_location(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install_open(monkeypatch, {_URL: _redirect(_URL, None)})

    with pytest.raises(ArxivError, match="Location") as excinfo:
        _fetch(_URL, _limits())

    assert _URL in str(excinfo.value)
    assert fake.urls == [_URL]


@pytest.mark.parametrize(
    "location",
    [
        pytest.param("https://arxiv.org:99999/html/2305.18290", id="port-out-of-range"),
        pytest.param("https://[arxiv.org/html/2305.18290", id="bad-ipv6-bracket"),
    ],
)
def test_fetch_raises_arxiv_error_on_unparseable_location(
    monkeypatch: pytest.MonkeyPatch, location: str
) -> None:
    fake = _install_open(monkeypatch, {_URL: _redirect(_URL, location)})

    with pytest.raises(ArxivError) as excinfo:
        _fetch(_URL, _limits())

    assert isinstance(excinfo.value.__cause__, ValueError)
    assert _URL in str(excinfo.value)
    assert location in str(excinfo.value)
    assert fake.urls == [_URL]


def _hops(count: int) -> list[str]:
    return [_URL] + [f"{_URL}v{hop}" for hop in range(1, count + 1)]


def test_fetch_follows_five_redirects(monkeypatch: pytest.MonkeyPatch) -> None:
    hops = _hops(5)
    answers: dict[str, _Answer] = {
        url: _redirect(url, target) for url, target in itertools.pairwise(hops)
    }
    answers[hops[-1]] = _html_response(b"<p>end</p>")
    fake = _install_open(monkeypatch, answers)

    assert _fetch(_URL, _limits()) == _Page(url=hops[-1], html="<p>end</p>")
    assert fake.urls == hops


def test_fetch_raises_arxiv_error_on_sixth_redirect(monkeypatch: pytest.MonkeyPatch) -> None:
    hops = _hops(6)
    answers: dict[str, _Answer] = {
        url: _redirect(url, target) for url, target in itertools.pairwise(hops)
    }
    fake = _install_open(monkeypatch, answers)

    with pytest.raises(ArxivError, match="redirects") as excinfo:
        _fetch(_URL, _limits())

    assert _URL in str(excinfo.value)
    assert fake.urls == hops[:-1]


def test_fetch_sends_user_agent_on_every_hop(monkeypatch: pytest.MonkeyPatch) -> None:
    target = _ARXIV + "2305.18290v3"
    fake = _install_open(
        monkeypatch, {_URL: _redirect(_URL, target), target: _html_response(b"<p></p>")}
    )

    _fetch(_URL, _limits())

    assert [request.get_header("User-agent") for request, _ in fake.calls] == [_USER_AGENT] * 2


def test_fetch_opens_each_hop_with_timeout_capped_by_time_left(
    monkeypatch: pytest.MonkeyPatch, clock: _Clock
) -> None:
    target = _ARXIV + "2305.18290v3"
    fake = _install_open(
        monkeypatch,
        {_URL: _redirect(_URL, target), target: _html_response(b"<p></p>")},
        clock,
        elapse={_URL: 50.0},
    )

    _fetch(_URL, _limits(timeout=30.0, deadline=_START + 60.0))

    assert [timeout for _, timeout in fake.calls] == [30.0, 10.0]


def test_convert_arxiv_raises_not_found_when_ar5iv_redirects_to_abs_page(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Real: ar5iv.labs.arxiv.org/html/2611.00001 answers 307 to https://arxiv.org/abs/2611.00001.
    arxiv_url = _ARXIV + "2611.00001"
    ar5iv_url = _AR5IV + "2611.00001"
    abs_url = "https://arxiv.org/abs/2611.00001"
    fake = _install_open(
        monkeypatch,
        {
            arxiv_url: _http_error(arxiv_url, 404, "Not Found", b"No HTML for '2611.00001'"),
            ar5iv_url: _redirect(ar5iv_url, abs_url, 307),
            abs_url: _html_response(b"<html><body>abs</body></html>"),
        },
    )

    with pytest.raises(ArxivHtmlNotFound):
        convert_arxiv("2611.00001")

    assert fake.urls == [arxiv_url, ar5iv_url, abs_url]


# --- Body size --------------------------------------------------------------------------------


def test_fetch_raises_arxiv_error_without_reading_when_content_length_exceeds_max_bytes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wire = _wire(b"x" * 101, _HTML, "Content-Length: 101")
    _install_open(monkeypatch, {_URL: _parse(wire)})

    with pytest.raises(ArxivError, match="max_bytes=100") as excinfo:
        _fetch(_URL, _limits(max_bytes=100))

    assert _URL in str(excinfo.value)
    assert wire.body_sent == 0


@pytest.mark.parametrize(
    ("body", "headers"),
    [
        pytest.param(b"x" * 1000, (_HTML,), id="no-content-length"),
        # A chunked response that also declares a length: http.client ignores the length.
        pytest.param(
            _chunked(b"x" * 1000, 10),
            (_HTML, "Transfer-Encoding: chunked", "Content-Length: 10"),
            id="chunked-lying-content-length",
        ),
    ],
)
def test_fetch_raises_arxiv_error_when_body_grows_past_max_bytes(
    monkeypatch: pytest.MonkeyPatch, body: bytes, headers: tuple[str, ...]
) -> None:
    wire = _wire(body, *headers, piece=10)
    _install_open(monkeypatch, {_URL: _parse(wire)})

    with pytest.raises(ArxivError, match="max_bytes=100") as excinfo:
        _fetch(_URL, _limits(max_bytes=100))

    assert _URL in str(excinfo.value)
    assert wire.body_sent < len(body)


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param((_HTML, "Content-Length: 100"), id="content-length"),
        pytest.param((_HTML,), id="no-content-length"),
    ],
)
def test_fetch_accepts_body_of_exactly_max_bytes(
    monkeypatch: pytest.MonkeyPatch, headers: tuple[str, ...]
) -> None:
    _install_open(monkeypatch, {_URL: _parse(_wire(b"x" * 100, *headers, piece=10))})

    assert _fetch(_URL, _limits(max_bytes=100)) == _Page(url=_URL, html="x" * 100)


def test_fetch_raises_arxiv_error_when_body_is_shorter_than_content_length(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_open(monkeypatch, {_URL: _response(b"x" * 60, _HTML, "Content-Length: 100")})

    with pytest.raises(ArxivError, match="truncated") as excinfo:
        _fetch(_URL, _limits())

    assert _URL in str(excinfo.value)


def test_fetch_raises_arxiv_error_when_chunked_body_breaks_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    body = _chunked(b"x" * 100, 50)[:30]
    _install_open(monkeypatch, {_URL: _response(body, _HTML, "Transfer-Encoding: chunked")})

    with pytest.raises(ArxivError) as excinfo:
        _fetch(_URL, _limits())

    assert isinstance(excinfo.value.__cause__, http.client.IncompleteRead)
    assert _URL in str(excinfo.value)


# --- Total time -------------------------------------------------------------------------------


def test_fetch_raises_arxiv_error_without_opening_when_no_time_is_left(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install_open(monkeypatch, {})

    with pytest.raises(ArxivError, match=re.escape("total_timeout=60.0")) as excinfo:
        _fetch(_URL, _limits(deadline=_START))

    assert _URL in str(excinfo.value)
    assert fake.calls == []


def test_convert_arxiv_raises_arxiv_error_when_total_time_runs_out_before_a_hop(
    monkeypatch: pytest.MonkeyPatch, clock: _Clock
) -> None:
    target = _ARXIV + "2305.18290v3"
    fake = _install_open(monkeypatch, {_URL: _redirect(_URL, target)}, clock, elapse={_URL: 60.0})

    with pytest.raises(ArxivError, match=re.escape("total_timeout=60.0")) as excinfo:
        convert_arxiv("2305.18290", total_timeout=60.0)

    assert not isinstance(excinfo.value, ArxivHtmlNotFound)
    assert target in str(excinfo.value)
    assert fake.urls == [_URL]


def test_convert_arxiv_raises_arxiv_error_when_total_time_runs_out_mid_body(
    monkeypatch: pytest.MonkeyPatch, clock: _Clock
) -> None:
    body = b"x" * 100
    wire = _wire(body, _HTML, piece=10, clock=clock, seconds=1.0)
    _install_open(monkeypatch, {_URL: _parse(wire)})

    with pytest.raises(ArxivError, match=re.escape("total_timeout=5.0")) as excinfo:
        convert_arxiv("2305.18290", total_timeout=5.0)

    assert not isinstance(excinfo.value, ArxivHtmlNotFound)
    assert _URL in str(excinfo.value)
    assert wire.body_sent < len(body)


def test_fetch_raises_arxiv_error_when_chunked_body_ends_after_the_deadline(
    monkeypatch: pytest.MonkeyPatch, clock: _Clock
) -> None:
    # One byte a second: the data is complete at 8 s, in time, but the last-chunk line and the
    # empty trailer that end the body only at 15 s. A late body is never returned as a page.
    wire = _wire(
        _chunked(b"hello", 5),
        _HTML,
        "Transfer-Encoding: chunked",
        piece=1,
        clock=clock,
        seconds=1.0,
    )
    _install_open(monkeypatch, {_URL: _parse(wire)})

    with pytest.raises(ArxivError, match=re.escape("total_timeout=10.0")) as excinfo:
        _fetch(_URL, _limits(total_timeout=10.0, deadline=_START + 10.0))

    assert _URL in str(excinfo.value)
    assert clock.now == _START + 15.0


def test_convert_arxiv_raises_arxiv_error_when_total_time_runs_out_in_ar5iv_request(
    monkeypatch: pytest.MonkeyPatch, clock: _Clock
) -> None:
    ar5iv_url = _AR5IV + "2305.18290"
    body = b"x" * 100
    wire = _wire(body, _HTML, piece=10, clock=clock, seconds=1.0)
    fake = _install_open(
        monkeypatch,
        {_URL: _http_error(_URL, 404, "Not Found"), ar5iv_url: _parse(wire)},
        clock,
        elapse={_URL: 58.0},
    )

    with pytest.raises(ArxivError, match=re.escape("total_timeout=60.0")) as excinfo:
        convert_arxiv("2305.18290")

    assert not isinstance(excinfo.value, ArxivHtmlNotFound)
    assert ar5iv_url in str(excinfo.value)
    assert [(request.full_url, timeout) for request, timeout in fake.calls] == [
        (_URL, 30.0),
        (ar5iv_url, 2.0),
    ]
    assert wire.body_sent < len(body)


def test_convert_arxiv_does_not_open_ar5iv_when_arxiv_used_all_the_time(
    monkeypatch: pytest.MonkeyPatch, clock: _Clock
) -> None:
    ar5iv_url = _AR5IV + "2305.18290"
    fake = _install_open(
        monkeypatch, {_URL: _http_error(_URL, 404, "Not Found")}, clock, elapse={_URL: 60.0}
    )

    with pytest.raises(ArxivError, match=re.escape("total_timeout=60.0")) as excinfo:
        convert_arxiv("2305.18290")

    assert not isinstance(excinfo.value, ArxivHtmlNotFound)
    assert ar5iv_url in str(excinfo.value)
    assert fake.urls == [_URL]


# --- The single hop, through urllib's real opener ---------------------------------------------


def _install_https(monkeypatch: pytest.MonkeyPatch, wire: _Wire) -> list[urllib.request.Request]:
    """Replace the socket work of urllib's HTTPS handler with `wire`; record each request."""
    requests: list[urllib.request.Request] = []

    def https_open(
        handler: urllib.request.HTTPSHandler, request: urllib.request.Request
    ) -> http.client.HTTPResponse:
        requests.append(request)
        return _parse(wire)

    monkeypatch.setattr(urllib.request.HTTPSHandler, "https_open", https_open)
    return requests


def _request() -> urllib.request.Request:
    return urllib.request.Request(_URL)  # noqa: S310  # a constant https URL; the socket is faked


@pytest.mark.parametrize("code", [301, 302, 303, 307, 308])
def test_open_hands_redirect_back_unfollowed_as_http_error(
    monkeypatch: pytest.MonkeyPatch, code: int
) -> None:
    location = "https://arxiv.org/abs/2305.18290"
    requests = _install_https(
        monkeypatch, _wire(b"", f"Location: {location}", status=f"{code} Redirect")
    )

    with pytest.raises(urllib.error.HTTPError) as excinfo:
        _arxiv._open(_request(), 5.0)
    excinfo.value.close()

    assert excinfo.value.code == code
    assert excinfo.value.headers["Location"] == location
    assert [request.full_url for request in requests] == [_URL]


def test_open_hands_back_redirect_with_malformed_location(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # urllib's own redirect handler parses this Location itself and raises ValueError.
    location = "https://[arxiv.org/html/2305.18290"
    _install_https(monkeypatch, _wire(b"", f"Location: {location}", status="302 Found"))

    with pytest.raises(urllib.error.HTTPError) as excinfo:
        _arxiv._open(_request(), 5.0)
    excinfo.value.close()

    assert excinfo.value.headers["Location"] == location


def test_open_passes_timeout_to_the_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = _install_https(monkeypatch, _wire(b"<p></p>", _HTML))

    with _arxiv._open(_request(), 7.5) as reply:
        assert reply.read() == b"<p></p>"

    assert [request.timeout for request in requests] == [7.5]


def test_convert_arxiv_forwards_link_internal_refs(monkeypatch: pytest.MonkeyPatch) -> None:
    extra = (
        '<p class="ltx_p">See <cite class="ltx_cite"><a href="#bib.1" '
        'class="ltx_ref">Author (2024)</a></cite>.</p>\n'
        '<section id="bib" class="ltx_bibliography"><ul class="ltx_biblist">'
        '<li id="bib.1" class="ltx_bibitem"><span class="ltx_tag ltx_tag_bibitem">[1]</span>'
        '<span class="ltx_bibblock">Author, 2024.</span></li></ul></section>\n'
    )
    html = _arxiv_page_html("arXiv:2305.18290v3", extra=extra)
    _install_fetch(monkeypatch, {f"{_ARXIV}2305.18290v3": _Page(f"{_ARXIV}2305.18290v3", html)})

    plain = convert_arxiv("2305.18290v3")
    linked = convert_arxiv("2305.18290v3", link_internal_refs=True)

    assert "See Author (2024)." in plain.markdown
    assert "#bib.1" not in plain.markdown
    assert "See [Author (2024)](#bib.1)." in linked.markdown
    assert linked.blocks[-1].entry_ids == ("bib.1",)
