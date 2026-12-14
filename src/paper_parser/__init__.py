"""Convert LaTeXML-generated paper HTML into Markdown."""

from importlib.metadata import version

from paper_parser._convert import Conversion, convert

__version__ = version("paper-parser")

__all__ = ["Conversion", "convert"]
