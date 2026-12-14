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
        r"| Model | Scores Acc \| Top-1 | Scores F1 |",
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
        "| Method | Suite A Top-1 | Suite A Top-5 | Recall |\n"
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
        "| Model | 0-shot 25 | 0-shot 50 | Set B Score |  |\n"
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
        "| Model | Size | Context Length / Key Position 8,000 0 "
        "| Context Length / Key Position 8,000 0.2 | Context Length / Key Position 16,000 0 "
        "| Context Length / Key Position 16,000 0.2 |\n"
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
        "| Plot | Soil | Mixed seeds Spring rows | Mixed seeds Spring yield "
        "| Mixed seeds Autumn rows | Mixed seeds Autumn yield |\n"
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
        "| Run A | 41.26* | abc | def |\n"
        "| Run B | **57.13** | x | y |\n"
        "| Run C | - | p | q |"
    ) in md


def test_convert_clamps_pathological_colspan_and_rowspan() -> None:
    html = """
    <html><body><article class="ltx_document">
      <table>
        <tr><th colspan="999999" rowspan="999999">Giant</th></tr>
        <tr><td>After</td></tr>
      </table>
    </article></body></html>
    """
    md = convert(html).markdown
    table_lines = [line for line in md.splitlines() if line.startswith("|")]
    # Clamped at _MAX_TABLE_SPAN (100): 1 header + 1 separator + up to 100 spanned rows
    assert 3 <= len(table_lines) <= 103
    col_count = table_lines[0].count("|") - 1
    assert col_count <= 101
    for line in table_lines:
        assert line.count("|") - 1 == col_count
