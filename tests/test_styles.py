from paper_parser import convert


def test_convert_renders_ltx_ulem_sout_strikethrough_with_nesting_and_tildes() -> None:
    # Modeled on arXiv 1905.11006v2 (#S4.F3): color-wrapped \sout inside a caption, plus nested
    # emphasis, combined font+sout spans, code/script suppression, and literal tildes.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Deleted <span class="ltx_text" style="--ltx-fg-color:#FF0000;"> <span
        class="ltx_text ltx_ulem_sout">red strikethrough</span></span>, with<span
        class="ltx_text ltx_ulem_sout"> old text </span>here, blank<span
        class="ltx_text ltx_ulem_sout">   </span>gap, and empty<span
        class="ltx_text ltx_ulem_sout"></span>.</p>
      <p class="ltx_p">Nested <span class="ltx_text ltx_ulem_sout">very <span
        class="ltx_text ltx_font_italic">old</span> <strong>term</strong></span>, combined <span
        class="ltx_text ltx_font_bold ltx_ulem_sout">bold <span
        class="ltx_text ltx_font_medium">plain</span></span>, outer <span
        class="ltx_text ltx_font_bold">keep <span class="ltx_text ltx_ulem_sout">drop</span></span>,
        inner font <span class="ltx_text ltx_font_bold">keep <span
        class="ltx_text ltx_font_italic ltx_ulem_sout">italic drop</span></span>, and medium <span
        class="ltx_text ltx_font_bold">keep <span
        class="ltx_text ltx_font_medium ltx_ulem_sout">plain drop</span></span>.</p>
      <p class="ltx_p">Tildes: <span class="ltx_text ltx_ulem_sout">about ~5 layers</span> and
        ~10 more, double <span class="ltx_text ltx_ulem_sout">x~~y</span>, nested <span
        class="ltx_text ltx_ulem_sout">a <span class="ltx_text ltx_ulem_sout">b</span></span>, and
        <a href="https://example.org/~user">https://example.org/~user</a>.</p>
      <p class="ltx_p">Code <code><span class="ltx_text ltx_ulem_sout">raw</span></code> and
        script x<sup class="ltx_sup"><span class="ltx_text ltx_ulem_sout">old</span></sup>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Deleted ~~red strikethrough~~, with ~~old text~~ here, blank gap, and empty.\n\n"
        "Nested ~~very *old* **term**~~, combined ~~**bold** plain~~, outer **keep ~~drop~~**, "
        "inner font **keep ~~*italic drop*~~**, and medium **keep** ~~plain drop~~.\n\n"
        r"Tildes: ~~about \~5 layers~~ and \~10 more, double ~~x\~\~y~~, nested ~~a b~~, and "
        "https://example.org/~user.\n\n"
        "Code `raw` and script x<sup>old</sup>."
    )


def test_convert_renders_underline_spans_and_tags_with_nesting_breaks_and_suppression() -> None:
    # Modeled on arXiv 1905.11006v2 (#S4.T3) plus 2112.12750v1 / 2402.19173v1 / 2506.13124v1:
    # cover HTML <u>, ltx_underline, ulem/soul underline classes, inline CSS text-decoration,
    # outer whitespace, nested/combined emphasis & strikethrough & code, hard breaks, flanking
    # repair, and suppression inside code and scripts.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">All scores with <span class="ltx_text ltx_underline">underlines</span>,
        HTML <u>plain</u>, ulem <span class="ltx_text ltx_ulem_uline">single</span>,
        <span class="ltx_text ltx_ulem_uuline">double</span>,
        <span class="ltx_text ltx_ulem_uwave">wave</span>,
        soul <span class="ltx_text ltx_soul_ul">soul</span>,
        and CSS <span class="ltx_text" style="text-decoration: underline;">styled</span>
        plus <span class="ltx_text" style="text-decoration-line: underline line-through;"
        >both</span> and <span class="ltx_text" style="text-decoration: none;">plain</span>.</p>
      <p class="ltx_p">Spacing<span class="ltx_text ltx_underline"> padded </span>word,
        blank<span class="ltx_text ltx_underline">   </span>gap,
        empty<span class="ltx_text ltx_underline"></span>,
        nested <u>a <span class="ltx_text ltx_underline">b</span></u>.</p>
      <p class="ltx_p">Combined <span class="ltx_text ltx_underline ltx_font_bold">25.8</span>,
        reset <span class="ltx_text ltx_underline ltx_font_bold">bold <span
        class="ltx_text ltx_font_medium">plain</span></span>,
        outer <span class="ltx_text ltx_font_bold">keep <span
        class="ltx_text ltx_underline">score</span></span>,
        inner font <span class="ltx_text ltx_font_bold">keep <span
        class="ltx_text ltx_font_italic ltx_underline">italic</span></span>,
        inner medium <span class="ltx_text ltx_font_bold">keep <span
        class="ltx_text ltx_font_medium ltx_underline">plain</span></span>,
        strike <span class="ltx_text ltx_underline ltx_ulem_sout">removed</span>,
        and code span <span class="ltx_text ltx_font_typewriter ltx_underline">fn()</span>.</p>
      <p class="ltx_p">Suppressed in <code><span class="ltx_text ltx_underline">raw</span></code>
        and script x<sup class="ltx_sup"><span class="ltx_text ltx_underline">2</span></sup>,
        flanking <em>foo <u>bar</u></em>baz,
        and break:<br class="ltx_break"/><span class="ltx_text ltx_underline">next line</span>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "All scores with <u>underlines</u>, HTML <u>plain</u>, ulem <u>single</u>, "
        "<u>double</u>, <u>wave</u>, soul <u>soul</u>, and CSS <u>styled</u> plus "
        "~~<u>both</u>~~ and plain.\n\n"
        "Spacing <u>padded</u> word, blank gap, empty, nested <u>a b</u>.\n\n"
        "Combined <u>**25.8**</u>, reset <u>**bold** plain</u>, outer **keep <u>score</u>**, "
        "inner font **keep <u>*italic*</u>**, inner medium **keep** <u>plain</u>, "
        "strike ~~<u>removed</u>~~, and code span <u>`fn()`</u>.\n\n"
        "Suppressed in `raw` and script x<sup>2</sup>, flanking *foo* <u>bar</u>baz, "
        "and break:\\\n<u>next line</u>."
    )


def test_convert_renders_semantic_highlights_merges_same_color_and_skips_neutrals() -> None:
    # Modeled on arXiv 1904.09324v2 (#S3.F1), 2104.08771v2 (#A1.tab1), and 2409.00921v1
    # (#S2 highlighted inline code): cover --ltx-bg-color, legacy background-color / background,
    # <mark>, ltx_soul_hl, hex/rgb/rgba/hsl/named colors, neutral filtering, adjacent same-color
    # merging, different-color separation, nesting, breaks, flanking, and suppression.
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">The <span class="ltx_text" style="--ltx-bg-color:#FFFF00;">departure</span>
        <span class="ltx_text" style="--ltx-bg-color:#FFFF00;">of</span>
        <span class="ltx_text" style="--ltx-bg-color:#ff0;">the</span>
        <span class="ltx_text" style="background-color: rgb(255, 255, 0);">French</span>
        combat.</p>
      <p class="ltx_p">Colors: <span class="ltx_text" style="--ltx-bg-color:#81E072;">good</span>
        <span class="ltx_text" style="--ltx-bg-color:#DB7367;">bad</span>,
        legacy <span class="ltx_text" style="background: #BFFF00 no-repeat;">lime</span>,
        alpha <span class="ltx_text" style="background-color: rgba(255, 255, 0, 0.4);">tint</span>,
        hsl <span class="ltx_text" style="--ltx-bg-color: hsl(60, 100%, 70%);">warm</span>,
        named <span class="ltx_text" style="--ltx-bg-color: yellow !important;">named</span>,
        HTML <mark>marked</mark>, and soul <span class="ltx_text ltx_soul_hl">hl</span>.</p>
      <p class="ltx_p">Skip neutral: <span class="ltx_text" style="--ltx-bg-color:#FFFFFF;"
        >white</span>, <span class="ltx_text" style="--ltx-bg-color:#F5F5F5;">offwhite</span>,
        <span class="ltx_text" style="--ltx-bg-color:#CCCCCC;">gray</span>,
        <span class="ltx_text" style="background-color: transparent;">trans</span>,
        <span class="ltx_text" style="background-color: rgba(255, 255, 0, 0.02);">faint</span>,
        <span class="ltx_text" style="--ltx-bg-color: black;">black</span>,
        <span class="ltx_text" style="--ltx-bg-color: rgb(nan, 0, 0);">badnum</span>,
        <span class="ltx_text" style="--ltx-bg-color: hsl(inf, 50%, 50%);">badhsl</span>,
        <span class="ltx_rule" style="--ltx-bg-color:#FF0000;">bar</span>.</p>
      <p class="ltx_p">Nesting: <span class="ltx_text ltx_font_bold"
        style="--ltx-bg-color:#FADC78;">bold</span> <span class="ltx_text ltx_underline"
        style="--ltx-bg-color:#FADC78;">under</span>,
        code <span class="ltx_text ltx_lst_language_caml ltx_lstlisting ltx_font_typewriter"
        style="--ltx-bg-color:#FADC78;">??</span>,
        nested <mark>a <span class="ltx_text" style="--ltx-bg-color:#FFFF00;">b</span></mark>,
        outer font <span class="ltx_text ltx_font_bold">keep <span class="ltx_text ltx_font_medium"
        style="--ltx-bg-color:#FFFF00;">hl</span></span>,
        suppressed <code><span class="ltx_text" style="--ltx-bg-color:#FFFF00;">raw</span></code>
        and x<sup class="ltx_sup"><span class="ltx_text"
        style="--ltx-bg-color:#FFFF00;">2</span></sup>,
        flanking <em>foo <mark>bar</mark></em>baz,
        and break:<br class="ltx_break"/><span class="ltx_text"
        style="--ltx-bg-color:#FFFF00;">next</span>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "The <mark>departure of the French</mark> combat.\n\n"
        "Colors: <mark>good</mark> <mark>bad</mark>, legacy <mark>lime</mark>, "
        "alpha <mark>tint</mark>, hsl <mark>warm</mark>, named <mark>named</mark>, "
        "HTML <mark>marked</mark>, and soul <mark>hl</mark>.\n\n"
        "Skip neutral: white, offwhite, gray, trans, faint, black, badnum, badhsl, bar.\n\n"
        "Nesting: <mark>**bold** <u>under</u></mark>, code <mark>`??`</mark>, "
        "nested <mark>a b</mark>, outer font **keep** <mark>hl</mark>, "
        "suppressed `raw` and x<sup>2</sup>, flanking *foo* <mark>bar</mark>baz, "
        "and break:\\\n<mark>next</mark>."
    )


def test_convert_coalesces_adjacent_identical_decorations_without_separator() -> None:
    html = """
    <html><body><article class="ltx_document">
      <p class="ltx_p">Strike <del>a</del><del>b</del>, <span
        class="ltx_text ltx_ulem_sout">x</span><span class="ltx_text ltx_ulem_sout">y</span>,
        spaced <del>a</del> <del>b</del>, code <code>~~a~~~~b~~</code>.</p>
      <p class="ltx_p">Underline <u>a</u><u>b</u>, <span
        class="ltx_text ltx_underline">x</span><span class="ltx_text ltx_underline">y</span>,
        spaced <u>a</u> <u>b</u>, code <code>&lt;u&gt;a&lt;/u&gt;&lt;u&gt;b&lt;/u&gt;</code>.</p>
      <p class="ltx_p">Highlight <mark>a</mark><mark>b</mark>, same-color <span
        style="--ltx-bg-color:#FFFF00;">x</span><span style="--ltx-bg-color:#ff0;">y</span>,
        diff-color <span style="--ltx-bg-color:#81E072;">g</span><span
        style="--ltx-bg-color:#DB7367;">r</span>.</p>
      <p class="ltx_p">Nested <u><b>a</b></u><u><b>b</b></u>, <b><u>a</u></b><b><u>b</u></b>,
        <del><b>a</b></del><del><b>b</b></del>, <b><del>a</del></b><b><del>b</del></b>.</p>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "Strike ~~ab~~, ~~xy~~, spaced ~~a~~ ~~b~~, code `~~a~~~~b~~`.\n\n"
        "Underline <u>ab</u>, <u>xy</u>, spaced <u>a</u> <u>b</u>, code `<u>a</u><u>b</u>`.\n\n"
        "Highlight <mark>ab</mark>, same-color <mark>xy</mark>, "
        "diff-color <mark>g</mark><mark>r</mark>.\n\n"
        "Nested <u>**ab**</u>, **<u>ab</u>**, ~~**ab**~~, **~~ab~~**."
    )
