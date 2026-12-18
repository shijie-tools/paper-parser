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


def test_convert_links_internal_refs_when_enabled_and_keeps_default_plain() -> None:
    # Modeled on arXiv 2512.14480v1: author-year citations with a/b suffixes, curved apostrophes,
    # and semicolon-separated parenthetical groups, plus cross-references and missing/external
    # targets.
    html = """
    <html><body><article class="ltx_document">
      <div class="ltx_authors"><span id="author1">A. Author</span></div>
      <section id="S1" class="ltx_section">
        <h2 class="ltx_title ltx_title_section"><span class="ltx_tag">1 </span>Introduction</h2>
        <p class="ltx_p">Prior work (<cite class="ltx_cite ltx_citemacro_cite"><a
          href="#bib.bib100" class="ltx_ref">Zhou et al. (2022)</a>; <a href="#bib.bib48"
          class="ltx_ref">Li et al. (2021a)</a>; <a href="#bib.bib49"
          class="ltx_ref">D’Amour et al. (2020)</a></cite>) motivates <a href="#S1.F1"
          class="ltx_ref">Figure 1</a>, <a href="#S1.E1" class="ltx_ref">Eq. (1)</a>, and
          <a href="#S1" class="ltx_ref">Section 1</a>. Broken <a href="#missing.id"
          class="ltx_ref">nowhere</a>, stripped <a href="#author1" class="ltx_ref">author</a>,
          plain <a href="#S1">non-ref</a>, and external <a href="https://example.org/paper"
          class="ltx_ref">website</a> stay plain.</p>
        <figure id="S1.F1" class="ltx_figure">
          <img src="https://example.org/fig1.png" alt="Overview"/>
          <figcaption class="ltx_caption"><span class="ltx_tag">Figure 1: </span>See
            <a href="#S1.E1" class="ltx_ref">Eq. (1)</a>.</figcaption>
        </figure>
        <table id="S1.E1" class="ltx_equation ltx_eqn_table">
          <tr class="ltx_equation ltx_eqn_row">
            <td class="ltx_eqn_cell"><math alttext="x=1" display="block">x=1</math></td>
            <td class="ltx_eqn_cell ltx_eqn_eqno"><span class="ltx_tag">(1)</span></td>
          </tr>
        </table>
      </section>
      <section id="bib" class="ltx_bibliography">
        <h2 class="ltx_title ltx_title_bibliography">References</h2>
        <ul class="ltx_biblist">
          <li id="bib.bib48" class="ltx_bibitem"><span class="ltx_tag ltx_tag_bibitem">[47]</span>
            <span class="ltx_bibblock">J. Li et al. ALBEF, 2021.</span></li>
          <li id="bib.bib49" class="ltx_bibitem"><span class="ltx_tag ltx_tag_bibitem">[52]</span>
            <span class="ltx_bibblock">A. D’Amour et al. Underspecification, 2020.</span></li>
          <li id="bib.bib100" class="ltx_bibitem"><span class="ltx_tag ltx_tag_bibitem">[99]</span>
            <span class="ltx_bibblock">K. Zhou et al. CoOp, 2022.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    plain = convert(html)
    linked = convert(html, link_internal_refs=True)

    assert "(Zhou et al. (2022); Li et al. (2021a); D’Amour et al. (2020))" in plain.markdown
    assert "#bib.bib" not in plain.markdown
    assert "#S1" not in plain.markdown

    assert (
        "Prior work ([Zhou et al. (2022)](#bib.bib100); [Li et al. (2021a)](#bib.bib48); "
        "[D’Amour et al. (2020)](#bib.bib49)) motivates [Figure 1](#S1.F1), "
        "[Eq. (1)](#S1.E1), and [Section 1](#S1). Broken nowhere, stripped author, "
        "plain non-ref, and external website stay plain."
    ) in linked.markdown
    assert "**Figure 1:** See [Eq. (1)](#S1.E1)." in linked.markdown


def test_convert_internal_refs_edge_cases_across_contexts_and_escaping() -> None:
    html = """
    <html><body><article class="ltx_document">
      <section id="S1" class="ltx_section">
        <h2 class="ltx_title ltx_title_section"><span class="ltx_tag">1 </span>About
          <a href="#S1.T1" class="ltx_ref">Table 1</a></h2>
        <p class="ltx_p">Escaped <a href="#bib.1" class="ltx_ref">Ref [1] \\</a>, math
          <math alttext="a_1" display="inline"><a href="#S1" class="ltx_ref">a</a></math>,
          inline code <code><a href="#S1" class="ltx_ref">sec1</a></code>, typewriter
          <span class="ltx_text ltx_font_typewriter"><a href="#S1" class="ltx_ref">tw1</a></span>,
          emphasis foo<em><a href="#S1" class="ltx_ref">Sec 1</a></em> and
          <em>see <a href="#S1" class="ltx_ref">Sec 1</a></em>bar,
          and note<span class="ltx_note ltx_role_footnote"><sup class="ltx_note_mark">1</sup><span
          class="ltx_note_outer"><span class="ltx_note_content"><span
          class="ltx_tag ltx_tag_note">1</span>See <a href="#bib.1"
          class="ltx_ref">Ref [1]</a>.</span></span></span>.</p>
        <figure id="S1.T1" class="ltx_table">
          <table class="ltx_tabular"><tbody>
            <tr><th>Item</th><th>Source</th></tr>
            <tr><td>Alpha</td><td><a href="#bib.1" class="ltx_ref">A | B</a></td></tr>
          </tbody></table>
        </figure>
        <div class="ltx_listing">
          <div class="ltx_caption"><span class="ltx_tag">Listing 1: </span>Uses
            <a href="#S1.T1" class="ltx_ref">Table 1</a>.</div>
          <div class="ltx_listingline">call <a href="#S1" class="ltx_ref">fn()</a></div>
        </div>
      </section>
      <section id="bib" class="ltx_bibliography">
        <ul class="ltx_biblist">
          <li id="bib.1" class="ltx_bibitem"><span class="ltx_tag ltx_tag_bibitem">[1]</span>
            <span class="ltx_bibblock">First paper.</span></li>
        </ul>
      </section>
    </article></body></html>
    """
    md = convert(html, link_internal_refs=True).markdown

    assert "## 1 About [Table 1](#S1.T1)" in md
    assert r"Escaped [Ref \[1\] \\](#bib.1)" in md
    assert "math $a_1$" in md
    assert "inline code `sec1`, typewriter `tw1`" in md
    assert "emphasis foo[Sec 1](#S1) and *see* [Sec 1](#S1)bar" in md
    assert r"[^1]: See [Ref \[1\]](#bib.1)." in md
    assert r"| Alpha | [A \| B](#bib.1) |" in md
    assert "**Listing 1:** Uses [Table 1](#S1.T1).\n\n```\ncall fn()\n```" in md


def test_convert_internal_refs_handles_nested_emphasis_footnotes_breaks_and_special_ids() -> None:
    html = """
    <html><body><article class="ltx_document">
      <section id="S1" class="ltx_section">
        <h2 id="S(1)\\a" class="ltx_title">Title <a href="#S1" class="ltx_ref"><br/></a> end</h2>
        <p id="bad id" class="ltx_p">Outer emphasis: foo<em><a href="#S1"
          class="ltx_ref"><strong>Sec</strong> 1</a></em> and <em>see <a href="#S1"
          class="ltx_ref"><strong>Sec</strong> 1</a></em>bar.</p>
        <p class="ltx_p">Footnote inside ref: <a href="#S1" class="ltx_ref">Sec 1<span
          class="ltx_note ltx_role_footnote"><sup class="ltx_note_mark">1</sup><span
          class="ltx_note_outer"><span class="ltx_note_content"><span
          class="ltx_tag ltx_tag_note">1</span>Kept note.</span></span></span></a>.</p>
        <p class="ltx_p">Nested link in script: <a href="#S1" class="ltx_ref">Outer<sup
          class="ltx_sup"><a href="#S(1)\\a" class="ltx_ref">2</a></sup></a>, encoded id:
          <a href="#S(1)\\a" class="ltx_ref">Special</a>, space id:
          <a href="#bad id" class="ltx_ref">SpaceId</a>.</p>
        <p class="ltx_p">Breaks: <a href="#S1" class="ltx_ref"><br/></a>and
          <a href="#S1" class="ltx_ref">Sec 1<br/></a>after.</p>
      </section>
    </article></body></html>
    """
    md = convert(html, link_internal_refs=True).markdown

    assert "## Title end" in md
    assert "Outer emphasis: foo[**Sec** 1](#S1) and *see* [**Sec** 1](#S1)bar." in md
    assert "Footnote inside ref: Sec 1[^1].\n\n[^1]: Kept note." in md
    assert (
        "Nested link in script: [Outer<sup>2</sup>](#S1), "
        "encoded id: [Special](#S%281%29%5Ca), space id: SpaceId."
    ) in md
    assert "Breaks:\\\nand [Sec 1](#S1)\\\nafter." in md
