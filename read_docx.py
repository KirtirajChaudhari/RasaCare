import docx
import sys
sys.stdout.reconfigure(encoding='utf-8')

doc = docx.Document(r"D:\Engineering Masala\Sem 7\RasaCare\Dev\Ref for review\paper\Review data.docx")

# Print FULL text of key paragraphs (P6, P9-P13, P82-P83)
key_paras = [6, 9, 10, 11, 12, 13, 82, 83]
for i, p in enumerate(doc.paragraphs):
    text = p.text.strip()
    if text and i in key_paras:
        print(f"\n===== P{i} [{p.style.name}] =====")
        print(text)

# Print FULL table content
for ti, table in enumerate(doc.tables):
    print(f"\n=== TABLE {ti} ({len(table.rows)} rows x {len(table.columns)} cols) ===")
    for ri, row in enumerate(table.rows):
        cells = [c.text.strip()[:200] for c in row.cells]
        print(f"  Row {ri}: {' | '.join(cells)}")
        if ri > 15:
            print("  ... (truncated)")
            break
