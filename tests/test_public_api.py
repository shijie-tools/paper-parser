import inspect

import paper_parser

# The agreed public API. Changing it needs the user's confirmation and a CHANGELOG entry.
EXPECTED_PUBLIC_API = [
    "ArxivConversion",
    "ArxivError",
    "ArxivHtmlNotFound",
    "Block",
    "Conversion",
    "InvalidArxivId",
    "convert",
    "convert_arxiv",
]


def test_public_api_exports_exactly_the_agreed_names() -> None:
    assert paper_parser.__all__ == EXPECTED_PUBLIC_API


def test_public_api_documents_every_exported_callable() -> None:
    exported = {name: getattr(paper_parser, name) for name in paper_parser.__all__}
    undocumented = [
        name for name, obj in exported.items() if callable(obj) and not inspect.getdoc(obj)
    ]
    assert undocumented == []
