"""Главы 4–5: параллельные операторы и поведенческие модели."""
import itertools
import random

from core.registry import template
from core.vhdl import (LIB, VARS, entity, func_code, func_notation, STYLE_TITLES, minterms,
                       random_expr, expr_str, expr_tt, tt_column, to_bits, eval_expr, var_bit, minimize,
                       term_vhdl)
from tasks.common import bit_variants, q, num_distractors


def _func_list():
    out = [(2, t) for t in range(1, 15)] + [(3, t) for t in range(1, 255)]
    rng = random.Random(4)
    out += [(4, t) for t in sorted(rng.sample(range(1, 65535), 2500))]
    return out


FUNCS = _func_list()
FORM_TITLES = {"sigma": "суммой минтермов", "pi": "произведением макстермов",
               "sop": "логическим выражением (ДНФ)", "pos": "логическим выражением (КНФ)"}


def _func_task(p, styles_title):
    n, tt = FUNCS[p["f"]]
    vs = VARS[:n]
    notation = func_notation(tt, n, p["form"])
    code = func_code(tt, n, p["style"], name="my_func")
    return {"question": f"Разработайте VHDL-модель (сущность и архитектуру) функции, заданной "
                        f"{FORM_TITLES[p['form']]}:\n{notation}\n"
                        f"Входы {', '.join(vs)}, выход F (std_logic). Используйте {STYLE_TITLES[p['style']]}.",
            "answer": code,
            "explanation": f"Единичные наборы (A – старший разряд): {', '.join(to_bits(m, n) for m in minterms(tt, n))}."}


@template(id="ch04_func_code", chapter=4, topic="Параллельные операторы", qtype="code",
          title="Реализация логической функции параллельными операторами",
          text="Разработайте модель функции {F, заданной Σ/Π/ДНФ/КНФ} с помощью {<= | when…else | with…select}",
          space={"f": list(range(len(FUNCS))), "form": ["sigma", "pi", "sop", "pos"],
                 "style": ["csa", "when", "select"]}, source="book_ex", difficulty=2)
def _f4(p, rng):
    return _func_task(p, "")


@template(id="ch05_func_code", chapter=5, topic="Последовательные операторы", qtype="code",
          title="Реализация логической функции оператором if / case",
          text="Разработайте поведенческую модель функции {F} с применением оператора {if | case}",
          space={"f": list(range(len(FUNCS))), "form": ["sigma", "pi", "sop", "pos"], "style": ["if", "case"]},
          source="book_ex", difficulty=2)
def _f5(p, rng):
    return _func_task(p, "")


def _expr_circuit(rng, n):
    vs = VARS[:n]
    k = rng.randint(2, 3)
    inter = [random_expr(rng, vs, depth=1) for _ in range(k)]
    names = [f"S{i + 1}" for i in range(k)]
    ops = [rng.choice(["or", "and", "xor"]) for _ in range(k - 1)]
    final = ("var", names[0])
    for nm, op in zip(names[1:], ops):
        final = (op, final, ("var", nm))
    return vs, names, inter, final


def _circuit_code(vs, names, inter, final, order=None):
    ent = entity("my_circuit", [(list(vs), "in", "std_logic"), (["F"], "out", "std_logic")])
    stm = [f"    {nm} <= {expr_str(e)};" for nm, e in zip(names, inter)] + [f"    F <= {expr_str(final)};"]
    if order:
        stm = [stm[i] for i in order]
    return (f"{ent}\n\narchitecture arch of my_circuit is\n    signal {', '.join(names)} : std_logic;\n"
            f"begin\n" + "\n".join(stm) + "\nend arch;")


def _circuit_eval(vs, names, inter, final, env):
    env = dict(env)
    for nm, e in zip(names, inter):
        env[nm] = eval_expr(e, env)
    return env, eval_expr(final, env)


def _circuit_tt(vs, names, inter, final):
    n = len(vs)
    tt = 0
    for i in range(1 << n):
        env = {v: var_bit(i, k, n) for k, v in enumerate(vs)}
        if _circuit_eval(vs, names, inter, final, env)[1]:
            tt |= 1 << i
    return tt


@template(id="ch04_csa_truth", chapter=4, topic="Параллельные операторы", qtype="single",
          title="Таблица истинности по коду с промежуточными сигналами",
          text="Чему равен выход F на каждом наборе входов схемы, описанной кодом? {архитектура из нескольких <=}",
          space={"n": [2, 3], "seed": list(range(1500))}, source="book_based", difficulty=2)
def _csa_truth(p, rng):
    n = p["n"]
    for _ in range(50):
        vs, names, inter, final = _expr_circuit(rng, n)
        tt = _circuit_tt(vs, names, inter, final)
        if 0 < tt < (1 << (1 << n)) - 1:
            break
    col = tt_column(tt, n)
    order = list(range(len(names) + 1))
    rng.shuffle(order)
    code = _circuit_code(vs, names, inter, final, order)
    heads = ", ".join(vs)
    sets = ", ".join(to_bits(i, n) for i in range(1 << n))
    spaced = lambda bits: " ".join(bits)
    rows = []
    for i in range(1 << n):
        env, f = _circuit_eval(vs, names, inter, final, {v: var_bit(i, k, n) for k, v in enumerate(vs)})
        rows.append(f"`{' '.join(to_bits(i, n))} | {'  '.join(str(int(env[nm])) for nm in names)} | {int(f)}`")
    table = f"`{' '.join(vs)} | {' '.join(names)} | F`\n" + "\n".join(rows)
    return {"question": f"Код описывает комбинационную схему со входами {heads} и выходом F. Найдите значение F "
                        f"на каждом наборе входов {''.join(vs)} = {sets} (в этом порядке). "
                        f"Какая последовательность значений F получится?",
            "code": code, "correct": spaced(col), "distractors": [spaced(b) for b in bit_variants(col, rng, 4)],
            "options_code": True,
            "explanation": "Порядок параллельных операторов не важен: каждый промежуточный сигнал вычисляется "
                           "из своих входов, и строки можно читать в любом порядке.\n" + table}


@template(id="ch04_csa_eval", chapter=4, topic="Параллельные операторы", qtype="single",
          title="Значения промежуточных сигналов",
          text="Какие значения примут промежуточные сигналы и выход при входах {набор}?",
          space={"n": [3, 4], "seed": list(range(800)), "inp": list(range(16))},
          filter=lambda p: p["inp"] < (1 << p["n"]), source="book_based", difficulty=2)
def _csa_eval(p, rng):
    n = p["n"]
    vs, names, inter, final = _expr_circuit(rng, n)
    env = {v: var_bit(p["inp"], k, n) for k, v in enumerate(vs)}
    full, f = _circuit_eval(vs, names, inter, final, env)
    sigs = names + ["F"]
    vals = [full[nm] for nm in names] + [f]
    fmt = lambda vv: ", ".join(f"{s}='{v}'" for s, v in zip(sigs, vv))
    correct = fmt(vals)
    d = []
    for _ in range(12):
        vv = list(vals)
        k = rng.randrange(len(vv))
        vv[k] ^= 1
        if rng.random() < 0.4:
            vv[rng.randrange(len(vv))] ^= 1
        if vv != vals:
            d.append(fmt(vv))
    inputs = ", ".join(f"{v}='{env[v]}'" for v in vs)
    return {"question": f"Какие значения примут сигналы при {inputs}?",
            "code": _circuit_code(vs, names, inter, final), "correct": correct, "distractors": d}


@template(id="ch04_csa_order", chapter=4, topic="Параллельные операторы", qtype="truefalse",
          title="Эквивалентность архитектур при перестановке операторов",
          text="Эквивалентны ли две архитектуры, отличающиеся {порядком | содержимым} операторов?",
          space={"seed": list(range(400)), "same": [True, False]}, source="book_based")
def _csa_order(p, rng):
    vs, names, inter, final = _expr_circuit(rng, 3)
    order = list(range(len(names) + 1))
    while order == sorted(order):
        rng.shuffle(order)
    a = _circuit_code(vs, names, inter, final)
    if p["same"]:
        b = _circuit_code(vs, names, inter, final, order)
        ex = "Параллельные операторы можно переставлять – описываемая схема не меняется."
    else:
        tt0 = _circuit_tt(vs, names, inter, final)
        for _ in range(50):
            k = rng.randrange(len(inter))
            inter2 = list(inter)
            inter2[k] = random_expr(rng, vs, depth=1)
            if _circuit_tt(vs, names, inter2, final) != tt0:
                break
        b = _circuit_code(vs, names, inter2, final, order)
        ex = "Помимо перестановки изменено выражение одного из сигналов – функции различаются."
    a_arch = a.split("\n\n", 1)[1]
    b_arch = b.split("\n\n", 1)[1].replace("architecture arch", "architecture arch2").replace("end arch;", "end arch2;")
    return {"question": "Описывают ли архитектуры arch и arch2 одну и ту же схему (функцию F)?",
            "code": a.split("\n\n", 1)[0] + "\n\n" + a_arch + "\n\n" + b_arch, "truth": p["same"], "explanation": ex}


@template(id="ch04_when_eval", chapter=4, topic="Условное и выборочное присваивание", qtype="single",
          title="Вычисление when…else (приоритет условий)",
          text="Какое значение примет F при A,B,C = {набор}? {цепочка when…else}",
          space={"seed": list(range(400)), "abc": list(range(8))}, source="book_based")
def _when_eval(p, rng):
    sigs = ["A", "B", "C"]
    rng.shuffle(sigs)
    lv = [rng.choice("01") for _ in sigs]
    codes = rng.sample(["00", "01", "10", "11"], 4)
    lines = [f'"{codes[i]}" when ({s} = \'{l}\') else' for i, (s, l) in enumerate(zip(sigs, lv))]
    lines.append(f'"{codes[3]}";')
    code = "F <= " + "\n     ".join(lines)
    env = {v: str(var_bit(p["abc"], k, 3)) for k, v in enumerate("ABC")}
    ans = codes[3]
    for i, (s, l) in enumerate(zip(sigs, lv)):
        if env[s] == l:
            ans = codes[i]
            break
    inputs = ", ".join(f"{v}='{env[v]}'" for v in "ABC")
    return {"question": f"Какое значение получит F (std_logic_vector(1 downto 0)) при {inputs}?",
            "code": code, "correct": q(ans), "distractors": [q(c) for c in codes if c != ans],
            "options_code": True,
            "explanation": "Условия when…else проверяются сверху вниз, выбирается первое истинное."}


def _ranges(rng):
    cuts = sorted(rng.sample(range(1, 16), 2))
    return [(0, cuts[0] - 1), (cuts[0], cuts[1] - 1), (cuts[1], 15)]


@template(id="ch04_select_eval", chapter=4, topic="Условное и выборочное присваивание", qtype="single",
          title="Вычисление with…select (дешифратор диапазонов)",
          text="Какое значение примет SZ_OUT при D_IN = {значение}? {with D_IN select … when others}",
          space={"seed": list(range(300)), "v": list(range(17))}, source="book_based")
def _select_eval(p, rng):
    rs = _ranges(rng)
    outs = rng.sample(["100", "010", "001", "110", "011", "101"], 3)
    rows = []
    for (a, b), o in zip(rs, outs):
        pats = "|".join(f'"{to_bits(i, 4)}"' for i in range(a, b + 1))
        rows.append(f'"{o}" when {pats},')
    rows.append('"000" when others;')
    code = "with D_IN select\n    SZ_OUT <= " + "\n              ".join(rows)
    if p["v"] == 16:
        val = rng.choice(["01X0", "1Z01", "00-1", "U011"])
        ans = "000"
    else:
        val = to_bits(p["v"], 4)
        ans = next(o for (a, b), o in zip(rs, outs) if a <= p["v"] <= b)
    return {"question": f"Какое значение получит SZ_OUT при D_IN = \"{val}\"?", "code": code,
            "correct": q(ans), "distractors": [q(x) for x in outs + ["000", "111"] if x != ans],
            "options_code": True,
            "explanation": "Значения, не перечисленные явно (в том числе содержащие 'X', 'Z', 'U', '-'), "
                           "обрабатываются ветвью when others."}


def mux_code(n, style, width=1, ce=None):
    """Код мультиплексора n:1 (вход Data_in(n-1 downto 0) или векторы D0..Dn-1)."""
    k = (n - 1).bit_length()
    sel_t = "std_logic" if k == 1 else f"std_logic_vector({k - 1} downto 0)"
    if width == 1:
        data_ports = [(["Data_in"], "in", f"std_logic_vector({n - 1} downto 0)")]
        d = lambda i: f"Data_in({i})"
        out_t, zero = "std_logic", "'0'"
    else:
        data_ports = [([f"D{i}" for i in range(n - 1, -1, -1)], "in", f"std_logic_vector({width - 1} downto 0)")]
        d = lambda i: f"D{i}"
        out_t, zero = f"std_logic_vector({width - 1} downto 0)", "(others => '0')"
    lit = (lambda i: f"'{i}'") if k == 1 else (lambda i: f'"{to_bits(i, k)}"')
    ports = data_ports + [(["SEL"], "in", sel_t)] + ([([ce[0]], "in", "std_logic")] if ce else []) + [(["MX_OUT"], "out", out_t)]
    ent = entity(f"mux_{n}t1", ports)
    order = list(range(n - 1, -1, -1))
    if style == "when":
        rows = [f"{d(i)} when (SEL = {lit(i)}) else" for i in order] + [f"{zero};"]
        body = "    MX_OUT <= " + "\n              ".join(rows)
    elif style == "select":
        rows = [f"{d(i)} when {lit(i)}," for i in order] + [f"{zero} when others;"]
        body = "    with SEL select\n        MX_OUT <= " + "\n                  ".join(rows)
    elif style == "if":
        rows = []
        for j, i in enumerate(order):
            kw = "if" if j == 0 else "elsif"
            rows.append(f"            {kw} (SEL = {lit(i)}) then MX_OUT <= {d(i)};")
        rows.append(f"            else MX_OUT <= {zero};\n            end if;")
        inner = "\n".join(rows)
        body = _proc_wrap(inner, ce, zero, "Data_in" if width == 1 else ", ".join(f"D{i}" for i in order))
    else:
        rows = [f"                when {lit(i)} => MX_OUT <= {d(i)};" for i in range(n)]
        rows.append(f"                when others => MX_OUT <= {zero};")
        inner = "            case SEL is\n" + "\n".join(rows) + "\n            end case;"
        body = _proc_wrap(inner, ce, zero, "Data_in" if width == 1 else ", ".join(f"D{i}" for i in order))
    return f"{LIB}\n\n{ent}\n\narchitecture arch of mux_{n}t1 is\nbegin\n{body}\nend arch;"


def _proc_wrap(inner, ce, zero, data_sens):
    sens = f"{data_sens}, SEL" + (f", {ce[0]}" if ce else "")
    if ce:
        lvl = "'1'" if ce[1] == "high" else "'0'"
        core = (f"        if ({ce[0]} = {lvl}) then\n{inner}\n        else\n"
                f"            MX_OUT <= {zero};\n        end if;")
    else:
        core = "\n".join(l[4:] if l.startswith("    ") else l for l in inner.split("\n"))
    return f"    my_mux: process ({sens})\n    begin\n{core}\n    end process my_mux;"


@template(id="ch04_mux_eval", chapter=4, topic="Мультиплексоры и дешифраторы", qtype="single",
          title="Выход мультиплексора", text="Чему равен MX_OUT при Data_in = {данные}, SEL = {выбор}? {код MUX}",
          space={"n": [4, 8], "style": ["when", "select", "if", "case"], "data": list(range(256)), "sel": list(range(8))},
          filter=lambda p: p["sel"] < p["n"] and p["data"] < (1 << p["n"]), source="book_based")
def _mux_eval(p, rng):
    n, k = p["n"], (p["n"] - 1).bit_length()
    data = to_bits(p["data"], n)
    ans = data[n - 1 - p["sel"]]
    wrong = data[p["sel"]]
    return {"question": f"Какое значение будет на выходе MX_OUT при Data_in = \"{data}\" и SEL = \"{to_bits(p['sel'], k)}\"?",
            "code": mux_code(n, p["style"]), "qtype": "single",
            "correct": f"'{ans}'", "distractors": [f"'{'1' if ans == '0' else '0'}'"], "n_options": 2,
            "options_code": True,
            "explanation": f"Выбирается Data_in({p['sel']}); в литерале \"{data}\" левый символ – Data_in({n - 1})"
                           + ("" if wrong == ans else f"; ошибочный отсчет слева дал бы '{wrong}'") + "."}


@template(id="ch05_mux_ce_eval", chapter=5, topic="Последовательные операторы", qtype="single",
          title="Мультиплексор 8:1 со входом разрешения",
          text="Чему равен F_CTRL при CE = {ce}, SEL = {sel}, Data_in = {data}? (if/case внутри process)",
          space={"style": ["if", "case"], "act": ["high", "low"], "ce": ["0", "1"], "data": list(range(256)), "sel": list(range(8))},
          source="book_based", difficulty=2)
def _mux_ce(p, rng):
    code = mux_code(8, p["style"], ce=("CE", p["act"])).replace("MX_OUT", "F_CTRL")
    data = to_bits(p["data"], 8)
    enabled = (p["ce"] == "1") == (p["act"] == "high")
    ans = data[7 - p["sel"]] if enabled else "0"
    sel = to_bits(p["sel"], 3)
    opts = ["'0'", "'1'"]
    return {"question": f"Какое значение будет на выходе F_CTRL при CE = '{p['ce']}', SEL = \"{sel}\", Data_in = \"{data}\"?",
            "code": code, "correct": f"'{ans}'", "distractors": [o for o in opts if o != f"'{ans}'"],
            "n_options": 2, "options_code": True,
            "explanation": ("Мультиплексор разрешен" if enabled else "Мультиплексор запрещен – выход обнулен") +
                           f" (активный уровень CE – {'высокий' if p['act'] == 'high' else 'низкий'})."}


def decoder_code(n, active, style):
    m = 1 << n
    ent = entity(f"dec{n}to{m}", [(["D_IN"], "in", f"std_logic_vector({n - 1} downto 0)"),
                                   (["F_OUT"], "out", f"std_logic_vector({m - 1} downto 0)")])
    def word(i):
        s = to_bits(1 << i, m)
        return s if active == "high" else "".join("0" if c == "1" else "1" for c in s)
    idle = ("0" if active == "high" else "1") * m
    if style == "select":
        rows = [f'"{word(i)}" when "{to_bits(i, n)}",' for i in range(m)] + [f'"{idle}" when others;']
        body = "    with D_IN select\n        F_OUT <= " + "\n                 ".join(rows)
    else:
        rows = [f'"{word(i)}" when (D_IN = "{to_bits(i, n)}") else' for i in range(m)] + [f'"{idle}";']
        body = "    F_OUT <= " + "\n             ".join(rows)
    return f"{LIB}\n\n{ent}\n\narchitecture arch of dec{n}to{m} is\nbegin\n{body}\nend arch;"


@template(id="ch04_decoder_eval", chapter=4, topic="Мультиплексоры и дешифраторы", qtype="single",
          title="Выход дешифратора", text="Дешифратор {n}:{2^n} с активным {уровнем}. Каков F_OUT при D_IN = {вход}?",
          space={"n": [2, 3], "active": ["high", "low"], "v": list(range(8))},
          filter=lambda p: p["v"] < (1 << p["n"]), source="book_ex")
def _decoder_eval(p, rng):
    n, m = p["n"], 1 << p["n"]
    s = to_bits(1 << p["v"], m)
    if p["active"] == "low":
        s = "".join("0" if c == "1" else "1" for c in s)
    rev = s[::-1]
    inv = "".join("0" if c == "1" else "1" for c in s)
    other = to_bits(1 << ((p["v"] + 1) % m), m)
    if p["active"] == "low":
        other = "".join("0" if c == "1" else "1" for c in other)
    return {"question": f"Дешифратор {n}:{m} имеет вход D_IN({n - 1} downto 0) и выход F_OUT({m - 1} downto 0); "
                        f"выход F_OUT(k) активен при D_IN = k, активный уровень выходов – "
                        f"{'высокий' if p['active'] == 'high' else 'низкий'}. Каким будет F_OUT при "
                        f"D_IN = \"{to_bits(p['v'], n)}\"?",
            "correct": q(s), "distractors": [q(x) for x in (rev, inv, other) if x != s], "options_code": True}


GATES = {"and": "И (AND)", "or": "ИЛИ (OR)", "nand": "И-НЕ (NAND)", "nor": "ИЛИ-НЕ (NOR)", "xor": "исключающее ИЛИ (XOR)"}


def gate_code(op, n, style):
    ins = [f"in{i}" for i in range(n)]
    ent = entity(f"{op}{n}", [(["ins"], "in", f"std_logic_vector({n - 1} downto 0)"), (["out1"], "out", "std_logic")])
    base = {"nand": "and", "nor": "or"}.get(op, op)
    chain = f" {base} ".join(f"ins({i})" for i in range(n))
    if style == "csa":
        expr = f"not ({chain})" if op in ("nand", "nor") else chain
        body = f"    out1 <= {expr};"
    elif style in ("when", "select"):
        if op == "xor":
            ones = [i for i in range(1 << n) if bin(i).count("1") % 2 == 1]
            pats = " | ".join(f'"{to_bits(i, n)}"' for i in ones)
            if style == "select":
                body = f"    with ins select\n        out1 <= '1' when {pats},\n                '0' when others;"
            else:
                body = "    out1 <= " + " else\n            ".join(
                    [f"'1' when (ins = \"{to_bits(i, n)}\")" for i in ones]) + " else\n            '0';"
        else:
            special = "1" * n if base == "and" else "0" * n
            v_special = {"and": "1", "nand": "0", "or": "0", "nor": "1"}[op]
            v_other = "0" if v_special == "1" else "1"
            if style == "select":
                body = (f"    with ins select\n        out1 <= '{v_special}' when \"{special}\",\n"
                        f"                '{v_other}' when others;")
            else:
                body = f"    out1 <= '{v_special}' when (ins = \"{special}\") else\n            '{v_other}';"
    else:
        raise ValueError(style)
    return f"{LIB}\n\n{ent}\n\narchitecture arch of {op}{n} is\nbegin\n{body}\nend arch;"


@template(id="ch04_gate_code", chapter=4, topic="Параллельные операторы", qtype="code",
          title="Многовходовый логический элемент",
          text="Реализуйте {N}-входовый элемент {AND|OR|NAND|NOR|XOR} с помощью {<= | when…else | with…select}",
          space={"op": list(GATES), "n": [3, 4, 5, 6, 8], "style": ["csa", "when", "select"]},
          filter=lambda p: not (p["op"] == "xor" and p["n"] > 4 and p["style"] != "csa"), source="book_ex")
def _gate_code(p, rng):
    return {"question": f"Реализуйте VHDL-модель {p['n']}-входового логического элемента {GATES[p['op']]} "
                        f"(вход ins – вектор из {p['n']} бит, выход out1), используя {STYLE_TITLES[p['style']]}.",
            "answer": gate_code(p["op"], p["n"], p["style"])}


@template(id="ch04_mux_code", chapter=4, topic="Мультиплексоры и дешифраторы", qtype="code",
          title="Мультиплексор N:1", text="Реализуйте MUX {N}:1 ({разрядность}) с использованием {when…else | with…select | if | case}",
          space={"n": [2, 4, 8, 16], "style": ["when", "select", "if", "case"], "width": [1, 4, 8]},
          filter=lambda p: not (p["n"] == 16 and p["width"] > 1), source="book_ex")
def _mux_code(p, rng):
    w = "одноразрядными входами (вектор Data_in)" if p["width"] == 1 else f"{p['width']}-разрядными входами D0…D{p['n'] - 1}"
    where = "оператор process с " if p["style"] in ("if", "case") else ""
    return {"question": f"Реализуйте VHDL-модель мультиплексора {p['n']}:1 с {w}, управляющим входом SEL и "
                        f"выходом MX_OUT, используя {STYLE_TITLES[p['style']]}.",
            "answer": mux_code(p["n"], p["style"], p["width"])}


@template(id="ch04_decoder_code", chapter=4, topic="Мультиплексоры и дешифраторы", qtype="code",
          title="Дешифратор n:2^n", text="Реализуйте дешифратор {n}:{2^n} с активным {высоким|низким} уровнем ({стиль})",
          space={"n": [2, 3, 4], "active": ["high", "low"], "style": ["when", "select"]}, source="book_ex")
def _decoder_code(p, rng):
    m = 1 << p["n"]
    return {"question": f"Реализуйте VHDL-модель дешифратора {p['n']}:{m} (вход D_IN, выход F_OUT) с выходами, "
                        f"активными на {'высоком' if p['active'] == 'high' else 'низком'} уровне, используя "
                        f"{STYLE_TITLES[p['style']]}.",
            "answer": decoder_code(p["n"], p["active"], p["style"])}


STMT_KINDS = {
    "csa": ("F <= A and B;", "оператор параллельного присваивания сигнала"),
    "when": ("F <= A when (S = '1') else B;", "оператор условного присваивания сигнала"),
    "select": ("with S select\n    F <= A when '1',\n         B when others;", "оператор выборочного присваивания сигнала"),
    "process": ("p1: process (A, B)\nbegin\n    F <= A or B;\nend process p1;", "оператор process"),
}


@template(id="ch04_stmt_kind", chapter=4, topic="Параллельные операторы", qtype="single",
          title="Вид параллельного оператора", text="К какому виду параллельных операторов относится фрагмент? {фрагмент}",
          space={"kind": list(STMT_KINDS), "seed": list(range(5))}, source="book_based")
def _stmt_kind(p, rng):
    code, ans = STMT_KINDS[p["kind"]]
    names = rng.choice([("A", "B", "S", "F"), ("x", "y", "sel", "z"), ("D0", "D1", "C", "Q"), ("a_in", "b_in", "mode", "res"), ("P", "R", "EN", "OUT1")])
    for old, new in zip(("A", "B", "S", "F"), names):
        code = code.replace(old if old != "S" else "S ", (new if old != "S" else new + " "))
    return {"question": "К какому виду параллельных операторов относится приведенный фрагмент?", "code": code,
            "correct": ans, "distractors": [v[1] for k, v in STMT_KINDS.items() if k != p["kind"]]}


SEQ_PAIRS = [("when … else", "if"), ("with … select", "case")]


@template(id="ch05_seq_analog", chapter=5, topic="Последовательные операторы", qtype="single",
          title="Параллельные и последовательные аналоги",
          text="Какой оператор является {последовательным|параллельным} аналогом {оператора}?",
          space={"i": [0, 1], "dir": ["to_seq", "to_conc"]}, source="book_based")
def _seq_analog(p, rng):
    conc, seq = SEQ_PAIRS[p["i"]]
    if p["dir"] == "to_seq":
        return {"question": f"Какой оператор является последовательным аналогом параллельного оператора {conc}?",
                "correct": seq, "distractors": [s for c, s in SEQ_PAIRS if s != seq] + ["loop", "generate"]}
    return {"question": f"Какой параллельный оператор является аналогом последовательного оператора {seq}?",
            "correct": conc, "distractors": [c for c, s in SEQ_PAIRS if c != conc] + ["process", "port map"]}


@template(id="ch05_sens_list", chapter=5, topic="Оператор process", qtype="single",
          title="Список чувствительности комбинационного процесса",
          text="Какой список чувствительности правильный для процесса? {process(?) …}",
          space={"n": [3, 4], "style": ["if", "case"], "f": list(range(200))}, source="book_based", difficulty=2)
def _sens_list(p, rng):
    n = p["n"]
    pool = [t for (nn, t) in FUNCS if nn == n]
    tt = pool[p["f"] % len(pool)]
    code = func_code(tt, n, p["style"], name="my_ex")
    arch = code.split("\n\narchitecture", 1)[1]
    arch = "architecture" + arch
    if p["style"] == "case":
        correct = "(ins)"
        reads = ["ins"]
    else:
        terms = minimize(minterms(tt, n), n)
        used = sorted({VARS[k] for t in terms for k, b in enumerate(t) if b != "-"})
        reads = used
        correct = f"({', '.join(used)})"
    arch = arch.replace(f"process({', '.join(VARS[:n])})", "process( ? )").replace("process(ins)", "process( ? )")
    d = [f"({', '.join(reads + ['F'])})", "(CLK)"]
    if len(reads) > 1:
        d.append(f"({', '.join(reads[:-1])})")
    if p["style"] == "case":
        d.append(f"({', '.join(VARS[:n])})")
    else:
        d.append(f"({', '.join(reads)}, CLK)")
    return {"question": "Какой список чувствительности следует указать в процессе, чтобы он корректно описывал "
                        "комбинационную логику (без лишних сигналов)?",
            "code": arch, "correct": correct, "distractors": d, "options_code": True,
            "explanation": "В список включают все сигналы, которые процесс читает; выходы и не используемые "
                           "сигналы не включают."}


@template(id="ch05_last_assign", chapter=5, topic="Оператор process", qtype="single",
          title="Несколько присваиваний сигналу в процессе",
          text="Какое значение получит F после выполнения процесса при A = {a}, B = {b}? {несколько присваиваний F}",
          space={"seed": list(range(500)), "ab": [0, 1, 2, 3]}, source="author", difficulty=2)
def _last_assign(p, rng):
    a, b = p["ab"] >> 1, p["ab"] & 1
    env = {"A": a, "B": b}
    stmts = [("F <= '0';", lambda F: 0)]
    lines = ["F <= '0';"]
    f = 0
    for _ in range(rng.randint(2, 3)):
        kind = rng.choice(["if", "plain", "ifelse"])
        sig, lv = rng.choice("AB"), rng.choice("01")
        expr = rng.choice(["A", "B", "not A", "not B", "A and B", "A or B", "A xor B", "'1'", "'0'"])
        val = {"A": a, "B": b, "not A": 1 - a, "not B": 1 - b, "A and B": a & b, "A or B": a | b,
               "A xor B": a ^ b, "'1'": 1, "'0'": 0}[expr]
        if kind == "plain":
            lines.append(f"F <= {expr};")
            f = val
        elif kind == "if":
            lines.append(f"if ({sig} = '{lv}') then\n    F <= {expr};\nend if;")
            if str(env[sig]) == lv:
                f = val
        else:
            e2 = rng.choice(["'1'", "'0'", "not A", "B"])
            v2 = {"'1'": 1, "'0'": 0, "not A": 1 - a, "B": b}[e2]
            lines.append(f"if ({sig} = '{lv}') then\n    F <= {expr};\nelse\n    F <= {e2};\nend if;")
            f = val if str(env[sig]) == lv else v2
    body = "\n".join("        " + l.replace("\n", "\n        ") for l in lines)
    code = f"proc: process (A, B)\n    begin\n{body}\n    end process proc;"
    return {"question": f"Какое значение будет присвоено сигналу F после выполнения процесса при A = '{a}', B = '{b}'?",
            "code": code, "correct": f"'{f}'", "distractors": [f"'{1 - f}'"], "n_options": 2, "options_code": True,
            "explanation": "Присваивания сигналу внутри процесса планируются; после завершения процесса "
                           "действует последнее выполненное присваивание."}
