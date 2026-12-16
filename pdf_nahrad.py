#!/usr/bin/env python3
"""Nahrazení pojmu v PDF jiným pojmem.

Použití:
  python3 pdf_nahrad.py                         # otevře okno (GUI)
  python3 pdf_nahrad.py soubor.pdf "starý" "nový" [-o vystup.pdf] [-i]
"""
import argparse
import math
import os
import sys
import tempfile

import fitz  # PyMuPDF

FONTS_DIR = "/System/Library/Fonts/Supplemental"
FONTS = {
    (False, False): "Arial.ttf",
    (True, False): "Arial Bold.ttf",
    (False, True): "Arial Italic.ttf",
    (True, True): "Arial Bold Italic.ttf",
}


def font_for(bold, italic):
    path = os.path.join(FONTS_DIR, FONTS[(bold, italic)])
    if os.path.exists(path):
        return f"arial{int(bold)}{int(italic)}", path
    return "helv", None


_font_cache = {}


def measure(text, fontfile, size):
    if fontfile not in _font_cache:
        _font_cache[fontfile] = fitz.Font(fontfile=fontfile) if fontfile else fitz.Font("helv")
    return _font_cache[fontfile].text_length(text, fontsize=size)


def find_all(text, old, ignore_case):
    hay, needle = (text.lower(), old.lower()) if ignore_case else (text, old)
    pos, out = 0, []
    while (i := hay.find(needle, pos)) != -1:
        out.append(i)
        pos = i + len(needle)
    return out


def plan_line(line, old, new, ignore_case):
    """Pro řádek s výskytem vrátí (oblast ke smazání, seznam kusů textu k vypsání)."""
    chars = [(c, s) for s in line["spans"] for c in s["chars"]]
    for c, _ in chars:
        if c["c"].isspace():  # nezlomitelné a jiné mezery -> obyčejná mezera
            c["c"] = " "
    text = "".join(c["c"] for c, _ in chars)
    hits = find_all(text, old, ignore_case)
    if not hits:
        return None, [], 0

    start = hits[0]
    region = fitz.Rect()
    for c, _ in chars[start:]:
        region |= fitz.Rect(c["bbox"])

    # od prvního výskytu do konce řádku poskládáme nový text po kouscích se stylem
    pieces, i = [], start
    while i < len(chars):
        if i in hits:
            pieces.append((new, chars[i][1]))
            i += len(old)
        else:
            c, s = chars[i]
            pieces.append((c["c"], s))
            i += 1
    # sloučit sousední kousky se stejným stylem
    merged = []
    for t, s in pieces:
        if merged and merged[-1][1] is s:
            merged[-1] = (merged[-1][0] + t, s)
        else:
            merged.append((t, s))
    origin = chars[start][0]["origin"]
    return region, (origin, line["dir"], merged), len(hits)


def replace_in_pdf(src, old, new, dst, ignore_case=False):
    old = " ".join(old.split())
    if not old:
        return 0
    doc = fitz.open(src)
    total = 0
    for page in doc:
        jobs = []
        for b in page.get_text("rawdict")["blocks"]:
            for line in b.get("lines", []):
                region, job, n = plan_line(line, old, new, ignore_case)
                if n:
                    page.add_redact_annot(region, fill=False)
                    jobs.append(job)
                    total += n
        if not jobs:
            continue
        # odstraní jen text, obrázky a grafiku nechá být
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE,
                              graphics=fitz.PDF_REDACT_LINE_ART_NONE)

        for (x, y), (dx, dy), pieces in jobs:
            # úhel textu (0 = vodorovně, 90 = zdola nahoru, …)
            angle = math.degrees(math.atan2(-dy, dx))
            for text, s in pieces:
                fontname, fontfile = font_for(bool(s["flags"] & 16), bool(s["flags"] & 2))
                c = s["color"]
                rgb = tuple(((c >> sh) & 255) / 255 for sh in (16, 8, 0))
                kw = dict(fontsize=s["size"], fontname=fontname, fontfile=fontfile, color=rgb)
                if abs(angle - round(angle / 90) * 90) < 0.5:
                    kw["rotate"] = int(round(angle / 90) * 90) % 360
                else:
                    kw["morph"] = (fitz.Point(x, y), fitz.Matrix(-angle))
                page.insert_text((x, y), text, **kw)
                w = measure(text, fontfile, s["size"])
                x, y = x + dx * w, y + dy * w

    # ukládá přes dočasný soubor, takže jde přepsat i původní PDF
    fd, tmp = tempfile.mkstemp(suffix=".pdf", dir=os.path.dirname(os.path.abspath(dst)))
    os.close(fd)
    try:
        doc.save(tmp, garbage=3, deflate=True)
        doc.close()
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return total


def default_output(src):
    base, ext = os.path.splitext(src)
    return f"{base}_upraveno{ext}"


def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox

    root = tk.Tk()
    root.title("Nahradit text v PDF")
    root.resizable(False, False)

    path_var, old_var, new_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
    case_var = tk.BooleanVar(value=False)

    def pick():
        p = filedialog.askopenfilename(filetypes=[("PDF", "*.pdf")])
        if p:
            path_var.set(p)

    def go():
        src, old, new = path_var.get(), old_var.get(), new_var.get()
        if not src or not old:
            messagebox.showwarning("Chybí údaje", "Vyber PDF a zadej hledaný pojem.")
            return
        dst = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            initialdir=os.path.dirname(src),
            initialfile=os.path.basename(default_output(src)),
            filetypes=[("PDF", "*.pdf")],
        )
        if not dst:
            return
        try:
            n = replace_in_pdf(src, old, new, dst, ignore_case=case_var.get())
        except Exception as e:
            messagebox.showerror("Chyba", str(e))
            return
        if n:
            messagebox.showinfo("Hotovo", f"Nahrazeno výskytů: {n}\n\nUloženo do:\n{dst}")
        else:
            messagebox.showinfo("Nic nenalezeno", f"Pojem „{old}“ se v PDF nenašel.")

    pad = dict(padx=8, pady=5)
    tk.Label(root, text="PDF soubor:").grid(row=0, column=0, sticky="e", **pad)
    tk.Entry(root, textvariable=path_var, width=45).grid(row=0, column=1, **pad)
    tk.Button(root, text="Vybrat…", command=pick).grid(row=0, column=2, **pad)
    tk.Label(root, text="Najít:").grid(row=1, column=0, sticky="e", **pad)
    tk.Entry(root, textvariable=old_var, width=45).grid(row=1, column=1, **pad)
    tk.Label(root, text="Nahradit za:").grid(row=2, column=0, sticky="e", **pad)
    tk.Entry(root, textvariable=new_var, width=45).grid(row=2, column=1, **pad)
    tk.Checkbutton(root, text="Nerozlišovat velká/malá písmena",
                   variable=case_var).grid(row=3, column=1, sticky="w", **pad)
    tk.Button(root, text="Nahradit a uložit", command=go).grid(row=4, column=1, pady=10)

    if len(sys.argv) > 1 and sys.argv[1].lower().endswith(".pdf"):
        path_var.set(sys.argv[1])
    root.mainloop()


def main():
    if len(sys.argv) <= 2:
        run_gui()
        return
    ap = argparse.ArgumentParser(description="Nahradí pojem v PDF jiným pojmem.")
    ap.add_argument("pdf")
    ap.add_argument("stary")
    ap.add_argument("novy")
    ap.add_argument("-o", "--output", help="výstupní soubor (výchozí: *_upraveno.pdf)")
    ap.add_argument("-i", "--ignore-case", action="store_true",
                    help="nerozlišovat velká/malá písmena")
    a = ap.parse_args()
    dst = a.output or default_output(a.pdf)
    n = replace_in_pdf(a.pdf, a.stary, a.novy, dst, a.ignore_case)
    print(f"Nahrazeno výskytů: {n}" + (f" → {dst}" if n else " (nic nenalezeno)"))


if __name__ == "__main__":
    main()
