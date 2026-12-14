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
    # A Markdown table has a single header row: the first row is the header, the second header
    # row a body row. The merged cells fill their first row and column.
    assert table_lines == [
        "| Model | Scores |  |",
        "| --- | --- | --- |",
        r"|  | Acc \| Top-1 | F1 |",
        "| Baseline | 88.1 | 87.5 |",
        "| SparseNet | 91.4 |  |",
    ]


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
