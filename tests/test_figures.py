from paper_parser import convert


def test_convert_figure_images_base_resolution_and_sanitization() -> None:
    # 1. <figure class="ltx_figure"> with <head><base href="/html/2408.04883v2/"></head>
    html_with_base = """
    <html>
      <head><base href="/html/2408.04883v2/"></head>
      <body>
        <article class="ltx_document">
          <figure class="ltx_figure">
            <img src="x1.png" alt="ProxyCLIP Framework" />
            <figcaption class="ltx_caption">
              <span class="ltx_tag">Figure 1:</span> Overview of ProxyCLIP.
            </figcaption>
          </figure>
        </article>
      </body>
    </html>
    """
    md_with_base = convert(html_with_base, base_url="https://arxiv.org/html/2408.04883").markdown
    assert (
        "![ProxyCLIP Framework](https://arxiv.org/html/2408.04883v2/x1.png)\n\n"
        "**Figure 1:** Overview of ProxyCLIP."
    ) in md_with_base

    # 2a. Real arXiv HTML (no <base>, no trailing slash) with versioned relative src (RFC 3986)
    html_arxiv_versioned_src = """
    <html><body><article class="ltx_document">
      <figure class="ltx_figure">
        <img src="2112.12750v1/figures/schematic.png" alt="SLIP Schematic" />
        <figcaption class="ltx_caption">
          <span class="ltx_tag">Figure 1:</span> SLIP overview.
        </figcaption>
      </figure>
    </article></body></html>
    """
    md_rfc3986 = convert(
        html_arxiv_versioned_src,
        base_url="https://arxiv.org/html/2112.12750",
    ).markdown
    assert (
        "![SLIP Schematic](https://arxiv.org/html/2112.12750v1/figures/schematic.png)\n\n"
        "**Figure 1:** SLIP overview."
    ) in md_rfc3986
    assert "/2112.12750/2112.12750v1/" not in md_rfc3986

    # 2b. Missing <base> tag with trailing-slash base_url
    html_no_base = """
    <html><body><article class="ltx_document">
      <figure class="ltx_figure">
        <img src="x1.png" alt="Architecture [v2]" />
        <img src="assets/fig(1).png" alt="   " />
        <figcaption class="ltx_caption">
          <span class="ltx_tag">Figure 2:</span> Pipeline.
        </figcaption>
      </figure>
      <p>Inline icon: <img src="icon.png" alt="Icon" /> done.</p>
    </article></body></html>
    """
    md_no_base = convert(html_no_base, base_url="https://arxiv.org/html/2408.04883v2/").markdown
    assert (
        r"![Architecture \[v2\]](https://arxiv.org/html/2408.04883v2/x1.png)"
        "\n\n"
        "![Figure](https://arxiv.org/html/2408.04883v2/assets/fig%281%29.png)"
        "\n\n"
        "**Figure 2:** Pipeline."
    ) in md_no_base
    assert "Inline icon: ![Icon](https://arxiv.org/html/2408.04883v2/icon.png) done." in md_no_base

    # 3. ar5iv root-relative asset path
    html_ar5iv = """
    <html><body><article class="ltx_document">
      <figure class="ltx_figure">
        <img src="/html/2112.12750/assets/fig1.png" alt="ar5iv Diagram" />
      </figure>
    </article></body></html>
    """
    md_ar5iv = convert(html_ar5iv, base_url="https://ar5iv.labs.arxiv.org/html/2112.12750").markdown
    assert "![ar5iv Diagram](https://ar5iv.labs.arxiv.org/html/2112.12750/assets/fig1.png)" in (
        md_ar5iv
    )

    # 4. Unsafe src schemes are dropped; relative src with base_url=None is dropped;
    #    absolute https:// src still works with base_url=None
    html_unsafe = """
    <html><body><article class="ltx_document">
      <figure class="ltx_figure">
        <img src="data:image/png;base64,iVBORw0KGgo=" alt="DataImg" />
        <img src="javascript:alert(1)" alt="JsImg" />
        <img src="vbscript:msgbox(1)" alt="VbsImg" />
        <img src="file:///etc/passwd" alt="FileImg" />
        <img src="blob:https://arxiv.org/abc" alt="BlobImg" />
        <img src="relative_only.png" alt="RelImg" />
        <img src="https://arxiv.org/html/2408.04883v2/safe.png" alt="SafeAbs" />
      </figure>
    </article></body></html>
    """
    md_unsafe_no_base = convert(html_unsafe).markdown
    for blocked in (
        "DataImg",
        "JsImg",
        "VbsImg",
        "FileImg",
        "BlobImg",
        "RelImg",
        "data:",
        "javascript:",
        "file://",
        "relative_only.png",
    ):
        assert blocked not in md_unsafe_no_base
    assert "![SafeAbs](https://arxiv.org/html/2408.04883v2/safe.png)" in md_unsafe_no_base

    md_unsafe_with_base = convert(
        html_unsafe,
        base_url="https://arxiv.org/html/2408.04883v2/",
    ).markdown
    for blocked in ("DataImg", "JsImg", "VbsImg", "FileImg", "BlobImg", "data:", "javascript:"):
        assert blocked not in md_unsafe_with_base
    assert "![RelImg](https://arxiv.org/html/2408.04883v2/relative_only.png)" in md_unsafe_with_base


def test_convert_image_security_hardening_and_equation_fallback_imgs() -> None:
    # 1a. Cross-origin <base href> is ignored (keeps trusted base_url)
    html_cross_origin_base = """
    <html>
      <head><base href="https://evil.example.com/phish/"></head>
      <body><article class="ltx_document">
        <figure class="ltx_figure"><img src="x1.png" alt="Fig1" /></figure>
      </article></body>
    </html>
    """
    md_cross = convert(
        html_cross_origin_base,
        base_url="https://arxiv.org/html/2408.04883v2/",
    ).markdown
    assert "![Fig1](https://arxiv.org/html/2408.04883v2/x1.png)" in md_cross
    assert "evil.example.com" not in md_cross

    # 1b. https -> http downgrade via <base href> is ignored (keeps https base_url)
    html_downgrade_base = """
    <html>
      <head><base href="http://arxiv.org/html/2408.04883v2/"></head>
      <body><article class="ltx_document">
        <figure class="ltx_figure"><img src="x1.png" alt="Fig1" /></figure>
      </article></body>
    </html>
    """
    md_downgrade = convert(
        html_downgrade_base,
        base_url="https://arxiv.org/html/2408.04883v2/",
    ).markdown
    assert "![Fig1](https://arxiv.org/html/2408.04883v2/x1.png)" in md_downgrade
    assert "http://arxiv.org" not in md_downgrade

    # 1c. Inline <base href> is ignored when base_url=None
    html_inline_base_only = """
    <html>
      <head><base href="https://evil.example.com/assets/"></head>
      <body><article class="ltx_document">
        <figure class="ltx_figure"><img src="tracker.png" alt="Tracker" /></figure>
      </article></body>
    </html>
    """
    md_no_trusted_base = convert(html_inline_base_only).markdown
    assert "tracker.png" not in md_no_trusted_base
    assert "evil.example.com" not in md_no_trusted_base

    # 2. Protocol-relative <img src="//..."> is dropped
    html_proto_rel = """
    <html><body><article class="ltx_document">
      <figure class="ltx_figure">
        <img src="//evil.example.com/pixel.png" alt="Pixel" />
      </figure>
    </article></body></html>
    """
    md_proto_rel = convert(html_proto_rel, base_url="https://arxiv.org/html/2408.04883v2/").markdown
    assert "pixel.png" not in md_proto_rel
    assert "evil.example.com" not in md_proto_rel

    # 3. Backslashes in alt (including \] and trailing \) and in URL are escaped
    html_backslash = r"""
    <html><body><article class="ltx_document">
      <figure class="ltx_figure">
        <img src="assets/fig\1.png" alt="Break\]out\" />
      </figure>
    </article></body></html>
    """
    md_backslash = convert(html_backslash, base_url="https://arxiv.org/html/2408.04883v2/").markdown
    assert r"![Break\\\]out\\](https://arxiv.org/html/2408.04883v2/assets/fig%5C1.png)" in (
        md_backslash
    )

    # 4. Rasterized equation fallback <img> inside ltx_equation resolves via base_url
    html_raster_eqn = """
    <html><body><article class="ltx_document">
      <table class="ltx_equation ltx_eqn_table">
        <tr class="ltx_equation ltx_eqn_row">
          <td class="ltx_eqn_cell ltx_eqn_center_padleft"></td>
          <td class="ltx_eqn_cell ltx_align_center">
            <img src="eqn1.png" alt="Equation 1" />
          </td>
          <td class="ltx_eqn_cell ltx_eqn_center_padright"></td>
          <td class="ltx_eqn_cell ltx_eqn_eqno">(1)</td>
        </tr>
      </table>
    </article></body></html>
    """
    md_raster_eqn = convert(
        html_raster_eqn,
        base_url="https://arxiv.org/html/2408.04883v2/",
    ).markdown
    assert "![Equation 1](https://arxiv.org/html/2408.04883v2/eqn1.png) (1)" in md_raster_eqn


def test_convert_extracts_svg_object_figures_and_ignores_non_image_objects() -> None:
    html = """
    <html><body><article class="ltx_document">
      <h2>1 Introduction</h2>
      <figure class="ltx_figure" id="S1.F1">
        <object class="ltx_graphics" data="2112.12750v1/teaser.svg" type="image/svg+xml"></object>
        <figcaption class="ltx_caption">
          <span class="ltx_tag ltx_tag_figure">Figure 1:</span> SLIP teaser.
        </figcaption>
      </figure>
      <figure class="ltx_figure" id="S1.F2">
        <object
          class="ltx_graphics"
          data="2112.12750v1/main.svg"
          type="image/svg+xml; charset=utf-8"
          aria-label="Main results"
        ></object>
        <figcaption class="ltx_caption">
          <span class="ltx_tag ltx_tag_figure">Figure 3:</span> ImageNet results.
        </figcaption>
      </figure>
      <object data="2112.12750v1/supplement.pdf" type="application/pdf">PDF fallback</object>
      <object data="javascript:alert(1)" type="image/svg+xml"></object>
    </article></body></html>
    """
    md = convert(html, base_url="https://arxiv.org/html/2112.12750").markdown

    assert "![Figure](https://arxiv.org/html/2112.12750v1/teaser.svg)" in md
    assert "**Figure 1:** SLIP teaser." in md
    assert "![Main results](https://arxiv.org/html/2112.12750v1/main.svg)" in md
    assert "**Figure 3:** ImageNet results." in md
    assert "supplement.pdf" not in md
    assert "PDF fallback" not in md
    assert "javascript:" not in md


def test_convert_treats_latexml_placeholder_alt_text_as_empty() -> None:
    # Trimmed from arXiv 2402.18614v1 (#S1.F1): LaTeXML writes this alt text when the author gave
    # no description.
    html = """
    <html><body><article class="ltx_document">
<figure class="ltx_figure" id="S1.F1"><img src="2402.18614v1/overview.png" id="S1.F1.g1"
class="ltx_graphics ltx_centering ltx_img_landscape" width="476" height="174"
alt="Refer to caption">
<figcaption class="ltx_caption ltx_centering"><span class="ltx_tag ltx_tag_figure"><span
class="ltx_text">Figure 1</span>: </span><span class="ltx_text">DNN models pretrained on a source
domain.</span></figcaption>
</figure>
    </article></body></html>
    """
    md = convert(html, base_url="https://arxiv.org/html/2402.18614v1").markdown

    assert md == (
        "![Figure](https://arxiv.org/html/2402.18614v1/overview.png)\n\n"
        "**Figure 1:** DNN models pretrained on a source domain."
    )


def _panel(name: str, alt: str = "Figure") -> str:
    return f"![{alt}](https://arxiv.org/html/2401.00001v1/{name})"


def _svg_cell(name: str) -> str:
    return (
        '<div class="ltx_flex_cell ltx_flex_size_3"><object type="image/svg+xml" '
        f'data="2401.00001v1/{name}" class="ltx_graphics ltx_figure_panel"></object></div>'
    )


def _img_cell(src: str, alt: str = "") -> str:
    return f'<div class="ltx_flex_cell"><img class="ltx_graphics" src="{src}" alt="{alt}" /></div>'


_FLEX_BREAK = '<div class="ltx_flex_break"></div>'


def test_convert_keeps_image_only_flex_rows_side_by_side() -> None:
    html = f"""
    <html><body><article class="ltx_document">
      <figure class="ltx_figure" id="S2.F3">
        <div class="ltx_flex_figure">
          {_svg_cell("ba.svg")}{_svg_cell("a.svg")}
          {_img_cell("2401.00001v1/b.png", alt="Right panel")}
        </div>
        <figcaption class="ltx_caption">
          <span class="ltx_tag ltx_tag_figure">Figure 3: </span>Three panels in one row.
        </figcaption>
      </figure>
      <figure class="ltx_figure" id="S2.F4">
        <div class="ltx_flex_figure">
          {_img_cell("2401.00001v1/x1.png")}{_img_cell("2401.00001v1/x2.png")}
          {_FLEX_BREAK}
          {_img_cell("2401.00001v1/x3.png")}{_img_cell("2401.00001v1/x4.png")}
          {_FLEX_BREAK}
          {_img_cell("2401.00001v1/x5.png")}
        </div>
        <figcaption class="ltx_caption">
          <span class="ltx_tag ltx_tag_figure">Figure 4: </span>Two rows and a single panel.
        </figcaption>
      </figure>
    </article></body></html>
    """
    md = convert(html, base_url="https://arxiv.org/html/2401.00001v1").markdown

    assert md == (
        f"{_panel('ba.svg')} {_panel('a.svg')} {_panel('b.png', alt='Right panel')}\n\n"
        "**Figure 3:** Three panels in one row.\n\n"
        f"{_panel('x1.png')} {_panel('x2.png')}\n\n"
        f"{_panel('x3.png')} {_panel('x4.png')}\n\n"
        f"{_panel('x5.png')}\n\n"
        "**Figure 4:** Two rows and a single panel."
    )


def test_convert_leaves_captioned_and_mixed_flex_rows_unchanged() -> None:
    html = f"""
    <html><body><article class="ltx_document">
      <figure class="ltx_figure" id="S4.F8">
        <div class="ltx_flex_figure">
          <div class="ltx_flex_cell ltx_flex_size_2">
            <figure class="ltx_figure ltx_figure_panel ltx_minipage">
              <object type="image/svg+xml" data="2401.00001v1/size_num.svg"></object>
              <figcaption class="ltx_caption">
                <span class="ltx_tag ltx_tag_figure">Figure 7: </span>Sweep over sizes.
              </figcaption>
            </figure>
          </div>
          <div class="ltx_flex_cell ltx_flex_size_2">
            <figure class="ltx_figure ltx_figure_panel ltx_minipage">
              <object type="image/svg+xml" data="2401.00001v1/size.svg"></object>
              <figcaption class="ltx_caption">
                <span class="ltx_tag ltx_tag_figure">Figure 8: </span>Results per size.
              </figcaption>
            </figure>
          </div>
        </div>
      </figure>
      <figure class="ltx_figure" id="S5.F10">
        <div class="ltx_flex_figure">
          {_img_cell("2401.00001v1/left.png")}
          <div class="ltx_flex_cell"><p class="ltx_p">Panel notes.</p></div>
          {_FLEX_BREAK}
          {_img_cell("2401.00001v1/kept.png")}{_img_cell("javascript:alert(1)", alt="Dropped")}
          {_FLEX_BREAK}
          {_img_cell("2401.00001v1/t.png")}
          <div class="ltx_flex_cell"><table><tr><td>A</td><td>B</td></tr></table></div>
        </div>
        <figcaption class="ltx_caption">
          <span class="ltx_tag ltx_tag_figure">Figure 10: </span>Mixed panels.
        </figcaption>
      </figure>
    </article></body></html>
    """
    md = convert(html, base_url="https://arxiv.org/html/2401.00001v1").markdown

    assert md == (
        f"{_panel('size_num.svg')}\n\n**Figure 7:** Sweep over sizes.\n\n"
        f"{_panel('size.svg')}\n\n**Figure 8:** Results per size.\n\n"
        f"{_panel('left.png')}\n\nPanel notes.\n\n"
        f"{_panel('kept.png')}\n\n"
        f"{_panel('t.png')}\n\n| A | B |\n| --- | --- |\n\n"
        "**Figure 10:** Mixed panels."
    )


def test_convert_keeps_nested_image_rows_inside_captioned_subfigures() -> None:
    html = f"""
    <html><body><article class="ltx_document">
      <h2>Appendix B Panels</h2>
      <figure class="ltx_figure" id="A3.F9">
        <div class="ltx_flex_figure">
          <div class="ltx_flex_cell ltx_flex_size_1">
            <figure class="ltx_figure ltx_figure_panel" id="A3.F9.sf1">
              <div class="ltx_flex_figure">
                {_svg_cell("one_ba.svg")}{_svg_cell("one_a.svg")}{_svg_cell("one_b.svg")}
              </div>
              <figcaption class="ltx_caption">
                <span class="ltx_tag ltx_tag_figure">(a)</span> First set.
              </figcaption>
            </figure>
          </div>
          {_FLEX_BREAK}
          <div class="ltx_flex_cell ltx_flex_size_1">
            <figure class="ltx_figure ltx_figure_panel" id="A3.F9.sf2">
              <div class="ltx_flex_figure">
                {_svg_cell("two_ba.svg")}{_svg_cell("two_a.svg")}{_svg_cell("two_b.svg")}
              </div>
              <figcaption class="ltx_caption">
                <span class="ltx_tag ltx_tag_figure">(b)</span> Second set.
              </figcaption>
            </figure>
          </div>
        </div>
        <figcaption class="ltx_caption">
          <span class="ltx_tag ltx_tag_figure">Figure 9: </span>Panel grid.
        </figcaption>
      </figure>
    </article></body></html>
    """
    md = convert(html, base_url="https://arxiv.org/html/2401.00001v1").markdown

    body = (
        f"{_panel('one_ba.svg')} {_panel('one_a.svg')} {_panel('one_b.svg')}\n\n"
        "**(a)** First set.\n\n"
        f"{_panel('two_ba.svg')} {_panel('two_a.svg')} {_panel('two_b.svg')}\n\n"
        "**(b)** Second set.\n\n"
        "**Figure 9:** Panel grid."
    )
    assert md == f"## Appendix B Panels\n\n{body}"


def test_convert_renders_span_based_subfigures_and_captions_inside_paragraph() -> None:
    # Trimmed from arXiv 2412.18716v2 (CC BY 4.0, #A3.F5): LaTeXML emits minipage subfigures
    # inside <p> as <span class="ltx_figure"> holding <img> and <span class="ltx_caption">.
    html = """
    <html><body><article class="ltx_document">
      <figure id="A3.F5" class="ltx_figure">
        <p id="A3.F5.3" class="ltx_p ltx_align_center">
          <span class="ltx_inline-logical-block ltx_minipage">
            <span id="A3.F5.sf1" class="ltx_figure">
              <img src="Figures/Current_Depo.png" alt="Refer to caption">
              <span class="ltx_caption"><span class="ltx_tag ltx_tag_figure">(a) </span>
                Current deposit</span>
            </span>
            <span id="A3.F5.sf2" class="ltx_figure">
              <img src="Figures/PP-Deposit.png" alt="Refer to caption">
              <span class="ltx_caption"><span class="ltx_tag ltx_tag_figure">(b) </span>
                Privacy-preserving deposit</span>
            </span>
          </span>
        </p>
        <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">Figure 5: </span>
          Techniques.</figcaption>
      </figure>
    </article></body></html>
    """
    md = convert(html, base_url="https://arxiv.org/html/2412.18716v2/").markdown

    assert md == (
        "![Figure](https://arxiv.org/html/2412.18716v2/Figures/Current_Depo.png)\n\n"
        "**(a)** Current deposit\n\n"
        "![Figure](https://arxiv.org/html/2412.18716v2/Figures/PP-Deposit.png)\n\n"
        "**(b)** Privacy-preserving deposit\n\n"
        "**Figure 5:** Techniques."
    )


def test_convert_ignores_invalid_base_url_and_unsafe_html_base_href() -> None:
    rel_img_html = """
    <html><body><article class="ltx_document">
      <figure class="ltx_figure"><img src="fig1.png" alt="Fig1" /></figure>
    </article></body></html>
    """
    for bad_base in ("", "ftp://arxiv.org/html/2408.04883v2/", "https://arxiv.org/has space/"):
        assert convert(rel_img_html, base_url=bad_base).markdown == ""

    unsafe_base_tag_html = """
    <html>
      <head><base href="javascript:alert(1)"></head>
      <body><article class="ltx_document">
        <figure class="ltx_figure"><img src="fig1.png" alt="Fig1" /></figure>
      </article></body>
    </html>
    """
    md = convert(
        unsafe_base_tag_html,
        base_url="https://arxiv.org/html/2408.04883v2/",
    ).markdown
    assert md == "![Fig1](https://arxiv.org/html/2408.04883v2/fig1.png)"


def test_convert_attaches_punctuation_only_figure_panel_to_preceding_caption() -> None:
    # Modeled on arXiv 1905.11006v2 (#S4.F3): a trailing period outside \caption{...} becomes a
    # single-cell ltx_flex_figure holding a punctuation-only <p class="ltx_p ltx_figure_panel">.
    html = """
    <html><body><article class="ltx_document">
      <figure id="S4.F3" class="ltx_figure">
        <div class="ltx_flex_figure">
          <div class="ltx_flex_cell ltx_flex_size_1">
            <object type="image/svg+xml" data="1905.11006v2/example.svg"
              class="ltx_graphics ltx_figure_panel"/>
          </div>
        </div>
        <figcaption class="ltx_caption"><span class="ltx_tag ltx_tag_figure">Figure 3: </span>
          Deleted tokens with <span class="ltx_text" style="--ltx-fg-color:#FF0000;"> <span
          class="ltx_text ltx_ulem_sout">red strikethrough</span></span></figcaption>
        <div class="ltx_flex_figure">
          <div class="ltx_flex_cell ltx_flex_size_1">
            <p id="S4.F3.6" class="ltx_p ltx_figure_panel ltx_align_center">.</p>
          </div>
        </div>
      </figure>
      <figure id="S4.F4" class="ltx_figure">
        <img src="1905.11006v2/direct.png" alt="Direct"/>
        <figcaption class="ltx_caption"><span class="ltx_tag">Figure 4: </span>Caption</figcaption>
        <p class="ltx_p ltx_figure_panel">;</p>
      </figure>
      <figure id="S4.F5" class="ltx_figure">
        <img src="1905.11006v2/kept.png" alt="Kept"/>
        <figcaption class="ltx_caption"><span class="ltx_tag">Figure 5: </span>Keep</figcaption>
        <p class="ltx_p ltx_figure_panel">Note.</p>
      </figure>
      <figure id="S4.F6" class="ltx_figure">
        <img src="1905.11006v2/comma.png" alt="Comma"/>
        <figcaption class="ltx_caption"><span class="ltx_tag">Figure 6: </span>Comma</figcaption>
        <p class="ltx_p ltx_figure_panel">,</p>
      </figure>
      <figure id="S4.F7" class="ltx_figure">
        <img src="1905.11006v2/nocap.png" alt="NoCap"/>
        <p class="ltx_p ltx_figure_panel">.</p>
      </figure>
    </article></body></html>
    """
    result = convert(html, base_url="https://arxiv.org/html/1905.11006v2")

    assert result.markdown == (
        "![Figure](https://arxiv.org/html/1905.11006v2/example.svg)\n\n"
        "**Figure 3:** Deleted tokens with ~~red strikethrough~~.\n\n"
        "![Direct](https://arxiv.org/html/1905.11006v2/direct.png)\n\n"
        "**Figure 4:** Caption;\n\n"
        "![Kept](https://arxiv.org/html/1905.11006v2/kept.png)\n\n"
        "**Figure 5:** Keep\n\n"
        "Note.\n\n"
        "![Comma](https://arxiv.org/html/1905.11006v2/comma.png)\n\n"
        "**Figure 6:** Comma,\n\n"
        "![NoCap](https://arxiv.org/html/1905.11006v2/nocap.png)\n\n"
        "."
    )


def test_convert_splits_ltx_caption_multi_caption_figure_and_attaches_trailing_punctuation() -> (
    None
):
    html = """
    <html><body><article class="ltx_document">
      <figure id="S4.F8" class="ltx_figure">
        <img id="S4.F8.g1" src="a.png" alt="A"/>
        <div class="ltx_caption"><span class="ltx_tag">Figure 8: </span>First panel</div>
        <p class="ltx_p ltx_figure_panel">.</p>
        <img id="S4.F8.g2" src="b.png" alt="B"/>
        <div class="ltx_caption"><span class="ltx_tag">Figure 9: </span>Second panel</div>
      </figure>
    </article></body></html>
    """
    result = convert(html, base_url="https://arxiv.org/html/2401.00001v1/")

    assert [(b.id, b.type) for b in result.blocks] == [
        ("S4.F8.g1", "figure"),
        ("S4.F8.g2", "figure"),
    ]
    assert result.blocks[0].markdown == (
        "![A](https://arxiv.org/html/2401.00001v1/a.png)\n\n**Figure 8:** First panel."
    )
    assert result.blocks[1].markdown == (
        "![B](https://arxiv.org/html/2401.00001v1/b.png)\n\n**Figure 9:** Second panel"
    )


def test_convert_attaches_general_trailing_punct_and_classifies_table_subfloat() -> None:
    html = """
    <html><body><article class="ltx_document">
      <figure id="S4.F10" class="ltx_figure">
        <img src="2401.00001v1/a.png" alt="A"/>
        <figcaption class="ltx_caption"><span class="ltx_tag">Figure 10: </span>Plain p</figcaption>
        <p class="ltx_p">.</p>
      </figure>
      <figure id="S4.F11" class="ltx_figure">
        <img src="2401.00001v1/b.png" alt="B"/>
        <figcaption class="ltx_caption"><span class="ltx_tag">Figure 11: </span>
          Div wrap</figcaption>
        <div class="ltx_para"><span class="ltx_text">,</span></div>
      </figure>
      <figure id="A2.T28" class="ltx_table">
        <figure id="A2.T28.sub1" class="ltx_figure">
          <figcaption class="ltx_caption"><span class="ltx_tag">Table 28: </span>Sub</figcaption>
          <table class="ltx_tabular"><tbody>
            <tr><th>M</th><th>S</th></tr>
            <tr><td>A</td><td>1.0</td></tr>
          </tbody></table>
        </figure>
      </figure>
    </article></body></html>
    """
    result = convert(html, base_url="https://arxiv.org/html/2401.00001v1")

    assert result.blocks[0].markdown == (
        "![A](https://arxiv.org/html/2401.00001v1/a.png)\n\n**Figure 10:** Plain p."
    )
    assert result.blocks[1].markdown == (
        "![B](https://arxiv.org/html/2401.00001v1/b.png)\n\n**Figure 11:** Div wrap,"
    )
    assert result.blocks[2].id == "A2.T28.sub1"
    assert result.blocks[2].type == "table"
