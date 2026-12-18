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
    html = read_fixture("arxiv_latexml_bibliography.html")
    md = convert(html).markdown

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
    # Inline citations stay plain text.
    assert "Masked language modeling [13] works well for text." in md
    assert "Following [34], we use the image tokenizer learned by dVAE." in md
    assert "#ref-" not in md


def test_convert_renders_author_year_bibliography_without_duplicate_tags() -> None:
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
        "- Lind, K., Okafor, B., and Sato, R. "
        "tidepool: A small, testable library for queue simulation. "
        "In *SimCon 2016, Tools Track*, pp. 12–19, 2016. "
        "URL https://example.org/tidepool/2016.\n"
        "- Mora et al. (2014) Mora, H. et al. Notes on sparse queues."
    )
    assert "Queues (Mora et al., 2014) grow." in md


def test_convert_drops_redundant_author_year_bibitem_tags() -> None:
    # Natbib author-year entries (e.g. arXiv 2205.07459v1, 2505.23833v1, 2503.23058v1) repeat the
    # leading surname in `ltx_tag_bibitem` and the immediately following `ltx_bibblock`.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">See <cite class="ltx_cite"><a href="#bib.bib3"
        class="ltx_ref">Bunke and Shearer (1998)</a>; <a href="#bib.bib1"
        class="ltx_ref">Akhbardeh et al. (2021)</a>; <a href="#bib.bib4"
        class="ltx_ref">Žižka (2024a)</a></cite>.</p>
      <section id="bib" class="ltx_bibliography">
        <h2 class="ltx_title ltx_title_bibliography">References</h2>
        <ul class="ltx_biblist">
          <li id="bib.bib1" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Akhbardeh et al. (2021)</span><span
            class="ltx_bibblock">Akhbardeh, F., Arkhangorodsky, A., et al. Findings, 2021.</span>
          </li>
          <li id="bib.bib2" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">d’Avila Garcez &amp; Lamb (2020)</span>
            <span class="ltx_bibblock">d'Avila Garcez, A. and Lamb, L. C., 2020.</span></li>
          <li id="bib.bib3" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Bunke and Shearer [1998]</span>
            <span class="ltx_bibblock">BUNKE, H., Shearer, K., 1998.</span></li>
          <li id="bib.bib4" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Žižka [2024a]</span>
            <span class="ltx_bibblock">Žižka, J., 2024a.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html).markdown
    assert md.endswith(
        "## References\n\n"
        "- Akhbardeh, F., Arkhangorodsky, A., et al. Findings, 2021.\n"
        "- d'Avila Garcez, A. and Lamb, L. C., 2020.\n"
        "- BUNKE, H., Shearer, K., 1998.\n"
        "- Žižka, J., 2024a."
    )


def test_convert_drops_redundant_firstname_surname_author_year_bibitem_tags() -> None:
    # ACL/EMNLP/NAACL natbib entries (e.g. arXiv 2012.15671v5 #bib, 2402.19173v1) put authors in
    # "Firstname Surname" order in `ltx_bibblock`, while `ltx_tag_bibitem` leads with the surname
    # (including hyphenated, accented, and multi-word surnames). Omit the tag when the surname
    # ends the first-author segment and the tag's year also appears in the entry body.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">See <cite class="ltx_cite"><a href="#bib.bib3"
        class="ltx_ref">Costa-jussà and Fonollosa (2016)</a>; <a href="#bib.bib1"
        class="ltx_ref">Al-Rfou et al. (2019)</a>; <a href="#bib.bib4"
        class="ltx_ref">Ben Allal et al. (2023)</a></cite>.</p>
      <section id="bib" class="ltx_bibliography">
        <h2 class="ltx_title ltx_title_bibliography">References</h2>
        <ul class="ltx_biblist">
          <li id="bib.bib1" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Al-Rfou et al. (2019)</span>
            <span class="ltx_bibblock">Rami Al-Rfou, Dokook Choe, Noah Constant, Mandy Guo, and
            Llion Jones. 2019. Character-level language modeling.</span></li>
          <li id="bib.bib2" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Gage (1994)</span>
            <span class="ltx_bibblock">Philip Gage. 1994. A new algorithm for data compression.
            </span></li>
          <li id="bib.bib3" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Costa-jussà and Fonollosa (2016)</span>
            <span class="ltx_bibblock">Marta R. Costa-jussà and José A. R. Fonollosa.</span>
            <span class="ltx_bibblock">2016. Character-based neural machine translation.</span></li>
          <li id="bib.bib4" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Ben Allal et al. (2023)</span>
            <span class="ltx_bibblock">Loubna Ben Allal, Raymond Li, and Harm de Vries.</span>
            <span class="ltx_bibblock">SantaCoder, 2023.</span></li>
          <li id="bib.bib5" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Shen et al., 2024</span>
            <span class="ltx_bibblock">J. Shen et al., 2024. Scaling laws.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html).markdown
    assert md.endswith(
        "## References\n\n"
        "- Rami Al-Rfou, Dokook Choe, Noah Constant, Mandy Guo, and Llion Jones. 2019. "
        "Character-level language modeling.\n"
        "- Philip Gage. 1994. A new algorithm for data compression.\n"
        "- Marta R. Costa-jussà and José A. R. Fonollosa. 2016. "
        "Character-based neural machine translation.\n"
        "- Loubna Ben Allal, Raymond Li, and Harm de Vries. SantaCoder, 2023.\n"
        "- J. Shen et al., 2024. Scaling laws."
    )


def test_convert_keeps_numeric_key_and_mismatched_bibitem_tags() -> None:
    html = """
    <html><body><article class="ltx_document">
      <section id="bib" class="ltx_bibliography">
        <h2 class="ltx_title ltx_title_bibliography">References</h2>
        <ul class="ltx_biblist">
          <li id="bib.bib1" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">[1]</span>
            <span class="ltx_bibblock">Alpha, A., 2020.</span></li>
          <li id="bib.bib2" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">1.</span>
            <span class="ltx_bibblock">Beta, B., 2021.</span></li>
          <li id="bib.bib3" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">[Vaswani+17]</span>
            <span class="ltx_bibblock">Ashish Vaswani, 2017.</span></li>
          <li id="bib.bib4" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">[Smith, 2020]</span>
            <span class="ltx_bibblock">Smith, A., 2020.</span></li>
          <li id="bib.bib5" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">2024.</span>
            <span class="ltx_bibblock">2024 Report.</span></li>
          <li id="bib.bib6" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Alpha (n.d.)</span>
            <span class="ltx_bibblock">Alpha, A., 2020.</span></li>
          <li id="bib.bib7" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Collino and Monk (1998)</span>
            <span class="ltx_bibblock">F. Collino and P. Monk</span>
            <span class="ltx_bibblock">The perfectly matched layer.</span></li>
          <li id="bib.bib8" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Ahmad et al. (2021)</span>
            <span class="ltx_bibblock">Wasi Uddin Ahmad, et al., 2022.</span></li>
          <li id="bib.bib9" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Custom (2020)</span>
            <span class="ltx_bibblock">J. Bao and L. Gu, 2020.</span></li>
          <li id="bib.bib10" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Mora et al. (2014)</span>
            <span class="ltx_bibblock">Mora, H. et al., 2015.</span></li>
          <li id="bib.bib11" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Ben Allal et al. (2023)</span>
            <span class="ltx_bibblock">Ben, X. and Li, R., 2023.</span></li>
          <li id="bib.bib12" class="ltx_bibitem"><span
            class="ltx_tag ltx_role_refnum ltx_tag_bibitem">Solo (2023)</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html).markdown
    assert md == (
        "## References\n\n"
        "- [1] Alpha, A., 2020.\n"
        "- 1. Beta, B., 2021.\n"
        "- [Vaswani+17] Ashish Vaswani, 2017.\n"
        "- [Smith, 2020] Smith, A., 2020.\n"
        "- 2024. 2024 Report.\n"
        "- Alpha (n.d.) Alpha, A., 2020.\n"
        "- Collino and Monk (1998) F. Collino and P. Monk The perfectly matched layer.\n"
        "- Ahmad et al. (2021) Wasi Uddin Ahmad, et al., 2022.\n"
        "- Custom (2020) J. Bao and L. Gu, 2020.\n"
        "- Mora et al. (2014) Mora, H. et al., 2015.\n"
        "- Ben Allal et al. (2023) Ben, X. and Li, R., 2023.\n"
        "- Solo (2023)"
    )


def test_convert_without_bibliography_keeps_citations_plain_and_preserves_other_sections() -> None:
    html = read_fixture("arxiv_latexml_bibliography.html")
    bib_start = html.index('<section id="bib"')
    bib_end = html.index("</section>", bib_start) + len("</section>")
    html_without_bibliography = html[:bib_start] + html[bib_end:]

    md = convert(html).markdown
    md_without_bib = convert(html_without_bibliography).markdown

    assert "Following [34], we use the image tokenizer learned by dVAE." in md_without_bib
    # Non-citation sections (such as the appendix after References) stay identical.
    appendix = md[md.index("## Appendix A") :]
    assert md_without_bib.endswith(appendix)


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


def test_convert_repairs_broken_anchor_urls_in_bibliography_entries() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">See <cite class="ltx_cite">[<a href="#bib.1">1</a>]</cite>.</p>
      <section id="bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="bib.1" class="ltx_bibitem"><span class="ltx_tag ltx_tag_bibitem">[1]</span>
            <span class="ltx_bibblock">W.-L. Chiang et al. Vicuna.
              <a class="ltx_ref ltx_url"
                href="https://vicuna.lmsys.org">https://vicuna. lmsys. org</a>.
              Preprint at <a class="ltx_ref ltx_url"
                href="https://arxiv.org/abs/2303.09540">https://arxiv. org/abs/2303.09540</a>.
              2023.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html).markdown
    assert md == (
        "See [1].\n\n"
        "## References\n\n"
        "- [1] W.-L. Chiang et al. Vicuna. https://vicuna.lmsys.org. "
        "Preprint at https://arxiv.org/abs/2303.09540. 2023."
    )
