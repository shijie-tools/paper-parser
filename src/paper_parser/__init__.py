"""Convert LaTeXML-generated paper HTML into Markdown."""

from importlib.metadata import version

from paper_parser._arxiv import (
    ArxivConversion,
    ArxivError,
    ArxivHtmlNotFound,
    InvalidArxivId,
    convert_arxiv,
)
from paper_parser._blocks import Block
from paper_parser._convert import Conversion, convert

__version__ = version("paper-parser")

__all__ = [
    "ArxivConversion",
    "ArxivError",
    "ArxivHtmlNotFound",
    "Block",
    "Conversion",
    "InvalidArxivId",
    "convert",
    "convert_arxiv",
]
