"""Однократное извлечение из PDF книги иллюстраций к упражнениям и решений из приложения В.

Запуск: python tools/extract_book.py [путь_к_pdf]
Результат: static/figures/*.png и data/book_solutions.json
"""
import json
import os
import re
import sys

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(ROOT), "VHDL_full.pdf")
FIG_DIR = os.path.join(ROOT, "static", "figures")
DATA_DIR = os.path.join(ROOT, "data")

# имя файла: (страница, прямоугольник) или (страница, (y0, y1)) – тогда берется охват векторной графики в полосе
FIGURES = {
    "ch03_ex4a": (21, (108, 93, 309, 172)),
    "ch03_ex4b": (21, (323, 93, 534, 175)),
    "ch03_ex5a_sol": (148, (120, 642, 316, 741)),
    "ch03_ex5b_sol": (149, (120, 79, 392, 179)),
    "ch07_ex1": (66, (378, 736, 518, 832)),
    "ch07_ex2": (67, (378, 130, 518, 226)),
    "ch07_ex3": (67, (378, 247, 518, 339)),
    "ch07_ex4": (67, (384, 340, 524, 432)),
    "ch07_ex5": (67, (387, 446, 526, 542)),
    "ch07_ex6": (67, (387, 597, 526, 693)),
    "ch05_ex2": (52, (110, 281)),
    "ch08_ex1_sol": (175, (195, 100, 475, 333)),
    "ch08_ex2": (88, (40, 283)),
    "ch08_ex3_sol": (177, (199, 79, 471, 312)),
    "ch08_ex4": (90, (40, 275)),
    "ch08_ex5_sol": (179, (195, 79, 476, 312)),
    "ch08_ex6": (92, (40, 297)),
    "ch08_ex7_sol": (181, (192, 57, 478, 289)),
    "ch08_ex8": (94, (200, 647)),
    "ch08_ex9": (95, (40, 487)),
    "ch08_ex10": (95, (520, 755)),
    "ch08_ex11": (96, (40, 364)),
    "ch08_ex12": (96, (420, 569)),
    "ch08_ex13": (97, (40, 286)),
    "ch08_ex14": (97, (340, 605)),
    "ch09_ex1_sol": (191, (111, 100, 559, 285)),
    "ch09_ex2_sol": (191, (162, 308, 508, 449)),
    "ch09_ex3a": (112, (94, 157, 315, 244)),
    "ch09_ex3b": (112, (343, 94, 479, 245)),
    "ch09_ex3c": (112, (94, 273, 315, 360)),
    "ch09_ex3d": (112, (333, 276, 555, 364)),
    "ch10_ex1": (119, (234, 57, 453, 179)),
    "ch10_ex2": (119, (230, 233, 458, 367)),
    "ch10_ex3": (119, (217, 420, 470, 534)),
    "ch10_ex4": (119, (219, 587, 468, 753)),
    "ch10_ex5": (120, (238, 79, 449, 262)),
    "ch10_ex6": (120, (244, 316, 443, 481)),
}

# решения из приложения В: (первая строка, последняя строка) в тексте, собранном так же, как ниже
SOLUTIONS = {
    "ch08_ex2": ("ENTITY Exercise_8_2 IS", "END Exercise_8_2_arc;"),
    "ch08_ex4": ("ENTITY Exercise_8_4 IS", "END Exercise_8_4_arc;"),
    "ch08_ex6": ("ENTITY Exercise_8_6 IS", "END Exercise_8_6_arc;"),
    "ch08_ex8": ("ENTITY Exercise_8_8 IS", "END Exercise_8_8_arc;"),
    "ch08_ex9": ("ENTITY Exercise_8_9 IS", "END Exercise_8_9_arc;"),
    "ch08_ex10": ("ENTITY Exercise_8_10 IS", "END Exercise_8_10_arc;"),
    "ch08_ex12": ("ENTITY Exercise_8_12 IS", "END Exercise_8_12_arc;"),
    "ch08_ex13": ("ENTITY Exercise_8_13 IS", "END Exercise_8_13_arc;"),
    "ch08_ex14": ("ENTITY Exercise_8_14 IS", "END Exercise_8_14_arc;"),
    "ch09_ex3a": ("ENTITY Exercise_9_3_a IS", "END Exercise_9_3_a_arc;"),
    "ch09_ex3b": ("ENTITY Exercise_9_3_b IS", "END Exercise_9_3_b_arc;"),
    "ch09_ex3c": ("ENTITY Exercise_9_3_c IS", "END Exercise_9_3_c_arc;"),
    "ch09_ex3d": ("ENTITY Exercise_9_3_d IS", "END Exercise_9_3_d_arc;"),
    "ch10_components": ("--- 8-битный, 2:1 Мультиплексор ---", "END reg;"),
    "ch10_ex1": ("ENTITY muxreg IS", "END muxreg_arc;"),
    "ch10_ex2": ("ENTITY muxdec2r IS", "END muxdec2r;"),
    "ch10_ex3": ("ENTITY DualMuxDualReg IS", "END DualMuxDualReg_Arc;"),
    "ch10_ex4": ("ENTITY DualMuxDualReg IS", "END DualMuxDualReg_arc;", 2),
    "ch10_ex5": ("ENTITY DualRegDecMux IS", "END DualRegDecMux_arc;"),
    "ch10_ex6": ("ENTITY DualRegMuxDec IS", "END DualRegMuxDec_arc;"),
}

# исправления очевидных опечаток в решениях книги
FIXES = {
    "ch09_ex3b": [("outs : OUT STD_LOGIC_VECTOR(0 TO 8)", "outs : OUT STD_LOGIC_VECTOR(0 TO 7)"),
                  ("--- Базовый 4-входовый AND ---", "--- Базовый 4-входовый OR ---")],
}


def band_rect(page, y0, y1):
    rects = [d["rect"] for d in page.get_drawings() if y0 <= d["rect"].y0 < y1]
    if not rects:
        raise RuntimeError(f"нет графики на стр. {page.number + 1} в полосе {y0}-{y1}")
    r = pymupdf.Rect(rects[0])
    for x in rects[1:]:
        r |= x
    return pymupdf.Rect(r.x0 - 30, r.y0 - 6, r.x1 + 30, max(y1, r.y1 + 4))


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)
    doc = pymupdf.open(PDF)
    for name, (pno, spec) in FIGURES.items():
        page = doc[pno - 1]
        rect = pymupdf.Rect(spec) if len(spec) == 4 else band_rect(page, *spec)
        pix = page.get_pixmap(dpi=160, clip=rect & page.rect)
        pix.save(os.path.join(FIG_DIR, f"{name}.png"))
    lines = []
    for p in range(147, doc.page_count):
        lines += doc[p].get_text().split("\n")
    lines = [l.rstrip() for l in lines]
    sols = {}
    for key, spec in SOLUTIONS.items():
        start, end = spec[0], spec[1]
        nth = spec[2] if len(spec) > 2 else 1
        idx = [i for i, l in enumerate(lines) if l.strip() == start]
        i0 = idx[nth - 1]
        lib = [i for i in range(max(0, i0 - 8), i0) if lines[i].strip().upper().startswith("LIBRARY")]
        if lib:
            i0 = lib[-1]
        arch = next(i for i in range(i0, len(lines)) if lines[i].lstrip().startswith("ARCHITECTURE"))
        i1 = next(i for i in range(arch, len(lines)) if lines[i].strip() == end)
        body = [l for l in lines[i0:i1 + 1] if not l.startswith("=====")]
        text = "\n".join(body).strip("\n")
        text = re.sub(r"DOWNTO\n\s+0\)", "DOWNTO 0)", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        for a, b in FIXES.get(key, []):
            text = text.replace(a, b)
        sols[key] = text
    with open(os.path.join(DATA_DIR, "book_solutions.json"), "w", encoding="utf-8") as f:
        json.dump(sols, f, ensure_ascii=False, indent=1)
    print(f"figures: {len(FIGURES)}, solutions: {len(sols)}")


if __name__ == "__main__":
    main()
