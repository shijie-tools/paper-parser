import http.client
import io
import re
import sys
import urllib.error
import urllib.request
from email.message import Message
from urllib.response import addinfourl

import pytest

import paper_parser
from paper_parser import ArxivError, ArxivHtmlNotFound, InvalidArxivId, _arxiv, convert_arxiv
from paper_parser._arxiv import _fetch, _Page

_ARXIV = "https://arxiv.org/html/"
_AR5IV = "https://ar5iv.labs.arxiv.org/html/"
_TITLE_MD = "# A Synthetic Title"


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


class _FakeFetch:
    """Stands in for `_arxiv._fetch`: answers each URL from a table and records every call."""

    def __init__(self, pages: dict[str, _Page | None]) -> None:
        self.pages = pages
        self.calls: list[tuple[str, float]] = []

    def __call__(self, url: str, timeout: float) -> _Page | None:
        self.calls.append((url, timeout))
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
    assert result.figures == {}
    assert fake.urls == [url]


def test_convert_arxiv_keeps_requested_id_when_page_has_no_stamp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290"
    _install_fetch(monkeypatch, {url: _Page(url=url, html=_arxiv_page_html(None))})

    assert convert_arxiv("2305.18290").arxiv_id == "2305.18290"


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


def test_convert_arxiv_passes_timeout_to_every_request(monkeypatch: pytest.MonkeyPatch) -> None:
    ar5iv_url = _AR5IV + "2305.18290"
    fake = _install_fetch(
        monkeypatch,
        {
            _ARXIV + "2305.18290": None,
            ar5iv_url: _Page(url=ar5iv_url, html=_arxiv_page_html(None)),
        },
    )

    convert_arxiv("2305.18290", timeout=5.0)

    assert [timeout for _, timeout in fake.calls] == [5.0, 5.0]


def test_convert_arxiv_uses_thirty_second_timeout_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = _ARXIV + "2305.18290"
    fake = _install_fetch(monkeypatch, {url: _Page(url=url, html=_arxiv_page_html(None))})

    convert_arxiv("2305.18290")

    assert fake.calls == [(url, 30.0)]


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


# --- Failures other than "not found", through the real _fetch ---------------------------------


class _FakeUrlopen:
    """Stands in for `urllib.request.urlopen`: answers or fails each call and records it."""

    def __init__(self, answer: addinfourl | BaseException) -> None:
        self.answer = answer
        self.calls: list[tuple[urllib.request.Request, float]] = []

    def __call__(self, request: urllib.request.Request, *, timeout: float) -> addinfourl:
        self.calls.append((request, timeout))
        if isinstance(self.answer, BaseException):
            raise self.answer
        return self.answer


def _install_urlopen(
    monkeypatch: pytest.MonkeyPatch, answer: addinfourl | BaseException
) -> _FakeUrlopen:
    fake = _FakeUrlopen(answer)
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    return fake


def _response(
    url: str, body: bytes, content_type: str | None = "text/html; charset=utf-8"
) -> addinfourl:
    headers = Message()
    if content_type is not None:
        headers["Content-Type"] = content_type
    return addinfourl(io.BytesIO(body), headers, url, code=200)


def _http_error(url: str, code: int, reason: str, body: bytes = b"") -> urllib.error.HTTPError:
    return urllib.error.HTTPError(url, code, reason, Message(), io.BytesIO(body))


_URL = _ARXIV + "2305.18290"


def _failures() -> list[object]:
    return [
        pytest.param(_http_error(_URL, 503, "Service Unavailable"), id="503"),
        pytest.param(_http_error(_URL, 403, "Forbidden"), id="403"),
        pytest.param(TimeoutError("timed out"), id="read-timeout"),
        pytest.param(urllib.error.URLError(TimeoutError("timed out")), id="connect-timeout"),
        pytest.param(urllib.error.URLError("Name or service not known"), id="url-error"),
        # A truncated body: an HTTPException that is not an OSError.
        pytest.param(http.client.IncompleteRead(b"abc", 100), id="incomplete-read"),
    ]


@pytest.mark.parametrize("failure", _failures())
def test_convert_arxiv_raises_arxiv_error_without_ar5iv_on_other_failures(
    monkeypatch: pytest.MonkeyPatch, failure: BaseException
) -> None:
    fake = _install_urlopen(monkeypatch, failure)

    with pytest.raises(ArxivError) as excinfo:
        convert_arxiv("2305.18290")

    assert not isinstance(excinfo.value, ArxivHtmlNotFound)
    assert excinfo.value.__cause__ is failure
    assert _URL in str(excinfo.value)
    assert [request.full_url for request, _ in fake.calls] == [_URL]


@pytest.mark.parametrize("failure", _failures())
def test_fetch_raises_arxiv_error_naming_url_and_cause(
    monkeypatch: pytest.MonkeyPatch, failure: BaseException
) -> None:
    _install_urlopen(monkeypatch, failure)

    with pytest.raises(ArxivError) as excinfo:
        _fetch(_URL, timeout=30.0)

    assert excinfo.value.__cause__ is failure
    assert _URL in str(excinfo.value)
    assert str(failure) in str(excinfo.value)


def test_fetch_returns_none_on_404(monkeypatch: pytest.MonkeyPatch) -> None:
    url = _ARXIV + "2305.18290v9"
    _install_urlopen(
        monkeypatch, _http_error(url, 404, "Not Found", b"No document for '2305.18290v9'")
    )

    assert _fetch(url, timeout=30.0) is None


def test_fetch_sends_user_agent_and_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _install_urlopen(monkeypatch, _response(_URL, b"<html></html>"))

    _fetch(_URL, timeout=7.5)

    [(request, timeout)] = fake.calls
    assert request.full_url == _URL
    assert request.get_header("User-agent") == f"paper-parser/{paper_parser.__version__}"
    assert timeout == 7.5


def test_fetch_returns_final_url_and_decoded_text(monkeypatch: pytest.MonkeyPatch) -> None:
    final_url = _ARXIV + "2305.18290v3/"
    _install_urlopen(monkeypatch, _response(final_url, "<p>Café α</p>".encode()))

    assert _fetch(_URL, timeout=30.0) == _Page(url=final_url, html="<p>Café α</p>")


def test_fetch_decodes_utf8_when_content_type_names_no_charset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_urlopen(monkeypatch, _response(_URL, "<p>α</p>".encode(), content_type="text/html"))

    page = _fetch(_URL, timeout=30.0)

    assert page is not None
    assert page.html == "<p>α</p>"


def test_fetch_decodes_with_charset_from_content_type(monkeypatch: pytest.MonkeyPatch) -> None:
    body = "<p>Café</p>".encode("iso-8859-1")
    _install_urlopen(monkeypatch, _response(_URL, body, "text/html; charset=iso-8859-1"))

    page = _fetch(_URL, timeout=30.0)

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
    _install_urlopen(monkeypatch, _response(_URL, body, content_type))

    with pytest.raises(ArxivError, match=re.escape(_URL)) as excinfo:
        _fetch(_URL, timeout=30.0)

    assert isinstance(excinfo.value.__cause__, cause)
