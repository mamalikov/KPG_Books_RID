"""Главы 1–3: введение, инварианты (идентификаторы, синтаксис), сущности и типы."""
import itertools

from core.registry import template
from core.vhdl import LIB, entity, to_bits
from tasks.common import RESERVED, NOT_RESERVED, WORDS, num_distractors, near_ints, bit_variants, q

# ============================================================ Глава 1
ABBR = {
    "VHDL": ("VHSIC Hardware Description Language", [
        "Very High-level Design Language", "Verified Hardware Development Logic",
        "VHSIC Hardware Design Library", "Very High Speed Hardware Description Logic",
        "Virtual Hardware Definition Language", "Visual Hardware Design Language"]),
    "HDL": ("Hardware Description Language", [
        "Hardware Development Library", "High Definition Logic", "Hardware Design Logic",
        "High-level Description Language", "Hardware Definition Layer", "Host Device Language"]),
    "VHSIC": ("Very High-Speed Integrated Circuit", [
        "Very High Speed Instruction Code", "Virtual Hardware System Integrated Circuit",
        "Very High-level Synthesis Integrated Circuit", "Verified Hardware Standard Interface Code",
        "Vector Hardware Signal Integrated Circuit", "Very High-Scale Integration Circuit"]),
}


@template(id="ch01_abbr", chapter=1, topic="Основы VHDL", qtype="single",
          title="Расшифровка аббревиатуры",
          text="Как расшифровывается аббревиатура {VHDL|HDL|VHSIC}?",
          space={"abbr": list(ABBR), "mix": list(range(6))}, source="book_based")
def _abbr(p, rng):
    ans, wrong = ABBR[p["abbr"]]
    return {"question": f"Как расшифровывается аббревиатура {p['abbr']}?", "correct": ans,
            "distractors": rng.sample(wrong, 3),
            "explanation": "VHDL – VHSIC Hardware Description Language, где VHSIC – Very High-Speed "
                           "Integrated Circuit (сверхбыстрая интегральная схема), а HDL – Hardware "
                           "Description Language (язык описания аппаратуры)."}


STAGES = ["разработка кода", "компиляция", "моделирование", "синтез"]


@template(id="ch01_stages", chapter=1, topic="Основы VHDL", qtype="single",
          title="Порядок этапов разработки",
          text="Какой этап разработки на VHDL следует {после|перед} этапом «{этап}»?",
          space={"i": [0, 1, 2, 3], "dir": ["после", "перед"]},
          filter=lambda p: (p["dir"] == "после" and p["i"] < 3) or (p["dir"] == "перед" and p["i"] > 0),
          source="book_based")
def _stages(p, rng):
    i = p["i"]
    ans = STAGES[i + 1] if p["dir"] == "после" else STAGES[i - 1]
    rel = "следует после этапа" if p["dir"] == "после" else "предшествует этапу"
    return {"question": f"Какой этап разработки системы на VHDL непосредственно {rel} «{STAGES[i]}»?",
            "correct": ans, "distractors": [s for s in STAGES if s not in (ans, STAGES[i])] + ["размещение на плате"]}


@template(id="ch01_stages_order", chapter=1, topic="Основы VHDL", qtype="single",
          title="Последовательность этапов разработки",
          text="В каком порядке выполняются этапы разработки системы на VHDL?",
          space={"seed": list(range(12))}, source="book_based")
def _stages_order(p, rng):
    perms = [list(x) for x in itertools.permutations(STAGES) if list(x) != STAGES]
    return {"question": "В каком порядке выполняются этапы реализации системы на VHDL?",
            "correct": " → ".join(STAGES), "distractors": [" → ".join(x) for x in rng.sample(perms, 3)]}


TOOLS = [
    ("открытым компилятором и симулятором VHDL", "GHDL", ["Xilinx Vivado", "Quartus", "Gedit"]),
    ("средой синтеза от производителя ПЛИС Xilinx", "Xilinx Vivado", ["GHDL", "Gedit", "gcc"]),
    ("средой проектирования от производителя ПЛИС Altera", "Quartus", ["GHDL", "Gedit", "BOOT"]),
    ("текстовым редактором, упомянутым в книге для написания кода", "Gedit", ["GHDL", "Xilinx Vivado", "Quartus"]),
    ("открытым компилятором, на базе которого GHDL компилирует VHDL", "gcc", ["Vivado", "Quartus", "Gedit"]),
]


@template(id="ch01_tools", chapter=1, topic="Основы VHDL", qtype="single",
          title="Инструменты разработки", text="Какой инструмент является {описание}?",
          space={"i": list(range(len(TOOLS)))}, source="book_based")
def _tools(p, rng):
    d, a, w = TOOLS[p["i"]]
    return {"question": f"Какой из инструментов является {d}?", "correct": a, "distractors": w}


# ============================================================ Глава 2
FLAWS = {
    "digit": "начинается с цифры",
    "double": "содержит два подчеркивания подряд",
    "trail": "заканчивается подчеркиванием",
    "char": "содержит недопустимый символ",
    "dash": "содержит дефис (недопустимый символ)",
    "reserved": "совпадает с зарезервированным словом",
    "under": "начинается с подчеркивания",
}
FLAW_KEYS = list(FLAWS)
RES_FOR_ID = ["in", "out", "signal", "process", "label", "range", "next", "bus", "register", "block",
              "loop", "wait", "file", "type", "map", "port", "end", "select"]


def make_ident(rng, flaw=None):
    a, b = rng.sample(WORDS, 2)
    good = rng.choice([f"{a}_{b}", f"{a}_{b}{rng.randint(0, 9)}", f"{a}{b.capitalize()}", f"{a}_{rng.randint(1, 3)}_{b}"])
    if flaw is None:
        return good
    if flaw == "digit":
        return f"{rng.randint(1, 9)}{good}"
    if flaw == "double":
        return f"{a}__{b}"
    if flaw == "trail":
        return f"{good}_"
    if flaw == "char":
        return f"{a}{rng.choice('$#@%')}{b}"
    if flaw == "dash":
        return f"{a}-{b}"
    if flaw == "reserved":
        return rng.choice(RES_FOR_ID)
    if flaw == "under":
        return f"_{good}"
    raise ValueError(flaw)


@template(id="ch02_ident_valid", chapter=2, topic="Идентификаторы", qtype="single",
          title="Допустимый идентификатор", text="Какой из идентификаторов допустим в VHDL? {1 верный + 3 с нарушениями}",
          space={"flaws": [list(c) for c in itertools.combinations(FLAW_KEYS, 3)], "seed": list(range(20))},
          source="book_based")
def _ident_valid(p, rng):
    ok = make_ident(rng)
    bad = [make_ident(rng, f) for f in p["flaws"]]
    return {"question": "Какой из идентификаторов является допустимым в VHDL?", "correct": ok,
            "distractors": bad, "options_code": True,
            "explanation": "; ".join(f"{b} – {FLAWS[f]}" for b, f in zip(bad, p["flaws"]))}


@template(id="ch02_ident_invalid", chapter=2, topic="Идентификаторы", qtype="single",
          title="Недопустимый идентификатор", text="Какой из идентификаторов НЕдопустим в VHDL? {1 с нарушением «{нарушение}» + 3 верных}",
          space={"flaw": FLAW_KEYS, "seed": list(range(40))}, source="book_based")
def _ident_invalid(p, rng):
    bad = make_ident(rng, p["flaw"])
    oks = []
    while len(oks) < 3:
        x = make_ident(rng)
        if x not in oks:
            oks.append(x)
    return {"question": "Какой из идентификаторов НЕ является допустимым в VHDL?", "correct": bad,
            "distractors": oks, "options_code": True, "explanation": f"{bad} – {FLAWS[p['flaw']]}."}


@template(id="ch02_ident_reason", chapter=2, topic="Идентификаторы", qtype="single",
          title="Причина недопустимости идентификатора", text="Почему идентификатор «{идентификатор}» недопустим?",
          space={"flaw": ["digit", "double", "trail", "char", "dash", "reserved", "under"], "seed": list(range(40))},
          source="book_based")
def _ident_reason(p, rng):
    bad = make_ident(rng, p["flaw"])
    reasons = {
        "digit": "Идентификатор должен начинаться с буквы",
        "under": "Идентификатор должен начинаться с буквы",
        "double": "Нельзя использовать два подчеркивания подряд",
        "trail": "Идентификатор не может заканчиваться подчеркиванием",
        "char": "Допустимы только буквы, цифры и символ «_»",
        "dash": "Допустимы только буквы, цифры и символ «_»",
        "reserved": "Это зарезервированное слово VHDL",
    }
    ans = reasons[p["flaw"]]
    pool = sorted(set(reasons.values()) - {ans}) + ["Идентификатор слишком длинный", "В VHDL важен регистр букв"]
    return {"question": f"Почему идентификатор `{bad}` недопустим в VHDL?", "correct": ans,
            "distractors": rng.sample(pool, 3)}


@template(id="ch02_reserved", chapter=2, topic="Зарезервированные слова", qtype="single",
          title="Зарезервированное слово", text="Какое из слов является зарезервированным в VHDL? {слово из приложения А}",
          space={"w": RESERVED}, source="book_based", difficulty=2)
def _reserved(p, rng):
    return {"question": "Какое из слов является зарезервированным словом VHDL (не может быть идентификатором)?",
            "correct": p["w"], "distractors": rng.sample(NOT_RESERVED, 3), "options_code": True}


@template(id="ch02_not_reserved", chapter=2, topic="Зарезервированные слова", qtype="single",
          title="Не зарезервированное слово", text="Какое из слов НЕ является зарезервированным? {слово}",
          space={"w": NOT_RESERVED}, source="author", difficulty=2)
def _not_reserved(p, rng):
    return {"question": "Какое из слов НЕ является зарезервированным словом VHDL и может использоваться как идентификатор?",
            "correct": p["w"], "distractors": rng.sample(RESERVED, 3), "options_code": True,
            "explanation": "Имена типов и функций (std_logic, integer, rising_edge …) объявлены в пакетах, "
                           "а не являются зарезервированными словами."}


@template(id="ch02_reserved_multi", chapter=2, topic="Зарезервированные слова", qtype="multi",
          title="Все зарезервированные слова", text="Отметьте все зарезервированные слова VHDL среди 6 слов",
          space={"k": [1, 2, 3, 4, 5], "seed": list(range(120))}, source="book_based", difficulty=2)
def _reserved_multi(p, rng):
    yes = rng.sample(RESERVED, p["k"])
    no = rng.sample(NOT_RESERVED, 6 - p["k"])
    return {"question": "Отметьте ВСЕ слова, которые являются зарезервированными словами VHDL "
                        "(не могут использоваться как идентификаторы).",
            "correct": yes, "distractors": no, "n_options": 6, "options_code": True,
            "explanation": f"Зарезервированы: {', '.join(yes)}. Не зарезервированы: {', '.join(no)}."}


@template(id="ch02_ident_multi", chapter=2, topic="Идентификаторы", qtype="multi",
          title="Все допустимые идентификаторы", text="Отметьте все допустимые идентификаторы среди 5",
          space={"k": [1, 2, 3, 4], "seed": list(range(150))}, source="book_based", difficulty=2)
def _ident_multi(p, rng):
    ok = []
    while len(ok) < p["k"]:
        x = make_ident(rng)
        if x not in ok:
            ok.append(x)
    flaws = rng.sample(FLAW_KEYS, 5 - p["k"])
    bad = [make_ident(rng, f) for f in flaws]
    return {"question": "Отметьте ВСЕ допустимые идентификаторы VHDL.", "correct": ok, "distractors": bad,
            "n_options": 5, "options_code": True,
            "explanation": "; ".join(f"{b} – {FLAWS[f]}" for b, f in zip(bad, flaws))}


def _random_case(s, rng):
    return "".join(c.upper() if rng.random() < 0.5 else c.lower() for c in s)


CASE_LINES = ["Dout <= A and B;", "nQ <= In_a or In_b;", "F <= not (A and B and C);",
              "PS_reg <= NS_reg;", "sum <= a xor b;", "data_out <= mem_data;", "E_out <= A_out or B_out;"]


CASE_TRUE = ["case", "space", "both", "comment"]
CASE_FALSE = ["op", "literal", "ident", "commented", "assign"]


@template(id="ch02_case", chapter=2, topic="Синтаксис и стиль", qtype="truefalse",
          title="Чувствительность к регистру и пробелам",
          text="Утверждение: строки «{строка1}» и «{строка2}» эквивалентны. Верно ли оно?",
          space={"line": list(range(len(CASE_LINES))), "eq": [True, False], "k": list(range(20)), "seed": list(range(3))},
          source="book_based")
def _case(p, rng):
    s = CASE_LINES[p["line"]]
    kinds = CASE_TRUE if p["eq"] else CASE_FALSE
    kind = kinds[p["k"] % len(kinds)]
    sig = s.split(" <=")[0]
    if kind == "case":
        t, ex = _random_case(s, rng), "VHDL нечувствителен к регистру ключевых слов и идентификаторов."
    elif kind == "space":
        t, ex = s.replace(" <= ", "    <=  ").replace(" ", "  ", rng.randint(1, 3)), "Число пробелов между лексемами не важно."
    elif kind == "both":
        t, ex = _random_case(s, rng).replace("<= ", "<=   "), "Регистр и пробелы не важны."
    elif kind == "comment":
        t, ex = _random_case(s, rng) + "  -- " + rng.choice(["выход", "TODO", "see p. 2", "Dout <= '0';"]), \
            "Все после -- до конца строки – комментарий и на код не влияет."
    elif kind == "op":
        t = s.replace(" and ", " nand ").replace(" or ", " nor ").replace(" xor ", " xnor ")
        if t == s:
            t = s.replace("<= ", "<= not ")
        t, ex = _random_case(t, rng), "Изменен логический оператор – выражения не эквивалентны."
    elif kind == "literal":
        s = f"{sig} <= 'Z';"
        t, ex = f"{_random_case(sig, rng)} <= 'z';", \
            "Символьные литералы чувствительны к регистру: 'z' не является значением std_logic."
    elif kind == "ident":
        new = sig.replace("_", "", 1) if "_" in sig else sig + "_1" if len(sig) < 2 else sig[0] + "_" + sig[1:]
        t, ex = _random_case(new + s[len(sig):], rng), \
            f"Подчеркивание – часть идентификатора: {sig} и {new} – разные имена."
    elif kind == "commented":
        t, ex = "-- " + _random_case(s, rng), "Вторая строка целиком закомментирована и ничего не делает."
    else:
        t, ex = _random_case(s.replace("<=", ":="), rng), \
            "`:=` – присваивание переменной, `<=` – присваивание сигналу; это разные операторы."
    return {"question": "Утверждение: следующие две строки VHDL-кода эквивалентны. Верно ли оно?",
            "code": f"{s}\n{t}", "truth": p["eq"], "explanation": ex}


SYNTAX_ERRORS = {
    "elseif": "Ключевое слово «иначе если» записывается как elsif",
    "then": "После условия if/elsif пропущено ключевое слово then",
    "endif": "Оператор if должен закрываться конструкцией end if;",
    "semicolon": "Пропущена точка с запятой в конце оператора",
    "endcase": "Оператор case должен закрываться конструкцией end case;",
    "comment": "Комментарий в VHDL начинается с «--», а не с «//»",
    "assign": "Для присваивания сигнала используется «<=», а не «=»",
}


def _syntax_code(names, structure):
    a, b, s, y = names
    if structure == "if":
        return [
            f"proc: process ({a}, {b}, {s})",
            "begin",
            f"    -- выбор источника",
            f"    if ({s} = \"00\") then",
            f"        {y} <= {a};",
            f"    elsif ({s} = \"01\") then",
            f"        {y} <= {b};",
            "    else",
            f"        {y} <= '0';",
            "    end if;",
            "end process proc;",
        ]
    return [
        f"proc: process ({a}, {b}, {s})",
        "begin",
        f"    -- выбор источника",
        f"    case {s} is",
        f"        when \"00\" => {y} <= {a};",
        f"        when \"01\" => {y} <= {b};",
        f"        when others => {y} <= '0';",
        "    end case;",
        "end process proc;",
    ]


NAME_SETS = [("A", "B", "SEL", "F"), ("d0", "d1", "sel", "y"), ("in_a", "in_b", "ctrl", "res"),
             ("x1", "x2", "mode", "z"), ("DA", "DB", "SW", "LED")]


@template(id="ch02_syntax", chapter=2, topic="Синтаксис и стиль", qtype="single",
          title="Найдите синтаксическую ошибку", text="Какая ошибка допущена в коде? {код процесса с внесенной ошибкой}",
          space={"err": list(SYNTAX_ERRORS), "names": list(range(len(NAME_SETS))), "structure": ["if", "case"]},
          filter=lambda p: not (p["err"] in ("elseif", "then", "endif") and p["structure"] == "case")
          and not (p["err"] == "endcase" and p["structure"] == "if"),
          source="book_based", difficulty=2)
def _syntax(p, rng):
    lines = _syntax_code(NAME_SETS[p["names"]], p["structure"])
    e = p["err"]
    if e == "elseif":
        lines[5] = lines[5].replace("elsif", "elseif")
    elif e == "then":
        lines[3] = lines[3].replace(" then", "")
    elif e == "endif":
        lines[9] = "    endif;"
    elif e == "semicolon":
        i = 4
        lines[i] = lines[i].rstrip(";")
    elif e == "endcase":
        lines[7] = "    end;"
    elif e == "comment":
        lines[2] = lines[2].replace("--", "//")
    elif e == "assign":
        i = 4
        lines[i] = lines[i].replace("<=", "=")
    ans = SYNTAX_ERRORS[e]
    pool = [v for k, v in SYNTAX_ERRORS.items() if k != e]
    return {"question": "В приведенном фрагменте допущена одна ошибка. Какая?", "code": "\n".join(lines),
            "correct": ans, "distractors": rng.sample(pool, 3)}


# ============================================================ Глава 3
@template(id="ch03_vec_width", chapter=3, topic="Векторы и типы", qtype="single",
          title="Разрядность вектора", text="Сколько бит в std_logic_vector({H} downto {L}) / ({L} to {H})?",
          space={"h": list(range(1, 32)), "l": list(range(0, 16)), "dir": ["downto", "to"]},
          filter=lambda p: p["l"] < p["h"], source="book_based")
def _vec_width(p, rng):
    h, l = p["h"], p["l"]
    rng_s = f"{h} downto {l}" if p["dir"] == "downto" else f"{l} to {h}"
    n = h - l + 1
    return {"question": f"Сколько отдельных сигналов (бит) содержит вектор, объявленный как "
                        f"`std_logic_vector({rng_s})`?",
            "correct": str(n), "distractors": [str(h - l), str(h - l + 2), str(h + 1), str(h)]}


@template(id="ch03_vec_index", chapter=3, topic="Векторы и типы", qtype="single",
          title="Обращение к битам вектора (to/downto)",
          text="signal v : std_logic_vector(...{to|downto}...) := \"{значение}\"; Чему равны v({i}) и v({j})?",
          space={"w": [4, 6, 8], "dir": ["downto", "to"], "val": list(range(256)), "ij": list(range(28))},
          source="book_based", difficulty=2)
def _vec_index(p, rng):
    w = p["w"]
    pairs = [c for c in itertools.combinations(range(w), 2)]
    i, j = pairs[p["ij"] % len(pairs)]
    s = to_bits(p["val"], w)
    decl = f"{w - 1} downto 0" if p["dir"] == "downto" else f"0 to {w - 1}"
    bit = (lambda k: s[w - 1 - k]) if p["dir"] == "downto" else (lambda k: s[k])
    alt = (lambda k: s[k]) if p["dir"] == "downto" else (lambda k: s[w - 1 - k])
    fmt = lambda a, b: f"v({i}) = '{a}', v({j}) = '{b}'"
    correct = fmt(bit(i), bit(j))
    opts = {fmt(x, y) for x in "01" for y in "01"} - {correct}
    d = sorted(opts)
    wrong = fmt(alt(i), alt(j))
    if wrong in d:
        d.remove(wrong)
        d.insert(0, wrong)
    return {"question": "Дано объявление сигнала. Чему равны указанные биты?",
            "code": f"signal v : std_logic_vector({decl}) := \"{s}\";",
            "correct": correct, "distractors": d,
            "explanation": f"При {'downto' if p['dir'] == 'downto' else 'to'} крайний левый символ литерала – "
                           f"это v({w - 1 if p['dir'] == 'downto' else 0})."}


@template(id="ch03_vec_slice", chapter=3, topic="Векторы и типы", qtype="single",
          title="Срез вектора", text="v : std_logic_vector(7 downto 0) := \"{значение}\"; Чему равен v({h} downto {l})?",
          space={"val": list(range(256)), "h": list(range(1, 8)), "l": list(range(0, 7))},
          filter=lambda p: p["h"] - p["l"] >= 2, source="author", difficulty=2)
def _vec_slice(p, rng):
    s = to_bits(p["val"], 8)
    h, l = p["h"], p["l"]
    res = s[7 - h:8 - l]
    wrong = s[l:h + 1]
    d = [wrong, wrong[::-1], res[::-1]] + bit_variants(res, rng)
    return {"question": f"Чему равно значение среза `v({h} downto {l})`?",
            "code": f"signal v : std_logic_vector(7 downto 0) := \"{s}\";",
            "correct": q(res), "distractors": [q(x) for x in d], "options_code": True}


MODES = {
    "in": "входной порт: значение можно только читать внутри архитектуры",
    "out": "выходной порт: значение можно только присваивать внутри архитектуры",
    "inout": "двунаправленный порт: данные могут как поступать в схему, так и выдаваться из нее",
    "buffer": "выходной порт, значение которого можно читать внутри (использовать не рекомендуется)",
}


@template(id="ch03_port_mode", chapter=3, topic="Сущность и архитектура", qtype="single",
          title="Режимы портов", text="Что означает режим порта «{режим}»? / Какой режим соответствует описанию?",
          space={"mode": list(MODES), "dir": ["mode2desc", "desc2mode"]}, source="book_based")
def _port_mode(p, rng):
    m = p["mode"]
    if p["dir"] == "mode2desc":
        return {"question": f"Что означает режим порта `{m}` в объявлении сущности?", "correct": MODES[m],
                "distractors": [v for k, v in MODES.items() if k != m]}
    return {"question": f"Какой режим порта соответствует описанию: «{MODES[m]}»?", "correct": m,
            "distractors": [k for k in MODES if k != m], "options_code": True}


def random_ports(rng, n_groups=None):
    n_groups = n_groups or rng.randint(3, 6)
    used = set()
    ports = []
    for k in range(n_groups):
        mode = "in" if k < max(1, n_groups - 2) else "out"
        if k == n_groups - 1:
            mode = "out"
        cnt = rng.choice([1, 1, 2, 3])
        names = []
        while len(names) < cnt:
            nm = rng.choice(WORDS) + rng.choice(["", "_in", "_out", "_a", "_b", "_en", str(rng.randint(0, 9))])
            if nm not in used and nm not in RESERVED:
                used.add(nm)
                names.append(nm)
        w = rng.choice([1, 1, 1, 4, 8, 16, 3, 2])
        typ = "std_logic" if w == 1 else f"std_logic_vector({w - 1} downto 0)"
        ports.append((names, mode, typ, w))
    return ports


def _bits_of(ports, mode):
    return sum(len(n) * w for n, m, t, w in ports if m == mode)


@template(id="ch03_entity_count", chapter=3, topic="Сущность и архитектура", qtype="single",
          title="Анализ объявления сущности", text="Сколько {входных бит|выходных бит|портов} у сущности? {сгенерированная сущность}",
          space={"seed": list(range(600)), "metric": ["in_bits", "out_bits", "ports"]}, source="book_based")
def _entity_count(p, rng):
    ports = random_ports(rng)
    code = entity(f"ckt_{rng.choice('abcdefgh')}", [(n, m, t) for n, m, t, _ in ports])
    if p["metric"] == "in_bits":
        ans, qs = _bits_of(ports, "in"), "Сколько всего входных одноразрядных сигналов (бит) у описанного модуля?"
    elif p["metric"] == "out_bits":
        ans, qs = _bits_of(ports, "out"), "Сколько всего выходных одноразрядных сигналов (бит) у описанного модуля?"
    else:
        ans, qs = sum(len(n) for n, *_ in ports), "Сколько портов (имен портов) объявлено в сущности?"
    return {"question": qs, "code": code, "correct": str(ans), "distractors": near_ints(ans, rng, lo=0)}


ENTITY_ERRORS = {
    "missing_semi": "Пропущена точка с запятой между объявлениями портов",
    "extra_semi": "Лишняя точка с запятой после последнего порта перед закрывающей скобкой",
    "end_name": "Имя после end не совпадает с именем сущности",
    "mode": "Указан несуществующий режим порта",
    "is": "Пропущено ключевое слово is после имени сущности",
    "type": "Указан несуществующий тип данных порта",
}


@template(id="ch03_entity_error", chapter=3, topic="Сущность и архитектура", qtype="single",
          title="Ошибка в объявлении сущности", text="Какая ошибка допущена в объявлении сущности? {сгенерированная сущность с ошибкой}",
          space={"seed": list(range(300)), "err": list(ENTITY_ERRORS)}, source="book_ex", difficulty=2)
def _entity_error(p, rng):
    ports = random_ports(rng, rng.randint(3, 5))
    name = f"ckt_{rng.choice('abcdefgh')}"
    lines = [f"entity {name} is", "port ("]
    for i, (n, m, t, _) in enumerate(ports):
        end = ");" if i == len(ports) - 1 else ";"
        lines.append(f"    {', '.join(n)} : {m} {t}{end}")
    lines.append(f"end {name};")
    e = p["err"]
    last = len(lines) - 2
    if e == "missing_semi":
        k = rng.randint(2, last - 1)
        lines[k] = lines[k][:-1]
    elif e == "extra_semi":
        lines[last] = lines[last][:-2] + ";)"
    elif e == "end_name":
        lines[-1] = f"end {name}_top;"
    elif e == "mode":
        k = rng.randint(2, last)
        lines[k] = lines[k].replace(" : in ", " : input ").replace(" : out ", " : output ")
    elif e == "is":
        lines[0] = f"entity {name}"
    elif e == "type":
        k = rng.randint(2, last)
        lines[k] = lines[k].replace("std_logic_vector", "std_logic_vec") if "vector" in lines[k] \
            else lines[k].replace("std_logic", "std_bit")
    ans = ENTITY_ERRORS[e]
    return {"question": "В объявлении сущности допущена ошибка. Какая?", "code": "\n".join(lines),
            "correct": ans, "distractors": rng.sample([v for k, v in ENTITY_ERRORS.items() if k != e], 3)}


@template(id="ch03_entity_write", chapter=3, topic="Сущность и архитектура", qtype="code",
          title="Написать объявление сущности", text="Разработайте объявление сущности {имя} с портами: {список портов}",
          space={"seed": list(range(1000))}, source="book_ex")
def _entity_write(p, rng):
    ports = random_ports(rng)
    name = f"{rng.choice(WORDS)}_{rng.choice(['unit', 'ctrl', 'sys', 'blk', 'ckt'])}"
    desc = []
    for n, m, t, w in ports:
        kind = "одноразрядный" if w == 1 else f"{w}-разрядный вектор (старший бит слева)"
        desc.append(f"• {', '.join(n)} – {'вход' if m == 'in' else 'выход'}, {kind}")
    code = f"{LIB}\n\n" + entity(name, [(n, m, t) for n, m, t, _ in ports])
    return {"question": f"Разработайте объявление сущности `{name}` (с подключением библиотек) "
                        f"со следующими портами типа std_logic / std_logic_vector:\n" + "\n".join(desc),
            "answer": code}


STD_LOGIC_VALUES = {
    "U": "не инициализировано", "X": "принудительное неизвестное состояние", "0": "принудительный 0",
    "1": "принудительная 1", "Z": "высокий импеданс", "W": "слабое неизвестное состояние",
    "L": "слабый 0", "H": "слабая 1", "-": "безразличное значение (don't care)",
}


@template(id="ch03_std_logic", chapter=3, topic="Векторы и типы", qtype="single",
          title="Значения типа std_logic", text="Что означает значение '{v}' типа std_logic? / Каким символом обозначается {смысл}?",
          space={"v": list(STD_LOGIC_VALUES), "dir": ["v2m", "m2v"]}, source="book_based")
def _std_logic(p, rng):
    v = p["v"]
    others = [k for k in STD_LOGIC_VALUES if k != v]
    rng.shuffle(others)
    if p["dir"] == "v2m":
        return {"question": f"Что означает значение `'{v}'` типа std_logic?", "correct": STD_LOGIC_VALUES[v],
                "distractors": [STD_LOGIC_VALUES[k] for k in others[:3]]}
    return {"question": f"Каким значением типа std_logic обозначается «{STD_LOGIC_VALUES[v]}»?",
            "correct": f"'{v}'", "distractors": [f"'{k}'" for k in others[:3]], "options_code": True}


LIB_ITEMS = [
    ("тип std_logic", "IEEE.std_logic_1164"), ("тип std_logic_vector", "IEEE.std_logic_1164"),
    ("функцию rising_edge()", "IEEE.std_logic_1164"), ("тип unsigned", "IEEE.numeric_std"),
    ("тип signed", "IEEE.numeric_std"), ("функцию to_unsigned()", "IEEE.numeric_std"),
    ("функцию to_integer()", "IEEE.numeric_std"), ("функцию resize()", "IEEE.numeric_std"),
    ("константу MATH_PI", "IEEE.math_real"), ("функцию SQRT() для типа real", "IEEE.math_real"),
    ("компоненты Xilinx (VComponents)", "UNISIM"),
]
LIBS = ["IEEE.std_logic_1164", "IEEE.numeric_std", "IEEE.math_real", "UNISIM", "IEEE.std_logic_arith"]


@template(id="ch03_library", chapter=3, topic="Библиотеки", qtype="single",
          title="Какой пакет подключить", text="Какой пакет нужно подключить, чтобы использовать {элемент}?",
          space={"i": list(range(len(LIB_ITEMS)))}, source="book_based")
def _library(p, rng):
    item, lib = LIB_ITEMS[p["i"]]
    return {"question": f"Какой пакет нужно подключить, чтобы использовать {item}?", "correct": lib,
            "distractors": [l for l in LIBS if l != lib], "options_code": True}


NONSTD = ["IEEE.std_logic_arith", "IEEE.std_logic_unsigned", "IEEE.std_logic_signed"]
STD = ["IEEE.std_logic_1164", "IEEE.numeric_std", "IEEE.math_real", "IEEE.numeric_bit", "IEEE.math_complex"]


@template(id="ch03_nonstd_lib", chapter=3, topic="Библиотеки", qtype="single",
          title="Нестандартная библиотека", text="Какой из пакетов НЕ является стандартным пакетом IEEE?",
          space={"i": [0, 1, 2], "s": list(range(10))}, source="book_based")
def _nonstd(p, rng):
    return {"question": "Какой из пакетов НЕ является стандартной библиотекой IEEE (его использование не рекомендуется)?",
            "correct": NONSTD[p["i"]], "distractors": rng.sample(STD, 3), "options_code": True,
            "explanation": "std_logic_arith, std_logic_unsigned и std_logic_signed – пакеты Synopsys."}


@template(id="ch03_to_unsigned", chapter=3, topic="Библиотеки", qtype="single",
          title="Преобразование integer → std_logic_vector",
          text="i1 <= {N}; v2 <= std_logic_vector(to_unsigned(i1, v2'length)); Чему равен v2?",
          space={"w": [3, 4, 5, 6, 8], "n": list(range(256))}, filter=lambda p: p["n"] < 2 ** p["w"],
          source="book_based")
def _to_unsigned(p, rng):
    w, n = p["w"], p["n"]
    s = to_bits(n, w)
    d = [s[::-1], to_bits(n + 1, w), to_bits(n - 1, w)] + bit_variants(s, rng)
    return {"question": "Какое значение получит сигнал v2?",
            "code": f"signal v2 : std_logic_vector({w - 1} downto 0);\nsignal i1 : integer;\n...\n"
                    f"i1 <= {n};\nv2 <= std_logic_vector(to_unsigned(i1, v2'length));",
            "correct": q(s), "distractors": [q(x) for x in d if x != s], "options_code": True}


DECL = [
    ("сигнал (signal) архитектуры", "в декларативной части архитектуры, между architecture … is и begin"),
    ("переменная (variable)", "внутри процесса (функции, процедуры) перед его begin"),
    ("компонент (component)", "в декларативной части архитектуры, между architecture … is и begin"),
    ("порт модуля", "в объявлении сущности (entity) в списке port"),
]
DECL_WRONG = ["после ключевого слова begin архитектуры", "после end architecture",
              "в разделе library/use", "внутри оператора case"]


@template(id="ch03_decl_place", chapter=3, topic="Сигналы и переменные", qtype="single",
          title="Где объявляются объекты", text="Где объявляется {объект}?",
          space={"i": list(range(len(DECL))), "s": list(range(4))}, source="book_based")
def _decl_place(p, rng):
    what, where = DECL[p["i"]]
    pool = [w for _, w in DECL if w != where] + DECL_WRONG
    return {"question": f"Где объявляется {what}?", "correct": where, "distractors": rng.sample(sorted(set(pool)), 3)}


ASSIGN = [("сигналу", "<="), ("переменной", ":="), ("константе при объявлении", ":="),
          ("начального значения сигналу при объявлении", ":=")]


@template(id="ch03_assign_op", chapter=3, topic="Сигналы и переменные", qtype="single",
          title="Оператор присваивания", text="Какой оператор используется для присваивания значения {объекту}?",
          space={"i": list(range(len(ASSIGN)))}, source="book_based")
def _assign_op(p, rng):
    what, op = ASSIGN[p["i"]]
    return {"question": f"Какой оператор используется для присваивания значения {what}?", "correct": op,
            "distractors": [o for o in ["<=", ":=", "=", "=>", "->"] if o != op], "options_code": True}
