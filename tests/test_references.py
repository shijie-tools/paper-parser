from support import read_fixture

from paper_parser import convert


def test_convert_drops_paragraphs_of_only_citations() -> None:
    # LaTeXML renders a \\nocite list as a paragraph of bare reference numbers; a paragraph with
    # citations among its words stays.
    html = """
    <html><body><article class="ltx_document">
      <div class="ltx_para"><p class="ltx_p">Leaves stay attached to their stems.</p></div>
      <div class="ltx_para"><p class="ltx_p"><cite class="ltx_cite"><a class="ltx_ref">9</a
        ></cite><cite class="ltx_cite"><a class="ltx_ref">31</a></cite>
        <cite class="ltx_cite"><a class="ltx_ref">5</a></cite></p></div>
      <div class="ltx_para"><p class="ltx_p">As shown in <cite class="ltx_cite"><a
        class="ltx_ref">Moreau et al., 2015</a></cite>.</p></div>
    </article></body></html>
    """
    md = convert(html).markdown

    assert md == "Leaves stay attached to their stems.\n\nAs shown in Moreau et al., 2015."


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


def test_convert_renders_author_year_bibliography_tags() -> None:
    html = """
    <html><body><article class="ltx_document">
      <section class="ltx_section"><h2 class="ltx_title">1 Introduction</h2>
        <p class="ltx_p">Queues <cite class="ltx_cite ltx_citemacro_citep">(<a
        href="#bib.bib8" class="ltx_ref">Mora et al., 2014</a>)</cite> grow.</p>
      </section>
      <section id="bib" class="ltx_bibliography">
        <h2 class="ltx_title ltx_title_bibliography">References</h2>
        <ul class="ltx_biblist">
          <li id="bib.bib7" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Lind et al. (2016)</span>
            <span class="ltx_bibblock">
            Lind, K., Okafor, B., and
            Sato, R.
            </span>
            <span class="ltx_bibblock">tidepool: A small, testable library for queue simulation.
            </span>
            <span class="ltx_bibblock">In <em class="ltx_emph ltx_font_italic">SimCon 2016,
            Tools Track</em>, pp. 12–19, 2016.
            </span>
            <span class="ltx_bibblock">URL <a href="https://example.org/tidepool/2016"
            class="ltx_ref ltx_url">https://example.org/tidepool/2016</a>.
            </span></li>
          <li id="bib.bib8" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Mora et al. (2014)</span>
            <span class="ltx_bibblock">Mora, H. et al.</span><span
            class="ltx_bibblock">Notes on sparse queues.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html).markdown

    assert md.endswith(
        "## References\n\n"
        "- Lind et al. (2016) Lind, K., Okafor, B., and Sato, R. "
        "tidepool: A small, testable library for queue simulation. "
        "In *SimCon 2016, Tools Track*, pp. 12–19, 2016. "
        "URL https://example.org/tidepool/2016.\n"
        "- Mora et al. (2014) Mora, H. et al. Notes on sparse queues."
    )
    assert "Queues (Mora et al., 2014) grow." in md


def test_convert_bibliography_adds_only_the_references_block() -> None:
    html = read_fixture("arxiv_latexml_bibliography.html")
    bib_start = html.index('<section id="bib"')
    bib_end = html.index("</section>", bib_start) + len("</section>")
    html_without_bibliography = html[:bib_start] + html[bib_end:]

    md = convert(html).markdown
    references = md[md.index("## References") : md.index("## Appendix A")]

    # Everything outside the References block, the appendix after it included, stays the same.
    assert md.replace(references, "") == convert(html_without_bibliography).markdown


def test_convert_strips_bibliography_cited_by_backrefs() -> None:
    # LaTeXML appends a `ltx_bib_cited` span of internal backref links to each bibliography item
    # (arXiv 2602.00735v1, 2605.01940v1, 2512.14480); body text mentioning "Cited by:" stays.
    html = """
    <html><body><article class="ltx_document">
      <div class="ltx_para"><p class="ltx_p">Cited by: standard prose stays intact.</p></div>
      <section id="bib" class="ltx_bibliography">
        <h2 class="ltx_title ltx_title_bibliography">References</h2>
        <ul class="ltx_biblist">
          <li id="bib.bib1" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">[18]</span>
            <span class="ltx_bibblock">S. Y. Gadre et al. DataComp, 2023.
            </span>
            <span class="ltx_bibblock ltx_bib_cited">Cited by: <a href="#S1.p2.1"
              class="ltx_ref"><span class="ltx_text ltx_ref_tag">§1</span></a>,
              <a href="#S1.p2.2" class="ltx_ref"><span class="ltx_text ltx_ref_tag">§1</span></a>,
              <a href="#S4.T1" class="ltx_ref"><span
                class="ltx_text ltx_ref_tag">Table 1</span></a>.
            </span></li>
          <li id="bib.bib2" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">[19]</span>
            <span class="ltx_bibblock">A. Radford et al. Learning transferable visual models, 2021.
            </span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html).markdown

    assert md == (
        "Cited by: standard prose stays intact.\n\n"
        "## References\n\n"
        "- [18] S. Y. Gadre et al. DataComp, 2023.\n"
        "- [19] A. Radford et al. Learning transferable visual models, 2021."
    )
