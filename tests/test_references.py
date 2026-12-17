from pathlib import Path

from support import read_fixture

from paper_parser import convert

_SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"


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
    # Inline citations stay plain text by default.
    assert "Masked language modeling [13] works well for text." in md
    assert "Following [34], we use the image tokenizer learned by dVAE." in md
    assert "#ref-" not in md

    # With link_citations=True, inline citations link to their 1-based position in ## References.
    linked = convert(html, link_citations=True).markdown
    assert "Masked language modeling [[13](#ref-1)] works well for text." in linked
    assert "Following [[34](#ref-2)], we use the image tokenizer learned by dVAE." in linked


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
    linked = convert(html, link_citations=True).markdown
    assert "Queues ([Mora et al., 2014](#ref-2)) grow." in linked


def test_convert_drops_redundant_author_year_bibitem_tags_and_preserves_ref_order() -> None:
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
    linked = convert(html, link_citations=True).markdown
    assert (
        "See [Bunke and Shearer (1998)](#ref-3); "
        "[Akhbardeh et al. (2021)](#ref-1); [Žižka (2024a)](#ref-4)."
    ) in linked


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
    linked = convert(html, link_citations=True).markdown
    assert (
        "See [Costa-jussà and Fonollosa (2016)](#ref-3); "
        "[Al-Rfou et al. (2019)](#ref-1); [Ben Allal et al. (2023)](#ref-4)."
    ) in linked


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

    md = convert(html, link_citations=True).markdown
    md_without_bib = convert(html_without_bibliography, link_citations=True).markdown

    # Without a bibliography, citations stay plain text with no dead #ref- links.
    assert "Following [34], we use the image tokenizer learned by dVAE." in md_without_bib
    assert "#ref-" not in md_without_bib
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


def test_convert_maps_citation_links_by_rendered_reference_order_not_html_id() -> None:
    # In arXiv 2512.14480, LaTeXML assigns html ids in bib-file order while printing sorted items
    # (`#bib.bib67` is entry 68, `#bib.bib53` is entry 48); empty items are skipped before
    # numbering so `#ref-N` always matches the Nth line of `## References`.
    html = """
    <html><body><article class="ltx_document">
      <div class="ltx_para"><p class="ltx_p">Following <cite class="ltx_cite"><a
        href="#bib.bib67" class="ltx_ref">Radford et al. (2021)</a>; <a
        href="#bib.bib53" class="ltx_ref">Li et al. (2024)</a></cite>, we train CLIP.</p></div>
      <section id="bib" class="ltx_bibliography">
        <h2 class="ltx_title">References</h2>
        <ul class="ltx_biblist">
          <li id="bib.empty" class="ltx_bibitem">   </li>
          <li id="bib.bib53" class="ltx_bibitem"><span class="ltx_tag">[1]</span>
            <span class="ltx_bibblock">X. Li et al., 2024.</span></li>
          <li id="bib.bib67" class="ltx_bibitem"><span class="ltx_tag">[2]</span>
            <span class="ltx_bibblock">A. Radford et al., 2021.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html, link_citations=True).markdown

    assert md == (
        "Following [Radford et al. (2021)](#ref-2); [Li et al. (2024)](#ref-1), we train CLIP.\n\n"
        "## References\n\n"
        "- [1] X. Li et al., 2024.\n"
        "- [2] A. Radford et al., 2021."
    )


def test_convert_resolves_same_document_url_citations_and_ignores_other_links() -> None:
    # Older LaTeXML (arXiv 2503.23058v1) emits full same-document URLs in `<cite>` links;
    # section refs, broken bib ids, external URLs, and spoofed attributes stay plain text.
    html = """
    <html>
      <head><base href="/html/2503.23058v1/"></head>
      <body><article class="ltx_document">
        <section id="S1" class="ltx_section">
          <h2 class="ltx_title">1 Intro</h2>
          <p class="ltx_p">See <a href="#S1" class="ltx_ref">Section 1</a>,
            <cite class="ltx_cite">[<a href="https://arxiv.org/html/2503.23058v1#bib.bib13"
              class="ltx_ref">13</a>,
              <a href="#bib.missing" class="ltx_ref">99</a>,
              <a href="https://example.org/other#bib.bib13" class="ltx_ref">ext</a>]</cite>,
            and <a href="#bib.bib13" data-citation-ref="javascript:alert(1)">outside</a>.</p>
        </section>
        <section id="bib" class="ltx_bibliography">
          <ul class="ltx_biblist">
            <li id="bib.bib13" class="ltx_bibitem"><span class="ltx_tag">[13]</span>
              <span class="ltx_bibblock">Author, 2020.</span></li>
          </ul>
        </section>
      </article></body>
    </html>
    """
    plain = convert(html, base_url="https://arxiv.org/html/2503.23058").markdown
    assert "See Section 1, [13, 99, ext], and outside." in plain
    assert "javascript:" not in plain
    assert "#ref-" not in plain

    md = convert(html, base_url="https://arxiv.org/html/2503.23058", link_citations=True).markdown

    assert ("See Section 1, [[13](#ref-1), 99, ext], and outside.") in md
    assert "javascript:" not in md


def test_convert_handles_superscript_bracketed_code_and_footnote_citations() -> None:
    # Superscript citations (arXiv 2605.01940v1) keep `<sup>[36](#ref-1)</sup>`, brackets in link
    # text are escaped, citations in `<code>` stay plain, and citations in paired `\footnotetext`
    # keep their `#ref-N` link.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Claim<cite class="ltx_cite"><sup class="ltx_sup"><a
        href="#bib.bib30" class="ltx_ref">36</a></sup></cite>,
        <cite class="ltx_cite"><a href="#bib.bib30" class="ltx_ref">Shen [2024]</a></cite>,
        <code><cite class="ltx_cite"><a href="#bib.bib30">in_code</a></cite></code>,
        and note<span class="ltx_note ltx_role_footnotemark"><sup
          class="ltx_note_mark">1</sup></span>.</p>
      <span class="ltx_note ltx_role_footnotetext"><sup class="ltx_note_mark">1</sup><span
        class="ltx_note_outer"><span class="ltx_note_content"><span
        class="ltx_tag ltx_tag_note">1</span>See <cite class="ltx_cite"><a
        href="#bib.bib30" class="ltx_ref">Shen et al. (2024)</a></cite>.</span></span></span>
      <section id="bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="bib.bib30" class="ltx_bibitem"><span class="ltx_tag">Shen et al. (2024)</span>
            <span class="ltx_bibblock">J. Shen et al., 2024.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html, link_citations=True).markdown

    assert (
        "Claim<sup>[36](#ref-1)</sup>, [Shen \\[2024\\]](#ref-1), `in_code`, and note[^1].\n\n"
        "[^1]: See [Shen et al. (2024)](#ref-1)."
    ) in md


def test_convert_ignores_malformed_citation_hrefs_without_raising() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Bad <cite class="ltx_cite"><a href="http://[bad#bib.1">one</a>,
        <a href="//[bad#bib.1">two</a></cite> and good <cite class="ltx_cite"><a
        href="#bib.1">three</a></cite>.</p>
      <section id="bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="bib.1" class="ltx_bibitem"><span class="ltx_tag">[1]</span>
            <span class="ltx_bibblock">Author, 2024.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html, base_url="https://arxiv.org/html/2503.23058v1", link_citations=True).markdown

    assert "Bad one, two and good [three](#ref-1)." in md


def test_convert_links_algorithm_caption_citations_and_excludes_code_and_bibitem_cites() -> None:
    # Algorithm floats carry `ltx_algorithm` on `<figure>` around `<figcaption>` (arXiv
    # 2602.00735v1 #alg1): citations in the caption keep `#ref-N`, while citations inside listing
    # lines, typewriter spans (with or without superscripts), and bibliography entries stay plain.
    html = """
    <html><body><article class="ltx_document">
      <figure id="alg1" class="ltx_float ltx_algorithm">
        <figcaption class="ltx_caption"><span class="ltx_tag">Algorithm 1</span> Solver from
          <cite class="ltx_cite"><a href="#bib.1">Smith (2020)</a></cite></figcaption>
        <div class="ltx_listing">
          <div class="ltx_listingline">1: step <cite class="ltx_cite"><a
            href="#bib.1">1</a></cite></div>
        </div>
      </figure>
      <p class="ltx_p">Typewriter <span class="ltx_font_typewriter"><cite class="ltx_cite"><a
        href="#bib.1">pkg</a></cite><sup class="ltx_sup"><cite class="ltx_cite"><a
        href="#bib.1">1</a></cite></sup></span> and
        code note <code>foo<span class="ltx_note ltx_role_footnote"><sup
        class="ltx_note_mark">1</sup><span class="ltx_note_outer"><span
        class="ltx_note_content"><span class="ltx_tag ltx_tag_note">1</span>From <cite
        class="ltx_cite"><a href="#bib.1">Smith (2020)</a></cite>.</span></span></span></code>.
      </p>
      <section id="bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="bib.1" class="ltx_bibitem"><span class="ltx_tag">[1]</span>
            <span class="ltx_bibblock">Smith, 2020. See <cite class="ltx_cite"><a
              href="#bib.1">self</a></cite>.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html, link_citations=True).markdown

    assert "**Algorithm 1** Solver from [Smith (2020)](#ref-1)" in md
    assert "1: step 1" in md
    assert "Typewriter `pkg`<sup>1</sup> and code note `foo`[^1]." in md
    assert "[^1]: From [Smith (2020)](#ref-1)." in md
    assert "- [1] Smith, 2020. See self." in md


def test_convert_escapes_trailing_backslash_and_preserves_code_brackets_in_citation_labels() -> (
    None
):
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Trail <cite class="ltx_cite"><a href="#bib.1">Author\\</a></cite>,
        code <cite class="ltx_cite"><a href="#bib.1"><code>arr[0]</code></a></cite>,
        and math <cite class="ltx_cite"><a href="#bib.1"><math
        alttext="x[0]">x[0]</math></a></cite>.</p>
      <section id="bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="bib.1" class="ltx_bibitem"><span class="ltx_tag">[1]</span>
            <span class="ltx_bibblock">Ref.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html, link_citations=True).markdown

    assert "Trail [Author\\\\](#ref-1), code [`arr[0]`](#ref-1), and math [$x[0]$](#ref-1)." in md


def test_convert_ignores_unrendered_bibliography_inside_pre_when_numbering_citations() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">See <cite class="ltx_cite">[<a href="#bib.real">1</a>]</cite>.</p>
      <pre><div class="ltx_bibliography"><li id="bib.fake"
        class="ltx_bibitem">Fake</li></div></pre>
      <section id="bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="bib.real" class="ltx_bibitem"><span class="ltx_tag">[1]</span>
            <span class="ltx_bibblock">Real ref.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html, link_citations=True).markdown

    assert "See [[1](#ref-1)]." in md
    assert "## References\n\n- [1] Real ref." in md


def test_convert_link_citations_on_real_snapshot_papers() -> None:
    # Default snapshots run with link_citations=False; pin real LaTeXML citation styles here
    # (numeric, author-year, same-document full URLs with <base href>, and superscripts).
    cases = [
        ("2112.12750v1", "After AlexNet [[37](#ref-37)]"),
        ("2402.19173v1", "([Chen et al., 2021](#ref-30);"),
        ("2503.23058v1", "large and complicated [[13](#ref-13)]"),
        ("2605.01940v1", "in reflection.<sup>[36](#ref-36)</sup>"),
    ]
    for case_id, expected_snippet in cases:
        html = (_SNAPSHOTS / case_id / "input.html").read_text(encoding="utf-8")
        result = convert(html, base_url=f"https://arxiv.org/html/{case_id}", link_citations=True)
        assert expected_snippet in result.markdown
        assert result.markdown == "\n\n".join(block.markdown for block in result.blocks)


def test_convert_aliases_duplicate_bibliography_entries_to_first_ref() -> None:
    # Merged main + supplementary LaTeX builds can emit two identical bibliographies where LaTeXML
    # points every <cite> to the second one (arXiv 2608.02792 #bib and #as1_bib). Aliasing
    # identical entries across bibliographies keeps links pointing at the primary #ref-1..#ref-N,
    # while distinct entries in the second bibliography keep their own 1-based positions.
    html = """
    <html><body><article class="ltx_document">
      <section id="S1" class="ltx_section"><h2 class="ltx_title">1 Introduction</h2>
        <p class="ltx_p">Main cites <cite class="ltx_cite">(<a
          href="#as1_bib.bib2">Beta 2025</a>; <a
          href="#as1_bib.bib1">Alpha 2024</a>)</cite>.</p>
      </section>
      <section id="bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="bib.bib1" class="ltx_bibitem"><span
            class="ltx_tag ltx_tag_bibitem">Alpha (2024)</span>
            <span class="ltx_bibblock">Alice Alpha. Paper one, 2024.</span></li>
          <li id="bib.bib2" class="ltx_bibitem"><span
            class="ltx_tag ltx_tag_bibitem">Beta (2025)</span>
            <span class="ltx_bibblock">Bob Beta. Paper two, 2025.</span></li>
        </ul>
      </section>
      <section id="as1_S1" class="ltx_appendix"><h2 class="ltx_title">A Supplement</h2>
        <p class="ltx_p">Supp cites <cite class="ltx_cite">(<a
          href="#as1_bib.bib1">Alpha 2024</a>; <a
          href="#as1_bib.bib3">Gamma 2026</a>)</cite>.</p>
      </section>
      <section id="as1_bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="as1_bib.bib1" class="ltx_bibitem"><span
            class="ltx_tag ltx_tag_bibitem">Alpha (2024)</span>
            <span class="ltx_bibblock">Alice Alpha. Paper one, 2024.</span></li>
          <li id="as1_bib.bib2" class="ltx_bibitem"><span
            class="ltx_tag ltx_tag_bibitem">Beta (2025)</span>
            <span class="ltx_bibblock">Bob Beta. Paper two, 2025.</span></li>
          <li id="as1_bib.bib3" class="ltx_bibitem"><span
            class="ltx_tag ltx_tag_bibitem">Gamma (2026)</span>
            <span class="ltx_bibblock">Cara Gamma. Supplement-only paper, 2026.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html, link_citations=True).markdown

    assert "Main cites ([Beta 2025](#ref-2); [Alpha 2024](#ref-1))." in md
    assert "Supp cites ([Alpha 2024](#ref-1); [Gamma 2026](#ref-5))." in md


def test_convert_maps_distinct_bibliographies_and_keeps_first_on_id_collision() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">See <cite class="ltx_cite">[<a href="#bib.1">1</a>]</cite>,
        <cite class="ltx_cite">[<a href="#as1_bib.1">2</a>]</cite>,
        and <cite class="ltx_cite">[<a href="#shared.1">3</a>]</cite>.</p>
      <section id="bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="bib.1" class="ltx_bibitem"><span class="ltx_tag">[1]</span>
            <span class="ltx_bibblock">Main reference, 2024.</span></li>
          <li id="shared.1" class="ltx_bibitem"><span class="ltx_tag">[3]</span>
            <span class="ltx_bibblock">First colliding entry, 2024.</span></li>
        </ul>
      </section>
      <section id="as1_bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="as1_bib.1" class="ltx_bibitem"><span class="ltx_tag">[2]</span>
            <span class="ltx_bibblock">Different supplement reference, 2025.</span></li>
          <li id="shared.1" class="ltx_bibitem"><span class="ltx_tag">[4]</span>
            <span class="ltx_bibblock">Later colliding entry, 2025.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html, link_citations=True).markdown

    assert "See [[1](#ref-1)], [[2](#ref-3)], and [[3](#ref-2)]." in md


def test_convert_repairs_broken_urls_in_bibliography_entries_preserving_ref_links() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">See <cite class="ltx_cite">[<a href="#bib.1">1</a>]</cite>.</p>
      <section id="bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="bib.1" class="ltx_bibitem"><span class="ltx_tag ltx_tag_bibitem">[1]</span>
            <span class="ltx_bibblock">W.-L. Chiang et al. Vicuna.
              <a class="ltx_ref ltx_url"
                href="https://vicuna.lmsys.org">https://vicuna. lmsys. org</a>.
              Preprint at https://arxiv. org/abs/2303.09540. 2023.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html, link_citations=True).markdown
    assert md == (
        "See [[1](#ref-1)].\n\n"
        "## References\n\n"
        "- [1] W.-L. Chiang et al. Vicuna. https://vicuna.lmsys.org. "
        "Preprint at https://arxiv.org/abs/2303.09540. 2023."
    )
