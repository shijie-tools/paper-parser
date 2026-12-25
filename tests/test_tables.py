from paper_parser import convert


def test_convert_expands_colspan_rowspan_escapes_pipes_and_pads_ragged_rows() -> None:
    html = """
    <html><body><article class="ltx_document">
      <table>
        <thead>
          <tr>
            <th rowspan="2">Model</th>
            <th colspan="2">Scores</th>
          </tr>
          <tr>
            <th>Acc | Top-1</th>
            <th>F1</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Baseline</td>
            <td>88.1</td>
            <td>87.5</td>
          </tr>
          <tr>
            <td>SparseNet</td>
            <td>91.4</td>
          </tr>
        </tbody>
      </table>
    </article></body></html>
    """
    md = convert(html).markdown
    table_lines = [line for line in md.splitlines() if line.startswith("|")]
    # The two header rows merge into one: a Markdown table has a single header row.
    assert table_lines == [
        r"| Model | Scores / Acc \| Top-1 | Scores / F1 |",
        "| --- | --- | --- |",
        "| Baseline | 88.1 | 87.5 |",
        "| SparseNet | 91.4 |  |",
    ]


def test_convert_merges_grouped_header_rows_and_repeats_row_labels() -> None:
    # The rule under the header is LaTeXML's ltx_border_t on every cell of the first body row.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular"><tbody>
        <tr><td></td><td colspan="2">Suite A</td><td></td></tr>
        <tr><td>Method</td><td>Top-1</td><td>Top-5</td><td>Recall</td></tr>
        <tr><td>Baseline</td><td>12.40</td><td>18.75</td><td>9.60</td></tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr><th colspan="2">Measures</th><td>Old</td><td>New</td></tr>
        <tr><th rowspan="2" class="ltx_border_t">Accuracy</th><th class="ltx_border_t">Small</th><td
          class="ltx_border_t">52.3</td><td class="ltx_border_t">57.9</td></tr>
        <tr><th>Large</th><td>60.2</td><td>63.8</td></tr>
        <tr><th colspan="2">Updates</th><td>2/4</td><td>3/9</td></tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr><th class="ltx_th ltx_th_column"></th><th class="ltx_th ltx_th_column" colspan="2"
          >0-shot</th><th class="ltx_th ltx_th_column" colspan="2">Set B</th></tr>
        <tr><th class="ltx_th ltx_th_column">Model</th><th class="ltx_th ltx_th_column">25</th><th
          class="ltx_th ltx_th_column">50</th><th class="ltx_th ltx_th_column" colspan="2"
          >Score</th></tr>
        <tr><th class="ltx_th ltx_th_row ltx_border_t">ViT-S</th><td class="ltx_border_t">38.3</td
          ><td class="ltx_border_t">39.3</td><td class="ltx_border_t">44</td><td
          class="ltx_border_t">.2</td></tr>
      </tbody></table>
    </article></body></html>
    """
    md = convert(html).markdown

    # A group label over sub-labels joins each of them; a row below the header rule never does.
    assert (
        "| Method | Suite A / Top-1 | Suite A / Top-5 | Recall |\n"
        "| --- | --- | --- | --- |\n"
        "| Baseline | 12.40 | 18.75 | 9.60 |"
    ) in md
    # A row label spanning two rows labels both; a colspan still fills its first column only.
    assert (
        "| Measures |  | Old | New |\n"
        "| --- | --- | --- | --- |\n"
        "| Accuracy | Small | 52.3 | 57.9 |\n"
        "| Accuracy | Large | 60.2 | 63.8 |\n"
        "| Updates |  | 2/4 | 3/9 |"
    ) in md
    # Numeric sub-labels merge too; a column the last header row spans into (a number split over
    # two cells) stays blank.
    assert (
        "| Model | 0-shot / 25 | 0-shot / 50 | Set B / Score |  |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| ViT-S | 38.3 | 39.3 | 44 | .2 |"
    ) in md


def test_convert_joins_numeric_sub_header_rows_above_the_header_rule() -> None:
    # Trimmed from arXiv 2308.12950v3 (#A7.T17.3): two rows of numeric sub-labels under a group
    # label; the rule under the header (ltx_border_t on every cell) opens the body.
    html = """
    <html><body><article class="ltx_document">
<table class="ltx_tabular ltx_centering ltx_align_middle" id="A7.T17.3">
<tr class="ltx_tr">
<td class="ltx_td ltx_align_left ltx_border_tt">Model</td>
<td class="ltx_td ltx_align_left ltx_border_r ltx_border_tt">Size</td>
<td class="ltx_td ltx_align_center ltx_border_tt" colspan="4"
>Context Length / Key Position</td></tr>
<tr class="ltx_tr">
<td class="ltx_td"></td>
<td class="ltx_td ltx_border_r"></td>
<td class="ltx_td ltx_align_center" colspan="2">8,000</td>
<td class="ltx_td ltx_align_center" colspan="2">16,000</td></tr>
<tr class="ltx_tr">
<td class="ltx_td"></td>
<td class="ltx_td ltx_border_r"></td>
<td class="ltx_td ltx_align_center">0</td>
<td class="ltx_td ltx_align_center ltx_border_r">0.2</td>
<td class="ltx_td ltx_align_center">0</td>
<td class="ltx_td ltx_align_center">0.2</td></tr>
<tr class="ltx_tr">
<td class="ltx_td ltx_align_left ltx_border_t">Code Llama</td>
<td class="ltx_td ltx_align_left ltx_border_r ltx_border_t">7B</td>
<td class="ltx_td ltx_align_center ltx_border_t">100.0</td>
<td class="ltx_td ltx_align_center ltx_border_r ltx_border_t">95.3</td>
<td class="ltx_td ltx_align_center ltx_border_t">54.7</td>
<td class="ltx_td ltx_align_center ltx_border_t">100.0</td></tr>
</table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "| Model | Size | Context Length / Key Position / 8,000 / 0 "
        "| Context Length / Key Position / 8,000 / 0.2 "
        "| Context Length / Key Position / 16,000 / 0 "
        "| Context Length / Key Position / 16,000 / 0.2 |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| Code Llama | 7B | 100.0 | 95.3 | 54.7 | 100.0 |"
    )


def test_convert_joins_label_rows_to_the_header_when_every_header_row_is_ruled() -> None:
    # The structure of arXiv 2602.00735v1 (#Ch0.T3.5.1), with invented text: a rule across the
    # table above every row down to the first body row, so the rules cannot mark the header's end.
    html = """
    <html><body><article class="ltx_document">
<table class="ltx_tabular ltx_centering ltx_align_middle" id="T3">
<tr class="ltx_tr">
<th class="ltx_td ltx_th ltx_th_column ltx_border_r ltx_border_tt" colspan="2"></th>
<th class="ltx_td ltx_th ltx_th_column ltx_border_tt" colspan="4">Mixed seeds</th></tr>
<tr class="ltx_tr">
<th class="ltx_td ltx_th ltx_th_column ltx_border_tt">Plot</th>
<th class="ltx_td ltx_th ltx_th_column ltx_border_r ltx_border_tt">Soil</th>
<th class="ltx_td ltx_th ltx_th_column ltx_border_r ltx_border_tt" colspan="2">Spring</th>
<th class="ltx_td ltx_th ltx_th_column ltx_border_tt" colspan="2">Autumn</th></tr>
<tr class="ltx_tr">
<th class="ltx_td ltx_th ltx_th_column ltx_border_t"></th>
<th class="ltx_td ltx_th ltx_th_column ltx_border_r ltx_border_t"></th>
<th class="ltx_td ltx_th ltx_th_column ltx_border_t">rows</th>
<th class="ltx_td ltx_th ltx_th_column ltx_border_r ltx_border_t">yield</th>
<th class="ltx_td ltx_th ltx_th_column ltx_border_t">rows</th>
<th class="ltx_td ltx_th ltx_th_column ltx_border_t">yield</th></tr>
<tr class="ltx_tr">
<td class="ltx_td ltx_border_t">North</td>
<td class="ltx_td ltx_border_r ltx_border_t">clay</td>
<td class="ltx_td ltx_border_t">12</td>
<td class="ltx_td ltx_border_r ltx_border_t">3.4</td>
<td class="ltx_td ltx_border_t">10</td>
<td class="ltx_td ltx_border_t">2.9</td></tr>
<tr class="ltx_tr">
<td class="ltx_td">South</td>
<td class="ltx_td ltx_border_r">sand</td>
<td class="ltx_td">14</td>
<td class="ltx_td ltx_border_r">3.1</td>
<td class="ltx_td">11</td>
<td class="ltx_td">2.5</td></tr>
</table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "| Plot | Soil | Mixed seeds / Spring / rows | Mixed seeds / Spring / yield "
        "| Mixed seeds / Autumn / rows | Mixed seeds / Autumn / yield |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| North | clay | 12 | 3.4 | 10 | 2.9 |\n"
        "| South | sand | 14 | 3.1 | 11 | 2.5 |"
    )


def test_convert_keeps_a_full_width_first_row_as_the_only_header_row() -> None:
    # Trimmed from arXiv 2308.12950v3 (#A11.T26.3), a model card: each section opens with a label
    # spanning every column, which titles the rows below it rather than grouping columns.
    html = """
    <html><body><article class="ltx_document">
<table class="ltx_tabular ltx_centering ltx_align_middle" id="A11.T26.3">
<tr class="ltx_tr">
<td class="ltx_td ltx_align_left ltx_align_top" colspan="2"><span class="ltx_text"><span
class="ltx_text ltx_font_bold">Model details</span></span></td></tr>
<tr class="ltx_tr">
<td class="ltx_td ltx_align_left ltx_align_top ltx_border_r"><span class="ltx_text"
>Model Developers</span></td>
<td class="ltx_td ltx_align_left"><span class="ltx_text">Meta AI</span></td></tr>
<tr class="ltx_tr">
<td class="ltx_td ltx_align_left ltx_align_top ltx_border_r ltx_border_t"><span class="ltx_text"
>Input</span></td>
<td class="ltx_td ltx_align_left ltx_border_t"><span class="ltx_text"
>Models input text only.</span></td></tr>
</table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "| **Model details** |  |\n"
        "| --- | --- |\n"
        "| Model Developers | Meta AI |\n"
        "| Input | Models input text only. |"
    )


def test_convert_joins_numbers_split_on_the_decimal_point() -> None:
    # LaTeX aligns decimals with two columns joined by @{}: LaTeXML leaves "41" | ".26", the cells
    # unpadded where they meet. Unpadded neighbours that are not split numbers stay apart.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular"><tbody>
        <tr><td>Model</td><td colspan="2">Score</td><td>Name</td><td>Tag</td></tr>
        <tr><td>Run A</td><td class="ltx_td ltx_nopad_r">41</td><td class="ltx_td ltx_nopad_l"
          >.26*</td><td class="ltx_nopad_r">abc</td><td class="ltx_nopad_l">def</td></tr>
        <tr><td>Run B</td><td class="ltx_nopad_r"><span class="ltx_text ltx_font_bold">57</span
          ></td><td class="ltx_nopad_l"><span class="ltx_text ltx_font_bold">.13</span></td><td
          class="ltx_nopad_r">x</td><td class="ltx_nopad_l">y</td></tr>
        <tr><td>Run C</td><td colspan="2">-</td><td class="ltx_nopad_r">p</td><td
          class="ltx_nopad_l">q</td></tr>
      </tbody></table>
    </article></body></html>
    """
    md = convert(html).markdown

    assert (
        "| Model | Score | Name | Tag |\n"
        "| --- | --- | --- | --- |\n"
        r"| Run A | 41.26\* | abc | def |" + "\n"
        "| Run B | **57.13** | x | y |\n"
        "| Run C | - | p | q |"
    ) in md


def test_convert_clamps_pathological_colspan_and_rowspan() -> None:
    html = """
    <html><body><article class="ltx_document">
      <table>
        <tr><th>Col A</th><th>Col B</th></tr>
        <tr><td colspan="999999" rowspan="999999">Giant</td></tr>
        <tr><td>After</td></tr>
      </table>
    </article></body></html>
    """
    md = convert(html).markdown
    table_lines = [line for line in md.splitlines() if line.startswith("|")]
    # Clamped at _MAX_TABLE_SPAN (100): 1 header + 1 separator + 100 spanned body rows.
    assert len(table_lines) == 102
    col_count = table_lines[0].count("|") - 1
    assert col_count <= 101
    for line in table_lines:
        assert line.count("|") - 1 == col_count


def test_convert_merges_ruled_multi_row_headers_without_colspan() -> None:
    # The structure of arXiv 2103.00020v1 (#S7.T5.2, #S7.T6.2, #A5.T14.2), with invented text:
    # a top rule above row 0, wrapped single-column labels on rows 0-1 without colspan, and a full
    # midrule on row 2 opening the body. A numeric row without a rule above it never joins.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular">
        <tr>
          <td class="ltx_td ltx_border_tt"></td>
          <td class="ltx_td ltx_border_tt"></td>
          <td class="ltx_td ltx_border_tt">North</td>
          <td class="ltx_td ltx_border_tt">South</td>
        </tr>
        <tr>
          <td class="ltx_td">Model</td>
          <td class="ltx_td">Base</td>
          <td class="ltx_td">Coast</td>
          <td class="ltx_td">Valley</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Alpha</td>
          <td class="ltx_td ltx_border_t">81.0</td>
          <td class="ltx_td ltx_border_t">82.5</td>
          <td class="ltx_td ltx_border_t">79.4</td>
        </tr>
      </table>
      <table class="ltx_tabular">
        <tr>
          <td class="ltx_td ltx_border_tt">Run</td>
          <td class="ltx_td ltx_border_tt">Score</td>
        </tr>
        <tr>
          <td class="ltx_td">One</td>
          <td class="ltx_td">42.0</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Two</td>
          <td class="ltx_td ltx_border_t">45.5</td>
        </tr>
      </table>
      <table class="ltx_tabular">
        <tr>
          <td class="ltx_td ltx_border_tt" colspan="2">Section Title</td>
        </tr>
        <tr>
          <td class="ltx_td">Key</td>
          <td class="ltx_td">Value</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Second</td>
          <td class="ltx_td ltx_border_t">Entry</td>
        </tr>
      </table>
    </article></body></html>
    """
    md = convert(html).markdown

    assert (
        "| Model | Base | North Coast | South Valley |\n"
        "| --- | --- | --- | --- |\n"
        "| Alpha | 81.0 | 82.5 | 79.4 |"
    ) in md
    assert "| Run | Score |\n| --- | --- |\n| One | 42.0 |\n| Two | 45.5 |" in md
    assert "| Section Title |  |\n| --- | --- |\n| Key | Value |\n| Second | Entry |" in md


def test_convert_merges_multi_row_header_when_last_header_row_has_colspan() -> None:
    # The structure of arXiv 2402.19173v1 (#S7.T13.5), with invented text: row 0 has rowspan=2
    # labels and separate column names, while row 1 has a shared colspan sub-label above the
    # header rule. Every column with its own header label keeps it and receives the shared label.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_tt" rowspan="2">Model</td>
          <td class="ltx_td ltx_border_tt" rowspan="2">Format</td>
          <td class="ltx_td ltx_border_tt">Short Prompt</td>
          <td class="ltx_td ltx_border_tt">Long Prompt</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t" colspan="2">Pass@1</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Model-A</td>
          <td class="ltx_td ltx_border_t">Text</td>
          <td class="ltx_td ltx_border_t">19.6</td>
          <td class="ltx_td ltx_border_t">12.8</td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "| Model | Format | Short Prompt / Pass@1 | Long Prompt / Pass@1 |\n"
        "| --- | --- | --- | --- |\n"
        "| Model-A | Text | 19.6 | 12.8 |"
    )


def test_convert_merges_explicit_multi_row_thead_without_colspan_or_rules() -> None:
    html = """
    <html><body><article class="ltx_document">
      <table>
        <thead>
          <tr><th></th><th>West</th><th>East</th></tr>
          <tr><th>Item</th><th>Coast</th><th>Coast</th></tr>
        </thead>
        <tbody>
          <tr><td>Pine</td><td>10</td><td>14</td></tr>
        </tbody>
      </table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "| Item | West Coast | East Coast |\n| --- | --- | --- |\n| Pine | 10 | 14 |"
    )


def test_convert_does_not_merge_body_row_pulled_into_guessed_thead() -> None:
    # The structure of arXiv 2512.14480 (#S4.F3.fig2.2.1), with invented text: LaTeXML's
    # ltx_guessed_headers pulls the first body row below \midrule (ltx_border_t on every column)
    # into <thead>. Neither a full rule nor a numeric row nor a row under a full-width title joins
    # the header when row 0 has no colspan.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular ltx_guessed_headers ltx_align_middle">
        <thead class="ltx_thead">
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_column ltx_th_row ltx_border_tt"><span
              class="ltx_text ltx_font_bold">Metric</span></th>
            <th class="ltx_td ltx_th ltx_th_column ltx_border_tt"><span
              class="ltx_text ltx_font_bold">Base</span></th>
            <th class="ltx_td ltx_th ltx_th_column ltx_border_tt"><span
              class="ltx_text ltx_font_bold">Ours</span></th>
          </tr>
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_column ltx_th_row ltx_border_t">Sample count</th>
            <th class="ltx_td ltx_th ltx_th_column ltx_border_t">992</th>
            <th class="ltx_td ltx_th ltx_th_column ltx_border_t">992</th>
          </tr>
        </thead>
        <tbody class="ltx_tbody">
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_row">Spread</th>
            <td class="ltx_td">0.0340</td>
            <td class="ltx_td">0.0213</td>
          </tr>
        </tbody>
      </table>
      <table class="ltx_tabular ltx_guessed_headers">
        <thead>
          <tr>
            <th class="ltx_td ltx_border_tt">Field</th>
            <th class="ltx_td ltx_border_tt">Mode</th>
          </tr>
          <tr>
            <th class="ltx_td ltx_border_t">Encoder</th>
            <th class="ltx_td ltx_border_t">Frozen</th>
          </tr>
        </thead>
        <tbody>
          <tr><td>Decoder</td><td>Tuned</td></tr>
        </tbody>
      </table>
      <table class="ltx_tabular ltx_guessed_headers">
        <thead>
          <tr><th>Metric</th><th>Value</th></tr>
          <tr><th>Count</th><th>42</th></tr>
        </thead>
        <tbody>
          <tr><td>Rate</td><td>0.5</td></tr>
        </tbody>
      </table>
      <table class="ltx_tabular">
        <thead>
          <tr><th colspan="2">Section</th></tr>
          <tr><th>Key</th><th>Label</th></tr>
        </thead>
        <tbody>
          <tr><td>Alpha</td><td>Beta</td></tr>
        </tbody>
      </table>
    </article></body></html>
    """
    md = convert(html).markdown

    assert (
        "| **Metric** | **Base** | **Ours** |\n"
        "| --- | --- | --- |\n"
        "| Sample count | 992 | 992 |\n"
        "| Spread | 0.0340 | 0.0213 |"
    ) in md
    assert ("| Field | Mode |\n| --- | --- |\n| Encoder | Frozen |\n| Decoder | Tuned |") in md
    assert ("| Metric | Value |\n| --- | --- |\n| Count | 42 |\n| Rate | 0.5 |") in md
    assert ("| Section |  |\n| --- | --- |\n| Key | Label |\n| Alpha | Beta |") in md


def test_convert_drops_completely_empty_columns_and_all_empty_tables() -> None:
    # Spacer columns empty in header and every body row (arXiv 2103.00020v1 #A1.T10.2,
    # 2402.18614v1 #S3.T1.7) are dropped, while columns with either a header label or body values
    # stay. A strut-only table whose cells are all empty (arXiv 2312.10275v2 #p1.1) is omitted.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular">
        <tr>
          <td class="ltx_td"></td>
          <td class="ltx_td ltx_border_r">Variant</td>
          <td class="ltx_td"></td>
          <td class="ltx_td">Score</td>
          <td class="ltx_td">Notes</td>
          <td class="ltx_td"></td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t" rowspan="2">Family-A</td>
          <td class="ltx_td ltx_border_r ltx_border_t">Small</td>
          <td class="ltx_td ltx_border_t"></td>
          <td class="ltx_td ltx_border_t">81.1</td>
          <td class="ltx_td ltx_border_t"></td>
          <td class="ltx_td ltx_border_t"></td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_r">Large</td>
          <td class="ltx_td"></td>
          <td class="ltx_td">89.2</td>
          <td class="ltx_td"></td>
          <td class="ltx_td"></td>
        </tr>
      </table>
      <table id="p1.1" class="ltx_tabular ltx_align_top">
        <tbody>
          <tr><td><span class="ltx_rule" style="width:0.0pt;height:24.0pt;"></span></td></tr>
        </tbody>
      </table>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 1
    assert result.markdown == (
        "|  | Variant | Score | Notes |\n"
        "| --- | --- | --- | --- |\n"
        "| Family-A | Small | 81.1 |  |\n"
        "| Family-A | Large | 89.2 |  |"
    )


def test_convert_splits_vertically_stacked_subtables_on_full_double_rules() -> None:
    # The structure of arXiv 2012.15671v5 (#S5.T1, #S5.T2, #S5.T3) and 2402.19173v1 (#S7.T10.5):
    # one <table> stacks multiple subtables separated by full-width ltx_border_tt non-numeric
    # header rows. Each subtable merges its own header and drops its own empty columns while
    # staying inside the single table block separated by blank lines.
    html = """
    <html><body><article class="ltx_document">
      <figure id="S5.T1" class="ltx_table">
        <table class="ltx_tabular"><tbody>
          <tr>
            <td class="ltx_td ltx_border_tt">Bilingual</td>
            <td class="ltx_td ltx_border_tt">WMT-14</td>
            <td class="ltx_td ltx_border_tt" colspan="2">TED</td>
            <td class="ltx_td ltx_border_tt"></td>
          </tr>
          <tr>
            <td class="ltx_td ltx_border_t">En-X</td>
            <td class="ltx_td ltx_border_t">De</td>
            <td class="ltx_td ltx_border_t">Es</td>
            <td class="ltx_td ltx_border_t">Fr</td>
            <td class="ltx_td ltx_border_t"></td>
          </tr>
          <tr>
            <td class="ltx_td ltx_border_t">BPE-30K</td>
            <td class="ltx_td ltx_border_t">27.3</td>
            <td class="ltx_td ltx_border_t">39.1</td>
            <td class="ltx_td ltx_border_t">38.4</td>
            <td class="ltx_td ltx_border_t"></td>
          </tr>
          <tr>
            <td class="ltx_td">VOLT</td>
            <td class="ltx_td">27.8</td>
            <td class="ltx_td">39.6</td>
            <td class="ltx_td">39.0</td>
            <td class="ltx_td"></td>
          </tr>
          <tr>
            <td class="ltx_td ltx_border_tt">X-En</td>
            <td class="ltx_td ltx_border_tt">De</td>
            <td class="ltx_td ltx_border_tt">Es</td>
            <td class="ltx_td ltx_border_tt">Fr</td>
            <td class="ltx_td ltx_border_tt">Avg</td>
          </tr>
          <tr>
            <td class="ltx_td ltx_border_t">BPE-30K</td>
            <td class="ltx_td ltx_border_t">31.0</td>
            <td class="ltx_td ltx_border_t">40.2</td>
            <td class="ltx_td ltx_border_t">39.5</td>
            <td class="ltx_td ltx_border_t">36.9</td>
          </tr>
          <tr>
            <td class="ltx_td">VOLT</td>
            <td class="ltx_td">31.5</td>
            <td class="ltx_td">40.8</td>
            <td class="ltx_td">40.1</td>
            <td class="ltx_td">37.5</td>
          </tr>
          <tr>
            <td class="ltx_td ltx_border_tt">Vocab</td>
            <td class="ltx_td ltx_border_tt">WMT-14</td>
            <td class="ltx_td ltx_border_tt" colspan="2">TED</td>
            <td class="ltx_td ltx_border_tt"></td>
          </tr>
          <tr>
            <td class="ltx_td ltx_border_t">Size (K)</td>
            <td class="ltx_td ltx_border_t">De</td>
            <td class="ltx_td ltx_border_t">Es</td>
            <td class="ltx_td ltx_border_t">Fr</td>
            <td class="ltx_td ltx_border_t"></td>
          </tr>
          <tr>
            <td class="ltx_td ltx_border_t">BPE-30K</td>
            <td class="ltx_td ltx_border_t">30</td>
            <td class="ltx_td ltx_border_t">30</td>
            <td class="ltx_td ltx_border_t">30</td>
            <td class="ltx_td ltx_border_t"></td>
          </tr>
          <tr>
            <td class="ltx_td">VOLT</td>
            <td class="ltx_td">11</td>
            <td class="ltx_td">12</td>
            <td class="ltx_td">10</td>
            <td class="ltx_td"></td>
          </tr>
        </tbody></table>
      </figure>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 1
    assert result.blocks[0].id == "S5.T1"
    assert result.blocks[0].type == "table"
    assert result.markdown == (
        "| Bilingual En-X | WMT-14 De | TED / Es | TED / Fr |\n"
        "| --- | --- | --- | --- |\n"
        "| BPE-30K | 27.3 | 39.1 | 38.4 |\n"
        "| VOLT | 27.8 | 39.6 | 39.0 |\n\n"
        "| X-En | De | Es | Fr | Avg |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| BPE-30K | 31.0 | 40.2 | 39.5 | 36.9 |\n"
        "| VOLT | 31.5 | 40.8 | 40.1 | 37.5 |\n\n"
        "| Vocab Size (K) | WMT-14 De | TED / Es | TED / Fr |\n"
        "| --- | --- | --- | --- |\n"
        "| BPE-30K | 30 | 30 | 30 |\n"
        "| VOLT | 11 | 12 | 10 |"
    )


def test_convert_does_not_split_tables_on_single_rules_numeric_totals_or_rowspans() -> None:
    # Negative cases: single ltx_border_t midrule, numeric ltx_border_tt rows (including Total /
    # Average rows), trailing single-row ltx_border_tt footer, and ltx_border_tt crossing a
    # rowspan must all stay a single Markdown table.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_tt">Model</td>
          <td class="ltx_td ltx_border_tt">De</td>
          <td class="ltx_td ltx_border_tt">Fr</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Base</td>
          <td class="ltx_td ltx_border_t">28.0</td>
          <td class="ltx_td ltx_border_t">35.0</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Group B</td>
          <td class="ltx_td ltx_border_t">De</td>
          <td class="ltx_td ltx_border_t">Fr</td>
        </tr>
        <tr>
          <td class="ltx_td">Ours</td>
          <td class="ltx_td">29.1</td>
          <td class="ltx_td">36.2</td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_tt">Model</td>
          <td class="ltx_td ltx_border_tt">Acc</td>
          <td class="ltx_td ltx_border_tt">F1</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">A</td>
          <td class="ltx_td ltx_border_t">80.0</td>
          <td class="ltx_td ltx_border_t">79.0</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_tt">Average</td>
          <td class="ltx_td ltx_border_tt">82.0</td>
          <td class="ltx_td ltx_border_tt">81.0</td>
        </tr>
        <tr>
          <td class="ltx_td">Total</td>
          <td class="ltx_td">100.0</td>
          <td class="ltx_td">100.0</td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_tt">Group</td>
          <td class="ltx_td ltx_border_tt">Metric</td>
          <td class="ltx_td ltx_border_tt">Val</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t" rowspan="3">Span</td>
          <td class="ltx_td ltx_border_t">M1</td>
          <td class="ltx_td ltx_border_t">1.0</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_tt">Sub</td>
          <td class="ltx_td ltx_border_tt">Label</td>
        </tr>
        <tr>
          <td class="ltx_td">M2</td>
          <td class="ltx_td">2.0</td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_tt">Key</td>
          <td class="ltx_td ltx_border_tt">Value</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Alpha</td>
          <td class="ltx_td ltx_border_t">10</td>
        </tr>
        <tr>
          <td class="ltx_td">Beta</td>
          <td class="ltx_td">20</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_tt">Total</td>
          <td class="ltx_td ltx_border_tt">N/A</td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 4
    assert result.blocks[0].markdown == (
        "| Model | De | Fr |\n"
        "| --- | --- | --- |\n"
        "| Base | 28.0 | 35.0 |\n"
        "| Group B | De | Fr |\n"
        "| Ours | 29.1 | 36.2 |"
    )
    assert result.blocks[1].markdown == (
        "| Model | Acc | F1 |\n"
        "| --- | --- | --- |\n"
        "| A | 80.0 | 79.0 |\n"
        "| Average | 82.0 | 81.0 |\n"
        "| Total | 100.0 | 100.0 |"
    )
    assert result.blocks[2].markdown == (
        "| Group | Metric | Val |\n"
        "| --- | --- | --- |\n"
        "| Span | M1 | 1.0 |\n"
        "| Span | Sub | Label |\n"
        "| Span | M2 | 2.0 |"
    )
    assert result.blocks[3].markdown == (
        "| Key | Value |\n| --- | --- |\n| Alpha | 10 |\n| Beta | 20 |\n| Total | N/A |"
    )


def test_convert_renders_span_based_ltx_tabular_inside_paragraph_and_standalone() -> None:
    # Trimmed from arXiv 2402.19173v1 (CC BY-SA 4.0, #S7.T22): HTML5 forbids <table> inside <p>,
    # so LaTeXML emits <span class="ltx_tabular"> with ltx_tbody/ltx_tr/ltx_td and sibling
    # <span class="ltx_caption"> inside a minipage.
    html = """
    <html><body><article class="ltx_document">
      <figure id="S7.T22" class="ltx_table">
        <div class="ltx_flex_figure ltx_flex_table">
          <div class="ltx_flex_cell ltx_flex_size_1">
            <p id="S7.T22.3" class="ltx_p ltx_figure_panel">
              <span class="ltx_block ltx_minipage">
                <span class="ltx_caption"><span class="ltx_tag">Table 21: </span>WinoBias.</span>
                <span id="S7.T22.3.tab" class="ltx_tabular">
                  <span class="ltx_tbody">
                    <span class="ltx_tr">
                      <span class="ltx_td ltx_border_tt"><span
                        class="ltx_font_bold">Model</span></span>
                      <span class="ltx_td ltx_border_tt"><span
                        class="ltx_font_bold">Avg</span></span>
                    </span>
                    <span class="ltx_tr">
                      <span class="ltx_td ltx_border_t">StarCoder2-3B</span>
                      <span class="ltx_td ltx_border_t">0.27</span>
                    </span>
                  </span>
                </span>
              </span>
            </p>
          </div>
        </div>
      </figure>
      <p>Intro <em>note</em>
        <span class="ltx_tabular">
          <span class="ltx_tr"><span class="ltx_th">A</span><span class="ltx_th">B</span></span>
          <span class="ltx_tr"><span class="ltx_td">1</span><span class="ltx_td">2</span></span>
        </span>
        trailing text.
      </p>
    </article></body></html>
    """
    result = convert(html)

    assert result.blocks[0].type == "table"
    assert result.blocks[0].markdown == (
        "**Table 21:** WinoBias.\n\n"
        "| **Model** | **Avg** |\n"
        "| --- | --- |\n"
        "| StarCoder2-3B | 0.27 |"
    )
    assert result.blocks[1].markdown == (
        "Intro *note*\n\n| A | B |\n| --- | --- |\n| 1 | 2 |\n\ntrailing text."
    )


def test_convert_drops_all_empty_table_body_rows() -> None:
    # Trimmed from arXiv 2412.18716v2 (CC BY 4.0, #A3.T1.7.1): LaTeXML emits an all-empty trailing
    # <tr> carrying ltx_border_tt solely for the bottom double horizontal rule.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular"><tbody>
        <tr class="ltx_tr"><th class="ltx_th">Group</th><th class="ltx_th">Count</th></tr>
        <tr class="ltx_tr">
          <td class="ltx_td ltx_border_t">High-school</td>
          <td class="ltx_td ltx_border_t">6</td>
        </tr>
        <tr class="ltx_tr">
          <th class="ltx_td ltx_border_tt"></th>
          <td class="ltx_td ltx_border_tt"></td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    assert convert(html).markdown == "| Group | Count |\n| --- | --- |\n| High-school | 6 |"


def test_convert_joins_wrapped_headers_merges_emphasis_and_separates_column_groups() -> None:
    # Real LaTeXML header structures: arXiv 2212.00776 (#A2.T11.5 wrapped hyphenated/slash cells,
    # #S5.T7.5 unruled same-column wrap alongside colspan group), 2512.14480 (#S4.T7.3 partial
    # \cmidrule separating 1-column and multi-column groups), and 2608.02792 (#S4.T2.1 / #S6.T5.1
    # 3-level mixed bold-italic and bold headers).
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular"><tbody>
        <tr>
          <th class="ltx_td ltx_border_tt" rowspan="2"><span
            class="ltx_text ltx_font_bold">Hyperparameters</span></th>
          <td class="ltx_td ltx_border_tt"><span class="ltx_text ltx_font_bold">Tiny /</span></td>
          <td class="ltx_td ltx_border_tt"><span class="ltx_text ltx_font_bold">Fine-</span></td>
          <td class="ltx_td ltx_border_tt"><span
            class="ltx_text ltx_font_italic">Score -</span></td>
          <td class="ltx_td ltx_border_tt">A--</td>
        </tr>
        <tr>
          <td class="ltx_td"><span class="ltx_text ltx_font_bold">Small</span></td>
          <td class="ltx_td"><span class="ltx_text ltx_font_bold">tune</span></td>
          <td class="ltx_td"><span class="ltx_text ltx_font_italic">raw</span></td>
          <td class="ltx_td">B</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Epochs</td>
          <td class="ltx_td ltx_border_t">300</td>
          <td class="ltx_td ltx_border_t">30</td>
          <td class="ltx_td ltx_border_t">1.0</td>
          <td class="ltx_td ltx_border_t">2.0</td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <th class="ltx_td ltx_border_tt" rowspan="2"><span
            class="ltx_text ltx_font_bold">Model</span></th>
          <th class="ltx_td ltx_border_tt"><span
            class="ltx_text ltx_font_bold">Class ↑</span></th>
          <th class="ltx_td ltx_border_tt" colspan="2"><span
            class="ltx_text ltx_font_bold">Segmentation ↑</span></th>
          <th class="ltx_td ltx_border_tt"><span
            class="ltx_text ltx_font_bold">Training</span></th>
        </tr>
        <tr>
          <th class="ltx_td ltx_border_t"><span
            class="ltx_text ltx_font_bold">ImageNet-1K</span></th>
          <th class="ltx_td ltx_border_t"><span
            class="ltx_text ltx_font_bold">PASCAL</span></th>
          <th class="ltx_td ltx_border_t"><span
            class="ltx_text ltx_font_bold">ADE20k</span></th>
          <th class="ltx_td"><span class="ltx_text ltx_font_bold">Strategy</span></th>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">CLIP</td>
          <td class="ltx_td ltx_border_t">75.6</td>
          <td class="ltx_td ltx_border_t">57.8</td>
          <td class="ltx_td ltx_border_t">28.0</td>
          <td class="ltx_td ltx_border_t">Base</td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_tt" rowspan="3"><span
            class="ltx_text ltx_font_bold">Method</span></td>
          <td class="ltx_td ltx_border_tt" colspan="2"><span
            class="ltx_text ltx_font_bold ltx_font_italic">Cityscapes</span>
            (mIoU<math alttext="\\uparrow" display="inline">↑</math>)</td>
          <td class="ltx_td ltx_border_tt" colspan="2"><span
            class="ltx_text ltx_font_bold ltx_font_italic">Output 448</span></td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t" colspan="2"><span
            class="ltx_text ltx_font_bold">DINO</span></td>
          <td class="ltx_td ltx_border_t" colspan="2"><span
            class="ltx_text ltx_font_bold">768-d</span></td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t"><span class="ltx_text ltx_font_bold">v3-S</span></td>
          <td class="ltx_td ltx_border_t"><span class="ltx_text ltx_font_bold">v3-B</span></td>
          <td class="ltx_td ltx_border_t"><span class="ltx_text ltx_font_bold">FPS</span></td>
          <td class="ltx_td ltx_border_t"><span class="ltx_text ltx_font_bold">GB</span></td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Ours</td>
          <td class="ltx_td ltx_border_t">81.2</td>
          <td class="ltx_td ltx_border_t">82.4</td>
          <td class="ltx_td ltx_border_t">120</td>
          <td class="ltx_td ltx_border_t">1.4</td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    result = convert(html)

    assert result.blocks[0].markdown == (
        "| **Hyperparameters** | **Tiny / Small** | **Fine-tune** | *Score - raw* | A-- B |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| Epochs | 300 | 30 | 1.0 | 2.0 |"
    )
    assert result.blocks[1].markdown == (
        "| **Model** | **Class ↑ / ImageNet-1K** | **Segmentation ↑ / PASCAL** "
        "| **Segmentation ↑ / ADE20k** | **Training Strategy** |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| CLIP | 75.6 | 57.8 | 28.0 | Base |"
    )
    assert result.blocks[2].markdown == (
        r"| **Method** | ***Cityscapes*** (mIoU$\uparrow$) / **DINO / v3-S** "
        r"| ***Cityscapes*** (mIoU$\uparrow$) / **DINO / v3-B** "
        "| ***Output 448*** / **768-d / FPS** | ***Output 448*** / **768-d / GB** |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| Ours | 81.2 | 82.4 | 120 | 1.4 |"
    )


def test_convert_header_emphasis_merging_respects_escaped_asterisks_and_mismatched_levels() -> None:
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular"><tbody>
        <tr>
          <th class="ltx_td ltx_border_tt">Model*</th>
          <th class="ltx_td ltx_border_tt"><span
            class="ltx_text ltx_font_bold">Alpha*</span></th>
          <th class="ltx_td ltx_border_tt"><span
            class="ltx_text ltx_font_bold ltx_font_italic">Top</span></th>
          <th class="ltx_td ltx_border_tt"><span
            class="ltx_text ltx_font_bold ltx_font_italic">Both</span></th>
        </tr>
        <tr>
          <th class="ltx_td"><span class="ltx_text ltx_font_italic">sub</span></th>
          <th class="ltx_td"><span class="ltx_text ltx_font_bold">Beta</span></th>
          <th class="ltx_td"><span class="ltx_text ltx_font_bold">Sub</span></th>
          <th class="ltx_td"><span
            class="ltx_text ltx_font_bold ltx_font_italic">Lines</span></th>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">A</td>
          <td class="ltx_td ltx_border_t">1</td>
          <td class="ltx_td ltx_border_t">2</td>
          <td class="ltx_td ltx_border_t">3</td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"| Model\* *sub* | **Alpha\* Beta** | ***Top*** **Sub** | ***Both Lines*** |" + "\n"
        "| --- | --- | --- | --- |\n"
        "| A | 1 | 2 | 3 |"
    )


def test_convert_parses_latexml_colspan_and_rowspan_classes_on_span_tables() -> None:
    # Trimmed from arXiv 1910.11555v2 (#S4.T2): span-based ltx_tabular encodes spans via
    # `ltx_colspan_N` / `ltx_rowspan_N` classes instead of HTML attributes.
    html = """
    <html><body><article class="ltx_document">
      <span class="ltx_tabular ltx_guessed_headers">
        <span class="ltx_tbody">
          <span class="ltx_tr">
            <span class="ltx_td ltx_th ltx_th_row ltx_border_t"></span>
            <span class="ltx_td ltx_border_t ltx_colspan ltx_colspan_2">WMT14</span>
            <span class="ltx_td ltx_border_t">IWSLT14</span>
            <span class="ltx_td ltx_border_t"></span>
            <span class="ltx_td ltx_border_t"></span>
          </span>
          <span class="ltx_tr">
            <span class="ltx_td ltx_th ltx_th_row"><span
              class="ltx_text ltx_font_bold">Models</span></span>
            <span class="ltx_td">En-De</span>
            <span class="ltx_td">De-En</span>
            <span class="ltx_td">De-En</span>
            <span class="ltx_td">Latency</span>
            <span class="ltx_td">Speedup</span>
          </span>
          <span class="ltx_tr">
            <span class="ltx_td ltx_th ltx_th_row ltx_border_t ltx_rowspan ltx_rowspan_2"
              >LSTM</span>
            <span class="ltx_td ltx_border_t">24.60</span>
            <span class="ltx_td ltx_border_t">/</span>
            <span class="ltx_td ltx_border_t">28.53</span>
            <span class="ltx_td ltx_border_t">387ms</span>
            <span class="ltx_td ltx_border_t">1.00</span>
          </span>
          <span class="ltx_tr">
            <span class="ltx_td">25.10</span>
            <span class="ltx_td">29.00</span>
            <span class="ltx_td">29.40</span>
            <span class="ltx_td">200ms</span>
            <span class="ltx_td">1.93</span>
          </span>
        </span>
      </span>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "| **Models** | WMT14 / En-De | WMT14 / De-En | IWSLT14 De-En | Latency | Speedup |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| LSTM | 24.60 | / | 28.53 | 387ms | 1.00 |\n"
        "| LSTM | 25.10 | 29.00 | 29.40 | 200ms | 1.93 |"
    )


def test_convert_keeps_row_header_only_tables_headerless_without_merging_or_splitting() -> None:
    # Structure from arXiv 2203.08773v1 (#S4.T7): every row carries ltx_th_row with no
    # ltx_th_column and a double rule separates two example groups; none of the rows are column
    # headers. Tables whose row 0 has ltx_th_row but is separated from row 1 by a full rule
    # (arXiv 2506.13124v1 #S3.T2.2) keep row 0 as the column header.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular ltx_guessed_headers">
        <tbody class="ltx_tbody">
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_row ltx_border_tt">Document</th>
            <td class="ltx_td ltx_border_tt">First passage text.</td>
          </tr>
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_row">Summary</th>
            <td class="ltx_td">Short summary text.</td>
          </tr>
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_row">REINA 1</th>
            <td class="ltx_td">Retrieved example one.</td>
          </tr>
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_row">REINA 2</th>
            <td class="ltx_td">Retrieved example two.</td>
          </tr>
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_row ltx_border_tt">Question</th>
            <td class="ltx_td ltx_border_tt">What happened?</td>
          </tr>
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_row">Answer</th>
            <td class="ltx_td">Warm room.</td>
          </tr>
        </tbody>
      </table>
      <table class="ltx_tabular ltx_guessed_headers">
        <tbody class="ltx_tbody">
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_row ltx_border_t">Parameter</th>
            <td class="ltx_td ltx_border_t">Prior</td>
          </tr>
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_row ltx_border_t">Alpha</th>
            <td class="ltx_td ltx_border_t">Uniform</td>
          </tr>
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_row">Beta</th>
            <td class="ltx_td">Normal</td>
          </tr>
        </tbody>
      </table>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 2
    assert result.blocks[0].markdown == (
        "|  |  |\n"
        "| --- | --- |\n"
        "| Document | First passage text. |\n"
        "| Summary | Short summary text. |\n"
        "| REINA 1 | Retrieved example one. |\n"
        "| REINA 2 | Retrieved example two. |\n"
        "| Question | What happened? |\n"
        "| Answer | Warm room. |"
    )
    assert result.blocks[1].markdown == (
        "| Parameter | Prior |\n| --- | --- |\n| Alpha | Uniform |\n| Beta | Normal |"
    )


def test_convert_does_not_split_table_on_full_width_group_label_rows_with_double_rules() -> None:
    # Structure from arXiv 2505.05741v2 (#S3.T1, #S4.T2): full-width group-label rows carrying
    # ltx_border_tt divide model families inside one table without introducing new column headers.
    html = """
    <html><body><article class="ltx_document">
      <figure id="S3.T1" class="ltx_table">
        <table class="ltx_tabular">
          <tr class="ltx_tr">
            <td class="ltx_td ltx_border_tt"><span class="ltx_text ltx_font_bold">Method</span></td>
            <td class="ltx_td ltx_border_tt"><span class="ltx_text ltx_font_bold">AP</span></td>
            <td class="ltx_td ltx_border_tt"><span class="ltx_text ltx_font_bold">GFLOPs</span></td>
          </tr>
          <tr class="ltx_tr">
            <td class="ltx_td ltx_border_tt" colspan="3"><span
              class="ltx_text ltx_font_italic">Non-end-to-end Object Detectors</span></td>
          </tr>
          <tr class="ltx_tr">
            <td class="ltx_td">Cascade R-CNN</td>
            <td class="ltx_td">15.1</td>
            <td class="ltx_td">88.7</td>
          </tr>
          <tr class="ltx_tr">
            <td class="ltx_td">DNTR</td>
            <td class="ltx_td">26.2</td>
            <td class="ltx_td">298.1</td>
          </tr>
          <tr class="ltx_tr">
            <td class="ltx_td ltx_border_tt" colspan="3"><span
              class="ltx_text ltx_font_italic">End-to-end Object Detectors</span></td>
          </tr>
          <tr class="ltx_tr">
            <td class="ltx_td">DETR-DC5</td>
            <td class="ltx_td">10.4</td>
            <td class="ltx_td">113.1</td>
          </tr>
          <tr class="ltx_tr">
            <td class="ltx_td">Dome-DETR-L</td>
            <td class="ltx_td">39.0</td>
            <td class="ltx_td">376.4</td>
          </tr>
        </table>
      </figure>
      <table class="ltx_tabular">
        <tr class="ltx_tr">
          <td class="ltx_td ltx_border_tt">Model</td>
          <td class="ltx_td ltx_border_tt">Acc</td>
          <td class="ltx_td ltx_border_tt">F1</td>
        </tr>
        <tr class="ltx_tr">
          <td class="ltx_td ltx_border_t">Base</td>
          <td class="ltx_td ltx_border_t">70.1</td>
          <td class="ltx_td ltx_border_t">68.5</td>
        </tr>
        <tr class="ltx_tr">
          <td class="ltx_td ltx_border_tt">Group B</td>
          <td class="ltx_td ltx_border_tt"></td>
          <td class="ltx_td ltx_border_tt"></td>
        </tr>
        <tr class="ltx_tr">
          <td class="ltx_td">Ours</td>
          <td class="ltx_td">81.2</td>
          <td class="ltx_td">80.4</td>
        </tr>
      </table>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 2
    assert result.blocks[0].markdown == (
        "| **Method** | **AP** | **GFLOPs** |\n"
        "| --- | --- | --- |\n"
        "| *Non-end-to-end Object Detectors* |  |  |\n"
        "| Cascade R-CNN | 15.1 | 88.7 |\n"
        "| DNTR | 26.2 | 298.1 |\n"
        "| *End-to-end Object Detectors* |  |  |\n"
        "| DETR-DC5 | 10.4 | 113.1 |\n"
        "| Dome-DETR-L | 39.0 | 376.4 |"
    )
    assert result.blocks[1].markdown == (
        "| Model | Acc | F1 |\n"
        "| --- | --- | --- |\n"
        "| Base | 70.1 | 68.5 |\n"
        "| Group B |  |  |\n"
        "| Ours | 81.2 | 80.4 |"
    )


def test_convert_rewrites_vertical_bars_inside_table_math_without_breaking_text_pipes() -> None:
    # Trimmed math patterns from arXiv 2106.09685v2 (#S3.T1, #S7.T7), plus delimiter prefixes,
    # pre-escaped \\|, mixed math/text pipes, inline code with $, and currency signs.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td">Expr | Note</td>
          <td class="ltx_td">Metric | <math alttext="P(y|x)" display="inline"></math></td>
        </tr>
        <tr>
          <td class="ltx_td"><math alttext="|\\Theta|" display="inline"></math></td>
          <td class="ltx_td"><math alttext="||U^{\\top}W_{q}V^{\\top}||_{F}="
            display="inline"></math></td>
        </tr>
        <tr>
          <td class="ltx_td"><math alttext="||W_{q}||_{F}=61.95" display="inline"></math></td>
          <td class="ltx_td"><math alttext="||\\Delta W_{q}||_{F}=6.91"
            display="inline"></math></td>
        </tr>
        <tr>
          <td class="ltx_td"><math alttext="\\|x\\|_{2}" display="inline"></math></td>
          <td class="ltx_td"><math
            alttext="\\left|x\\right| + \\left\\|x\\right\\| + \\big|a\\big| + \\left||x|\\right|"
            display="inline"></math></td>
        </tr>
        <tr>
          <td class="ltx_td"><math alttext="a \\\\ |b|" display="inline"></math></td>
          <td class="ltx_td"><code>$a | b$</code> and $5 | $10</td>
        </tr>
        <tr>
          <td class="ltx_td"><math alttext="|x|" display="block"></math></td>
          <td class="ltx_td">plain | <math alttext="|z|" display="inline"></math></td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        r"| Expr \| Note | Metric \| $P(y\vert x)$ |"
        "\n| --- | --- |\n"
        r"| $\vert\Theta\vert$ | $\Vert U^{\top}W_{q}V^{\top}\Vert_{F}=$ |"
        "\n"
        r"| $\Vert W_{q}\Vert_{F}=61.95$ | $\Vert\Delta W_{q}\Vert_{F}=6.91$ |"
        "\n"
        r"| $\Vert x\Vert_{2}$ | $\left\vert x\right\vert + \left\Vert x\right\Vert"
        r" + \big\vert a\big\vert + \left\vert\vert x\vert\right\vert$ |"
        "\n"
        r"| $a \\ \vert b\vert$ | `$a \| b$` and $5 \| $10 |"
        "\n"
        r"| $$ \vert x\vert $$ | plain \| $\vert z\vert$ |"
    )


def test_convert_merges_multi_row_header_bounded_by_thick_top_rule() -> None:
    # Structure from arXiv 2106.09685v2 (#S5.T4 and #S7.T5): LaTeXML emits ltx_border_ttt for
    # booktabs \\toprule on row 0; multi-row headers above the first full ltx_border_t still merge.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular"><tbody>
        <tr class="ltx_tr">
          <td class="ltx_td ltx_border_r ltx_border_ttt" rowspan="2">Model&amp;Method</td>
          <td class="ltx_td ltx_border_r ltx_border_ttt"># Trainable</td>
          <td class="ltx_td ltx_border_ttt">WikiSQL</td>
          <td class="ltx_td ltx_border_ttt">MNLI-m</td>
        </tr>
        <tr class="ltx_tr">
          <td class="ltx_td ltx_border_r">Parameters</td>
          <td class="ltx_td ltx_border_t">Acc. (%)</td>
          <td class="ltx_td ltx_border_t">Acc. (%)</td>
        </tr>
        <tr class="ltx_tr">
          <td class="ltx_td ltx_border_r ltx_border_t">GPT-3 (FT)</td>
          <td class="ltx_td ltx_border_r ltx_border_t">175B</td>
          <td class="ltx_td ltx_border_t">73.8</td>
          <td class="ltx_td ltx_border_t">89.5</td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr class="ltx_tr">
          <td class="ltx_td ltx_border_r ltx_border_ttt"></td>
          <td class="ltx_td ltx_border_ttt" colspan="2"># of Trainable Parameters = 18M</td>
        </tr>
        <tr class="ltx_tr">
          <td class="ltx_td ltx_border_r ltx_border_t">Weight Type</td>
          <td class="ltx_td ltx_border_t"><math alttext="W_{q}" display="inline"></math></td>
          <td class="ltx_td ltx_border_t"><math alttext="W_{v}" display="inline"></math></td>
        </tr>
        <tr class="ltx_tr">
          <td class="ltx_td ltx_border_r">Rank</td>
          <td class="ltx_td">8</td>
          <td class="ltx_td">8</td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 2
    assert result.blocks[0].markdown == (
        "| Model&Method | # Trainable Parameters | WikiSQL / Acc. (%) | MNLI-m / Acc. (%) |\n"
        "| --- | --- | --- | --- |\n"
        "| GPT-3 (FT) | 175B | 73.8 | 89.5 |"
    )
    assert result.blocks[1].markdown == (
        "| Weight Type | # of Trainable Parameters = 18M / $W_{q}$ "
        "| # of Trainable Parameters = 18M / $W_{v}$ |\n"
        "| --- | --- | --- |\n"
        "| Rank | 8 | 8 |"
    )


def test_convert_recognizes_bottom_border_and_thick_rules_symmetrically() -> None:
    # LaTeXML can place horizontal rules on the bottom of row r-1 (ltx_border_b / ltx_border_bb)
    # as well as on the top of row r (ltx_border_t / ltx_border_tt / ltx_border_ttt). Both sides
    # define the same row boundary for header merging, partial cmidrules, and stacked subtables.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_tt ltx_border_b" rowspan="2">Model</td>
          <td class="ltx_td ltx_border_tt ltx_border_b">Vision</td>
          <td class="ltx_td ltx_border_tt">Training</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_b">Top-1</td>
          <td class="ltx_td ltx_border_b">Epochs</td>
        </tr>
        <tr>
          <td class="ltx_td">ResNet</td>
          <td class="ltx_td">76.1</td>
          <td class="ltx_td">90</td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_tt">Model</td>
          <td class="ltx_td ltx_border_tt">Acc</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t ltx_border_bb">Base</td>
          <td class="ltx_td ltx_border_t ltx_border_bb">80.0</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_b">Task</td>
          <td class="ltx_td ltx_border_b">F1</td>
        </tr>
        <tr>
          <td class="ltx_td">NER</td>
          <td class="ltx_td">91.2</td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_ttt">Model</td>
          <td class="ltx_td ltx_border_ttt">Score</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">A</td>
          <td class="ltx_td ltx_border_t">1.0</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_ttt">Dataset</td>
          <td class="ltx_td ltx_border_ttt">BLEU</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">WMT</td>
          <td class="ltx_td ltx_border_t">32.5</td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 3
    assert result.blocks[0].markdown == (
        "| Model | Vision / Top-1 | Training Epochs |\n| --- | --- | --- |\n| ResNet | 76.1 | 90 |"
    )
    assert result.blocks[1].markdown == (
        "| Model | Acc |\n| --- | --- |\n| Base | 80.0 |\n\n"
        "| Task | F1 |\n| --- | --- |\n| NER | 91.2 |"
    )
    assert result.blocks[2].markdown == (
        "| Model | Score |\n| --- | --- |\n| A | 1.0 |\n\n"
        "| Dataset | BLEU |\n| --- | --- |\n| WMT | 32.5 |"
    )


def test_convert_detects_math_uncertainty_delta_and_annotated_numeric_body_rows() -> None:
    # Body rows holding math-wrapped numbers, ± uncertainties, parenthesized deltas, or
    # footnote/superscript marks are data rows and must not merge into headers or split subtables.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular ltx_guessed_headers">
        <thead>
          <tr><th>Method</th><th>Acc</th><th>Delta</th></tr>
          <tr>
            <th>Ours</th>
            <th><math alttext="91.2 \\pm 0.3" display="inline"></math></th>
            <th>38.3 (+5.6)</th>
          </tr>
        </thead>
        <tbody>
          <tr><td>Base</td><td>88.0</td><td>32.7</td></tr>
        </tbody>
      </table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_tt">Method</td>
          <td class="ltx_td ltx_border_tt">Score</td>
        </tr>
        <tr>
          <td class="ltx_td">Alpha</td>
          <td class="ltx_td">74.2<sup class="ltx_sup">†</sup></td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Beta</td>
          <td class="ltx_td ltx_border_t"><math alttext="75.0\\%" display="inline"></math></td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_tt">Model</td>
          <td class="ltx_td ltx_border_tt">Mean</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">A</td>
          <td class="ltx_td ltx_border_t"><math alttext="80.1" display="inline"></math></td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_tt">Average</td>
          <td class="ltx_td ltx_border_tt">81.5 ± 0.4</td>
        </tr>
        <tr>
          <td class="ltx_td">Best</td>
          <td class="ltx_td">83.0</td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 3
    assert result.blocks[0].markdown == (
        r"| Method | Acc | Delta |"
        "\n| --- | --- | --- |\n"
        r"| Ours | $91.2 \pm 0.3$ | 38.3 (+5.6) |"
        "\n| Base | 88.0 | 32.7 |"
    )
    assert result.blocks[1].markdown == (
        "| Method | Score |\n"
        "| --- | --- |\n"
        "| Alpha | 74.2<sup>†</sup> |\n"
        r"| Beta | $75.0\%$ |"
    )
    assert result.blocks[2].markdown == (
        "| Model | Mean |\n| --- | --- |\n| A | $80.1$ |\n| Average | 81.5 ± 0.4 |\n| Best | 83.0 |"
    )


def test_convert_merges_topless_ruled_grouped_headers_closed_by_body_rule() -> None:
    # The structure of arXiv 1612.03144v2 (#S5.T5), with invented text: row 0 groups columns with
    # partial colspans and has no top rule, row 1 holds non-numeric sub-labels below a full rule,
    # and a second full rule opens the body (both numeric and non-numeric bodies, and 3-level
    # grouped headers).
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular ltx_centering ltx_guessed_headers ltx_align_middle">
        <thead class="ltx_thead">
          <tr class="ltx_tr">
            <th class="ltx_td ltx_th ltx_th_column ltx_border_r"></th>
            <th class="ltx_td ltx_align_center ltx_th ltx_th_column ltx_border_r"
              colspan="2">Backbone-A</th>
            <th class="ltx_td ltx_align_center ltx_th ltx_th_column" colspan="2">Backbone-B</th>
          </tr>
          <tr class="ltx_tr">
            <th class="ltx_td ltx_align_center ltx_th ltx_th_column ltx_border_r ltx_border_t"
              >share weights?</th>
            <th class="ltx_td ltx_align_center ltx_th ltx_th_column ltx_border_r ltx_border_t"
              >AP<sub class="ltx_sub"><span class="ltx_text ltx_font_italic">@0.5</span></sub></th>
            <th class="ltx_td ltx_align_center ltx_th ltx_th_column ltx_border_r ltx_border_t"
              >AP</th>
            <th class="ltx_td ltx_align_center ltx_th ltx_th_column ltx_border_r ltx_border_t"
              >AP<sub class="ltx_sub"><span class="ltx_text ltx_font_italic">@0.5</span></sub></th>
            <th class="ltx_td ltx_align_center ltx_th ltx_th_column ltx_border_t">AP</th>
          </tr>
        </thead>
        <tbody class="ltx_tbody">
          <tr class="ltx_tr">
            <td class="ltx_td ltx_align_center ltx_border_r ltx_border_t">no</td>
            <td class="ltx_td ltx_align_center ltx_border_r ltx_border_t">56.9</td>
            <td class="ltx_td ltx_align_center ltx_border_r ltx_border_t">33.9</td>
            <td class="ltx_td ltx_align_center ltx_border_r ltx_border_t">58.0</td>
            <td class="ltx_td ltx_align_center ltx_border_t">35.0</td>
          </tr>
          <tr class="ltx_tr">
            <td class="ltx_td ltx_align_center ltx_border_r">yes</td>
            <td class="ltx_td ltx_align_center ltx_border_r"><span
              class="ltx_text ltx_font_bold">57.2</span></td>
            <td class="ltx_td ltx_align_center ltx_border_r"><span
              class="ltx_text ltx_font_bold">34.3</span></td>
            <td class="ltx_td ltx_align_center ltx_border_r"><span
              class="ltx_text ltx_font_bold">58.2</span></td>
            <td class="ltx_td ltx_align_center"><span
              class="ltx_text ltx_font_bold">35.2</span></td>
          </tr>
        </tbody>
      </table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td"></td>
          <td class="ltx_td" colspan="2">Encoder</td>
          <td class="ltx_td" colspan="2">Decoder</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Variant</td>
          <td class="ltx_td ltx_border_t">Fast</td>
          <td class="ltx_td ltx_border_t">Causal</td>
          <td class="ltx_td ltx_border_t">Fast</td>
          <td class="ltx_td ltx_border_t">Causal</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Model A</td>
          <td class="ltx_td ltx_border_t">✓</td>
          <td class="ltx_td ltx_border_t">✓</td>
          <td class="ltx_td ltx_border_t">✓</td>
          <td class="ltx_td ltx_border_t">✗</td>
        </tr>
        <tr>
          <td class="ltx_td">Model B</td>
          <td class="ltx_td">✗</td>
          <td class="ltx_td">✓</td>
          <td class="ltx_td">✓</td>
          <td class="ltx_td">✓</td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td"></td>
          <td class="ltx_td" colspan="4">Suite</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t"></td>
          <td class="ltx_td ltx_border_t" colspan="2">Split A</td>
          <td class="ltx_td ltx_border_t" colspan="2">Split B</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Method</td>
          <td class="ltx_td ltx_border_t">P</td>
          <td class="ltx_td ltx_border_t">R</td>
          <td class="ltx_td ltx_border_t">P</td>
          <td class="ltx_td ltx_border_t">R</td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Base</td>
          <td class="ltx_td ltx_border_t">80.1</td>
          <td class="ltx_td ltx_border_t">79.2</td>
          <td class="ltx_td ltx_border_t">81.0</td>
          <td class="ltx_td ltx_border_t">80.5</td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 3
    assert result.blocks[0].markdown == (
        "| share weights? | Backbone-A / AP<sub>@0.5</sub> | Backbone-A / AP "
        "| Backbone-B / AP<sub>@0.5</sub> | Backbone-B / AP |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| no | 56.9 | 33.9 | 58.0 | 35.0 |\n"
        "| yes | **57.2** | **34.3** | **58.2** | **35.2** |"
    )
    assert result.blocks[1].markdown == (
        "| Variant | Encoder / Fast | Encoder / Causal | Decoder / Fast | Decoder / Causal |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| Model A | ✓ | ✓ | ✓ | ✗ |\n"
        "| Model B | ✗ | ✓ | ✓ | ✓ |"
    )
    assert result.blocks[2].markdown == (
        "| Method | Suite / Split A / P | Suite / Split A / R "
        "| Suite / Split B / P | Suite / Split B / R |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| Base | 80.1 | 79.2 | 81.0 | 80.5 |"
    )


def test_convert_does_not_merge_body_banner_rowspan_or_single_rule_body_into_grouped_header() -> (
    None
):
    # Negative cases for grouped headers: a non-numeric body row under the sole header rule (with
    # no top rule or second rule below), a full-width section banner row below the header rule,
    # and a body row whose rowspan crosses into the next row must stay in the body.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular ltx_guessed_headers">
        <thead>
          <tr><th colspan="2">Measures</th><th>Old</th><th>New</th></tr>
          <tr>
            <th class="ltx_border_t">Baseline</th>
            <th class="ltx_border_t">Small</th>
            <th class="ltx_border_t">-</th>
            <th class="ltx_border_t">-</th>
          </tr>
        </thead>
        <tbody>
          <tr><td>Ours</td><td>Large</td><td>52.3</td><td>57.9</td></tr>
        </tbody>
      </table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <th class="ltx_border_tt" colspan="2">Method</th>
          <th class="ltx_border_tt">AP@0.5</th>
          <th class="ltx_border_tt">AP</th>
        </tr>
        <tr>
          <td class="ltx_border_t" colspan="4"><em>Baselines</em></td>
        </tr>
        <tr>
          <td class="ltx_border_t">Conv4</td>
          <td class="ltx_border_t">R50</td>
          <td class="ltx_border_t">53.1</td>
          <td class="ltx_border_t">31.6</td>
        </tr>
      </tbody></table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <th class="ltx_border_tt" colspan="2">Measures</th>
          <th class="ltx_border_tt">Old</th>
          <th class="ltx_border_tt">New</th>
        </tr>
        <tr>
          <th class="ltx_border_t" rowspan="2">Accuracy</th>
          <th class="ltx_border_t">Small</th>
          <td class="ltx_border_t">Good</td>
          <td class="ltx_border_t">Better</td>
        </tr>
        <tr>
          <th>Large</th>
          <td>Fair</td>
          <td>Best</td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 3
    assert result.blocks[0].markdown == (
        "| Measures |  | Old | New |\n"
        "| --- | --- | --- | --- |\n"
        "| Baseline | Small | - | - |\n"
        "| Ours | Large | 52.3 | 57.9 |"
    )
    assert result.blocks[1].markdown == (
        "| Method |  | AP@0.5 | AP |\n"
        "| --- | --- | --- | --- |\n"
        "| *Baselines* |  |  |  |\n"
        "| Conv4 | R50 | 53.1 | 31.6 |"
    )
    assert result.blocks[2].markdown == (
        "| Measures |  | Old | New |\n"
        "| --- | --- | --- | --- |\n"
        "| Accuracy | Small | Good | Better |\n"
        "| Accuracy | Large | Fair | Best |"
    )


def test_convert_treats_underlined_scores_as_numeric_and_joins_underlined_split_decimals() -> None:
    # Modeled on arXiv 1905.11006v2 (#S4.T3) and 2112.12750v1: underlined scores (including
    # bold+underlined) are numeric data rows, not non-numeric header labels, and decimal-aligned
    # underlined numbers join into one `<u>...</u>` span.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular ltx_guessed_headers">
        <thead>
          <tr><th>Model</th><th>BLEU</th><th>TER</th></tr>
          <tr>
            <th>Distill</th>
            <th><span class="ltx_text ltx_underline ltx_font_bold">25.8</span></th>
            <th><span class="ltx_text ltx_underline">56.6</span></th>
          </tr>
        </thead>
        <tbody>
          <tr><td>Oracle</td><td>24.1</td><td>58.0</td></tr>
        </tbody>
      </table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td">Model</td>
          <td class="ltx_td" colspan="2">Score</td>
        </tr>
        <tr>
          <td class="ltx_td">Ours</td>
          <td class="ltx_td ltx_nopad_r"><span class="ltx_text ltx_underline">64</span></td>
          <td class="ltx_td ltx_nopad_l"><span class="ltx_text ltx_underline">.08</span></td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    result = convert(html)

    assert len(result.blocks) == 2
    assert result.blocks[0].markdown == (
        "| Model | BLEU | TER |\n"
        "| --- | --- | --- |\n"
        "| Distill | <u>**25.8**</u> | <u>56.6</u> |\n"
        "| Oracle | 24.1 | 58.0 |"
    )
    assert result.blocks[1].markdown == (
        "| Model | Score |\n| --- | --- |\n| Ours | <u>64.08</u> |"
    )


def test_convert_preserves_inline_highlights_in_tables_and_skips_cell_row_shading() -> None:
    # Modeled on arXiv 1904.09324v2 (#S3.F1) and 2104.08771v2 (#A1.tab1): inline highlighted spans
    # inside table cells become `<mark>...</mark>` (and count as numeric when holding numbers),
    # while cell/row background shading (`<td>`/`<tr>`) is ignored to avoid zebra-striping noise.
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular ltx_guessed_headers">
        <thead>
          <tr><th>System</th><th>Translation</th><th>Score</th></tr>
          <tr style="--ltx-bg-color:#DDEEFF;">
            <th style="background-color:#FFFF00;">src+xattn</th>
            <td><span class="ltx_text" style="--ltx-bg-color:#BFFF00;">découverte</span></td>
            <td><span class="ltx_text" style="--ltx-bg-color:#BFFF00;">91.2</span></td>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>src+body</td>
            <td>amende</td>
            <td>78.4</td>
          </tr>
        </tbody>
      </table>
    </article></body></html>
    """
    assert convert(html).markdown == (
        "| System | Translation | Score |\n"
        "| --- | --- | --- |\n"
        "| src+xattn | <mark>découverte</mark> | <mark>91.2</mark> |\n"
        "| src+body | amende | 78.4 |"
    )


def test_convert_handles_slash_scientific_numeric_cells_and_ungrouped_header_banners() -> None:
    html = """
    <html><body><article class="ltx_document">
      <table class="ltx_tabular ltx_guessed_headers">
        <thead>
          <tr><th>Method</th><th>RMSE (abs / rel)</th><th>LR</th></tr>
          <tr>
            <th>AnyUp</th>
            <th>0.59 / 0.48</th>
            <th><math alttext="1.2 \\times 10^{-3}" display="inline"></math></th>
          </tr>
        </thead>
        <tbody>
          <tr><td>Base</td><td>0.65 / 0.51</td><td>1.0e-4</td></tr>
        </tbody>
      </table>
      <table class="ltx_tabular"><tbody>
        <tr>
          <td class="ltx_td ltx_border_tt">Model</td>
          <td class="ltx_td ltx_border_tt">Acc</td>
          <td class="ltx_td ltx_border_tt">F1</td>
        </tr>
        <tr>
          <td class="ltx_td" colspan="3"><em>Section A</em></td>
        </tr>
        <tr>
          <td class="ltx_td ltx_border_t">Ours</td>
          <td class="ltx_td ltx_border_t">90.1</td>
          <td class="ltx_td ltx_border_t">88.4</td>
        </tr>
      </tbody></table>
    </article></body></html>
    """
    result = convert(html)

    assert result.blocks[0].markdown == (
        "| Method | RMSE (abs / rel) | LR |\n"
        "| --- | --- | --- |\n"
        r"| AnyUp | 0.59 / 0.48 | $1.2 \times 10^{-3}$ |" + "\n"
        "| Base | 0.65 / 0.51 | 1.0e-4 |"
    )
    assert result.blocks[1].markdown == (
        "| Model | Acc | F1 |\n| --- | --- | --- |\n| *Section A* |  |  |\n| Ours | 90.1 | 88.4 |"
    )
