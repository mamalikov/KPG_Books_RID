"""Глава 6: операторы VHDL."""
import itertools

from core.registry import template
from core.vhdl import SHIFT_OPS, shift, vhdl_rem, vhdl_mod, to_bits, vec_op, signed_val
from tasks.common import bit_variants, q


@template(id="ch06_shift", chapter=6, topic="Операторы сдвига", qtype="single",
          title="Результат оператора сдвига", text='result <= "{вектор}" {sll|srl|sla|sra|rol|ror} {n}; Чему равен result?',
          space={"val": list(range(256)), "op": list(SHIFT_OPS), "n": [1, 2, 3, 4]},
          filter=lambda p: len({shift(to_bits(p["val"], 8), o, p["n"]) for o in SHIFT_OPS}) >= 4,
          source="book_based", difficulty=2)
def _shift(p, rng):
    s = to_bits(p["val"], 8)
    r = shift(s, p["op"], p["n"])
    others = [shift(s, o, p["n"]) for o in SHIFT_OPS if o != p["op"]]
    return {"question": f"Чему равен результат выражения для сигнала типа bit_vector(7 downto 0)?",
            "code": f'result <= "{s}" {p["op"]} {p["n"]};', "correct": q(r),
            "distractors": [q(x) for x in others if x != r], "options_code": True,
            "explanation": f"{p['op']} – {SHIFT_OPS[p['op']]}. Логические сдвиги заполняют освободившиеся разряды "
                           f"нулями, sra размножает старший бит, sla – младший, rol/ror переносят биты по кругу."}


@template(id="ch06_shift_which", chapter=6, topic="Операторы сдвига", qtype="single",
          title="Определите оператор сдвига", text='Какой оператор превращает "{A}" в "{B}" при сдвиге на {n}?',
          space={"val": list(range(256)), "op": list(SHIFT_OPS), "n": [1, 2, 3]},
          filter=lambda p: [shift(to_bits(p["val"], 8), o, p["n"]) for o in SHIFT_OPS].count(
              shift(to_bits(p["val"], 8), p["op"], p["n"])) == 1,
          source="author", difficulty=2)
def _shift_which(p, rng):
    s = to_bits(p["val"], 8)
    r = shift(s, p["op"], p["n"])
    return {"question": f'Какой оператор сдвига дает "{r}" из "{s}" при сдвиге на {p["n"]} разряд(а)?',
            "correct": p["op"], "distractors": [o for o in SHIFT_OPS if o != p["op"]], "options_code": True,
            "explanation": f"{p['op']} – {SHIFT_OPS[p['op']]}."}


@template(id="ch06_shift_desc", chapter=6, topic="Операторы сдвига", qtype="single",
          title="Назначение оператора сдвига", text="Какой оператор выполняет {описание}?",
          space={"op": list(SHIFT_OPS)}, source="book_based")
def _shift_desc(p, rng):
    return {"question": f"Какой оператор выполняет {SHIFT_OPS[p['op']]}?", "correct": p["op"],
            "distractors": [o for o in SHIFT_OPS if o != p["op"]], "options_code": True}


VALS = [v for v in range(-20, 21) if v != 0]
DIVS = [v for v in range(-9, 10) if abs(v) >= 2]


@template(id="ch06_remmod", chapter=6, topic="mod и rem", qtype="single",
          title="Вычисление mod и rem", text="Чему равно {X} {mod|rem} {Y}?",
          space={"x": VALS, "y": DIVS, "op": ["rem", "mod"]},
          filter=lambda p: p["x"] % p["y"] != 0, source="book_based", difficulty=2)
def _remmod(p, rng):
    x, y = p["x"], p["y"]
    r = vhdl_rem(x, y) if p["op"] == "rem" else vhdl_mod(x, y)
    other = vhdl_mod(x, y) if p["op"] == "rem" else vhdl_rem(x, y)
    cands = [other, -r, abs(r), r + abs(y), r - abs(y)]
    return {"question": f"Чему равно значение выражения `{x} {p['op']} {y}` (тип integer)?",
            "correct": str(r), "distractors": [str(c) for c in cands if c != r],
            "explanation": "Знак rem совпадает со знаком делимого, знак mod – со знаком делителя; "
                           f"{x} rem {y} = {vhdl_rem(x, y)}, {x} mod {y} = {vhdl_mod(x, y)}."}


@template(id="ch06_intdiv", chapter=6, topic="mod и rem", qtype="single",
          title="Целочисленное деление", text="Чему равно {X} / {Y} для integer?",
          space={"x": VALS, "y": DIVS}, filter=lambda p: p["x"] % p["y"] != 0 and (p["x"] < 0) != (p["y"] < 0),
          source="author", difficulty=3)
def _intdiv(p, rng):
    x, y = p["x"], p["y"]
    tr = int(x / y)
    fl = x // y
    return {"question": f"Чему равно значение выражения `{x} / {y}` (тип integer)?", "correct": str(tr),
            "distractors": [str(fl), str(-tr), str(tr - 1 if tr - 1 != fl else tr + 1)],
            "explanation": "Целочисленное деление в VHDL округляет к нулю; поэтому (X rem Y) = X – (X / Y)·Y."}


CONCAT = [
    ("C_val <= A_val & \"00\";", lambda a, b: a + "00"),
    ("C_val <= \"11\" & B_val;", lambda a, b: "11" + b),
    ("C_val <= '1' & A_val & '0';", lambda a, b: "1" + a + "0"),
    ("C_val <= B_val(1 downto 0) & A_val;", lambda a, b: b[2:] + a),
    ("C_val <= A_val(3) & A_val(3) & A_val;", lambda a, b: a[0] * 2 + a),
    ("D_val <= A_val & B_val;", lambda a, b: a + b),
    ("D_val <= B_val & A_val;", lambda a, b: b + a),
    ("D_val <= \"0001\" & B_val;", lambda a, b: "0001" + b),
]


@template(id="ch06_concat", chapter=6, topic="Конкатенация", qtype="single",
          title="Результат конкатенации", text="A_val = {A}, B_val = {B}; {выражение с &}. Чему равен результат?",
          space={"a": list(range(16)), "b": list(range(16)), "k": list(range(len(CONCAT)))},
          source="book_based")
def _concat(p, rng):
    a, b = to_bits(p["a"], 4), to_bits(p["b"], 4)
    stmt, f = CONCAT[p["k"]]
    r = f(a, b)
    tgt = stmt.split(" ")[0]
    swapped = f(b, a)
    d = [swapped, r[::-1]] + bit_variants(r, rng)
    return {"question": f"Каким будет значение {tgt} после выполнения оператора?",
            "code": "signal A_val, B_val : std_logic_vector(3 downto 0);\n"
                    "signal C_val : std_logic_vector(5 downto 0);\n"
                    "signal D_val : std_logic_vector(7 downto 0);\n"
                    f"-- A_val = \"{a}\", B_val = \"{b}\"\n{stmt}",
            "correct": q(r), "distractors": [q(x) for x in d if x != r], "options_code": True}


CONCAT_W = [("A_val & \"00\"", 6), ("'1' & A_val & '0'", 6), ("A_val & B_val", 8), ("\"11\" & B_val", 6),
            ("A_val & '1'", 5), ("A_val(2 downto 0) & B_val", 7), ("B_val & B_val & A_val", 12),
            ("'0' & A_val", 5), ("A_val(1 downto 0) & \"11\"", 4)]


@template(id="ch06_concat_width", chapter=6, topic="Конкатенация", qtype="truefalse",
          title="Допустимость присваивания по разрядности",
          text="signal X : std_logic_vector({N-1} downto 0); X <= {выражение с &}; Допустимо?",
          space={"k": list(range(len(CONCAT_W))), "w": [4, 5, 6, 7, 8, 12]}, source="author")
def _concat_width(p, rng):
    e, n = CONCAT_W[p["k"]]
    return {"question": "Допустимо ли следующее присваивание (A_val, B_val – std_logic_vector(3 downto 0))?",
            "code": f"signal X : std_logic_vector({p['w'] - 1} downto 0);\n...\nX <= {e};",
            "truth": n == p["w"],
            "explanation": f"Разрядность выражения – {n} бит, сигнала X – {p['w']} бит; при присваивании "
                           f"векторов разрядности должны совпадать."}


GROUPS = [
    ("логические", ["and", "or", "nand", "nor", "xor", "xnor"]),
    ("сравнения", ["=", "/=", "<", "<=", ">", ">="]),
    ("сдвига", ["sll", "srl", "sla", "sra", "rol", "ror"]),
    ("сложения", ["+ (сложение)", "- (вычитание)", "&"]),
    ("знаковые", ["+ (унарный)", "- (унарный)"]),
    ("умножения", ["*", "/", "mod", "rem"]),
    ("другие", ["**", "abs", "not"]),
]
OP_GROUP = {op: (gi, g) for gi, (g, ops) in enumerate(GROUPS) for op in ops}
OPS_ALL = list(OP_GROUP)


def op_expr(op):
    if op.endswith("(унарный)"):
        return op[0] + "a"
    if op in ("abs", "not"):
        return f"{op} a"
    return f"a {op.split(' (')[0]} b"


@template(id="ch06_op_group", chapter=6, topic="Приоритет операторов", qtype="single",
          title="Группа оператора", text="К какой группе операторов относится «{оператор}»?",
          space={"op": OPS_ALL}, source="book_based")
def _op_group(p, rng):
    gi, g = OP_GROUP[p["op"]]
    others = [x for _, (x, _o) in enumerate(GROUPS) if x != g]
    return {"question": f"К какой группе операторов VHDL относится оператор в выражении `{op_expr(p['op'])}`?", "correct": g,
            "distractors": rng.sample(others, 3)}


@template(id="ch06_group_multi", chapter=6, topic="Приоритет операторов", qtype="multi",
          title="Все операторы группы", text="Отметьте все операторы, относящиеся к группе «{группа}»",
          space={"g": list(range(len(GROUPS))), "k": [1, 2, 3], "seed": list(range(30))},
          filter=lambda p: p["k"] <= len(GROUPS[p["g"]][1]), source="book_based", difficulty=2)
def _group_multi(p, rng):
    name, ops = GROUPS[p["g"]]
    yes = rng.sample(ops, p["k"])
    no = rng.sample([o for o in OPS_ALL if OP_GROUP[o][1] != name], 6 - p["k"])
    return {"question": f"Отметьте ВСЕ выражения, в которых используется оператор из группы «{name}».",
            "correct": [op_expr(o) for o in yes], "distractors": [op_expr(o) for o in no],
            "n_options": 6, "options_code": True,
            "explanation": "; ".join(f"{op_expr(o)} – {OP_GROUP[o][1]}" for o in yes + no)}


@template(id="ch06_precedence", chapter=6, topic="Приоритет операторов", qtype="single",
          title="Сравнение приоритетов", text="Какой оператор имеет более высокий приоритет: {X} или {Y}?",
          space={"pair": [list(c) for c in itertools.combinations(OPS_ALL, 2)]},
          source="book_based", difficulty=2)
def _precedence(p, rng):
    a, b = p["pair"]
    ga, gb = OP_GROUP[a][0], OP_GROUP[b][0]
    same = "Одинаковый: операторы одной группы не упорядочены"
    ea, eb = f"`{op_expr(a)}`", f"`{op_expr(b)}`"
    ans = ea if ga > gb else eb if gb > ga else same
    return {"question": f"Какой из операторов имеет более высокий приоритет: в {ea} или в {eb}?",
            "correct": ans, "distractors": [x for x in (ea, eb, same) if x != ans] + ["Зависит от синтезатора"],
            "keep_order": False,
            "explanation": f"{ea} – группа «{OP_GROUP[a][1]}», {eb} – группа «{OP_GROUP[b][1]}». Порядок групп по "
                           "возрастанию приоритета: логические, сравнения, сдвига, сложения, знаковые, умножения, другие."}


@template(id="ch06_vec_logic", chapter=6, topic="Логические операторы", qtype="single",
          title="Логические операции над векторами", text='Чему равно "{A}" {and|or|xor|nand|nor|xnor} "{B}"?',
          space={"w": [4, 8], "a": list(range(256)), "b": list(range(256)),
                 "op": ["and", "or", "xor", "nand", "nor", "xnor"]},
          filter=lambda p: p["a"] < (1 << p["w"]) and p["b"] < (1 << p["w"]) and p["a"] != p["b"],
          source="author")
def _vec_logic(p, rng):
    a, b = to_bits(p["a"], p["w"]), to_bits(p["b"], p["w"])
    r = vec_op(a, b, p["op"])
    others = {vec_op(a, b, o) for o in ["and", "or", "xor", "nand", "nor", "xnor"]} - {r}
    return {"question": "Чему равен результат побитовой операции над векторами?",
            "code": f'R <= "{a}" {p["op"]} "{b}";', "correct": q(r), "distractors": [q(x) for x in sorted(others)],
            "options_code": True}


REL = {"<": lambda a, b: a < b, ">": lambda a, b: a > b, "<=": lambda a, b: a <= b,
       ">=": lambda a, b: a >= b, "=": lambda a, b: a == b, "/=": lambda a, b: a != b}


@template(id="ch06_relational", chapter=6, topic="Операторы сравнения", qtype="truefalse",
          title="Сравнение signed/unsigned", text='{signed|unsigned}("{A}") {op} {signed|unsigned}("{B}") – истинно?',
          space={"a": list(range(16)), "b": list(range(16)), "op": list(REL), "t": ["unsigned", "signed"]},
          filter=lambda p: p["a"] != p["b"] or p["op"] in ("=", "/=", "<=", ">="), source="author", difficulty=2)
def _relational(p, rng):
    a, b = to_bits(p["a"], 4), to_bits(p["b"], 4)
    conv = signed_val if p["t"] == "signed" else (lambda s: int(s, 2))
    va, vb = conv(a), conv(b)
    truth = REL[p["op"]](va, vb)
    return {"question": "Истинно ли выражение (пакет IEEE.numeric_std)?",
            "code": f'{p["t"]}("{a}") {p["op"]} {p["t"]}("{b}")', "truth": truth,
            "explanation": f"Как {p['t']}: \"{a}\" = {va}, \"{b}\" = {vb}."}


REL_NAMES = {"=": "равно", "/=": "не равно", "<": "меньше", "<=": "меньше или равно", ">": "больше", ">=": "больше или равно"}


@template(id="ch06_rel_symbol", chapter=6, topic="Операторы сравнения", qtype="single",
          title="Обозначение операторов сравнения", text="Как в VHDL записывается оператор «{название}»?",
          space={"op": list(REL_NAMES)}, source="book_based")
def _rel_symbol(p, rng):
    others = [o for o in list(REL_NAMES) + ["!=", "==", "<>"] if o != p["op"]]
    if p["op"] == "/=":
        others = ["!=", "<>", "=/"] + others
    return {"question": f"Как в VHDL записывается оператор сравнения «{REL_NAMES[p['op']]}»?",
            "correct": p["op"], "distractors": others[:3] if p["op"] == "/=" else rng.sample(others, 3),
            "options_code": True}
