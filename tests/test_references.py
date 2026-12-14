from support import read_fixture

from paper_parser import convert


def test_convert_renders_numeric_bibliography_as_references_list() -> None:
    md = convert(read_fixture("arxiv_latexml_bibliography.html")).markdown

    assert (
        "## References\n\n"
        "- [13] Jacob Devlin, Ming-Wei Chang, Kenton Lee, and Kristina Toutanova. "
        "BERT: Pre-training of deep bidirectional transformers for language understanding. "
        "In NAACL, 2019.\n"
        "- [34] A. Ramesh, Mikhail Pavlov, Gabriel Goh, Scott Gray, Chelsea Voss, Alec Radford, "
        "Mark Chen, and Ilya Sutskever. Zero-shot text-to-image generation. "
        "ArXiv, abs/2102.12092, 2021."
    ) in md
    # The bibliography stays at its document position: after the body, before the appendix.
    assert md.index("Visual tokens make masked") < md.index("## References")
    assert md.index("## References") < md.index("Appendix A Architecture Variants")
    # Inline citations keep their numeric form, so "[34]" resolves against the list.
    assert "Following [34], we use the image tokenizer learned by dVAE." in md


def test_convert_bibliography_adds_only_the_references_block() -> None:
    html = read_fixture("arxiv_latexml_bibliography.html")
    bib_start = html.index('<section id="bib"')
    bib_end = html.index("</section>", bib_start) + len("</section>")
    html_without_bibliography = html[:bib_start] + html[bib_end:]

    md = convert(html).markdown
    references = md[md.index("## References") : md.index("## Appendix A")]

    # Everything outside the References block, the appendix after it included, stays the same.
    assert md.replace(references, "") == convert(html_without_bibliography).markdown
