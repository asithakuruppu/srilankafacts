"""Cells of old Excel files (.xls) as text, for ``slf district-tables build``.

Usage: uv run --no-project --with xlrd python -I scripts/xls_cells.py <out folder> <file.xls> ...
Writes <out folder>/<name>.tsv with one line per filled cell: sheet, row, column, value.
"""

import sys
from pathlib import Path

import xlrd

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for name in sys.argv[2:]:
    path = Path(name)
    lines = []
    for sheet in xlrd.open_workbook(path).sheets():
        for r in range(sheet.nrows):
            for c, cell in enumerate(sheet.row(r)):
                text = " ".join(str(cell.value).split())
                if text:
                    lines.append(f"{sheet.name}\t{r}\t{c}\t{text}\n")
    (out / f"{path.stem}.tsv").write_text("".join(lines), encoding="utf-8")
