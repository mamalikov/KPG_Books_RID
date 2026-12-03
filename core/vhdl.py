"""Вычислительные и кодогенерирующие функции для заданий по VHDL."""
import math

LIB = "library IEEE;\nuse IEEE.std_logic_1164.all;"
LIB_NUM = LIB + "\nuse IEEE.numeric_std.all;"


# ------------------------------------------------------------------ биты
def to_bits(v, w):
    return format(v & ((1 << w) - 1), f"0{w}b")


def signed_val(s):
    v = int(s, 2)
    return v - (1 << len(s)) if s[0] == "1" else v


def flip_bit(s, i):
    return s[:i] + ("1" if s[i] == "0" else "0") + s[i + 1:]


SHIFT_OPS = {
    "sll": "логический сдвиг влево",
    "srl": "логический сдвиг вправо",
    "sla": "арифметический сдвиг влево",
    "sra": "арифметический сдвиг вправо",
    "rol": "циклический сдвиг влево",
    "ror": "циклический сдвиг вправо",
}


def shift(s, op, n):
    w = len(s)
    if op == "sll":
        return s[n:] + "0" * n
    if op == "srl":
        return "0" * n + s[:w - n]
    if op == "sla":
        return s[n:] + s[-1] * n
    if op == "sra":
        return s[0] * n + s[:w - n]
    if op == "rol":
        n %= w
        return s[n:] + s[:n]
    if op == "ror":
        n %= w
        return s[w - n:] + s[:w - n]
    raise ValueError(op)


def vhdl_rem(x, y):
    r = abs(x) % abs(y)
    return r if x >= 0 else -r


def vhdl_mod(x, y):
    return x % y


BIT_OPS = {
    "and": lambda a, b: a & b, "or": lambda a, b: a | b, "xor": lambda a, b: a ^ b,
    "nand": lambda a, b: 1 - (a & b), "nor": lambda a, b: 1 - (a | b),
    "xnor": lambda a, b: 1 - (a ^ b),
}


def vec_op(a, b, op):
    f = BIT_OPS[op]
    return "".join(str(f(int(x), int(y))) for x, y in zip(a, b))


# ------------------------------------------------------- логические функции
VARS = "ABCD"


def var_bit(i, k, n):
    """Значение k-й переменной (0 = старшая, A) в наборе с номером i."""
    return (i >> (n - 1 - k)) & 1


def minterms(tt, n):
    return [i for i in range(1 << n) if (tt >> i) & 1]


def maxterms(tt, n):
    return [i for i in range(1 << n) if not (tt >> i) & 1]


def tt_from_minterms(ms):
    tt = 0
    for m in ms:
        tt |= 1 << m
    return tt


def tt_column(tt, n):
    """Столбец таблицы истинности F для наборов 0..2^n-1 как строка."""
    return "".join(str((tt >> i) & 1) for i in range(1 << n))


def _combine(a, b):
    diff = 0
    out = []
    for x, y in zip(a, b):
        if x != y:
            if x == "-" or y == "-":
                return None
            diff += 1
            out.append("-")
        else:
            out.append(x)
    return "".join(out) if diff == 1 else None


def _covers(term, m, n):
    bits = to_bits(m, n)
    return all(t == "-" or t == b for t, b in zip(term, bits))


def minimize(ms, n):
    """Метод Квайна–Мак-Класки + жадное покрытие. Возвращает список термов '01-'."""
    if not ms:
        return []
    if len(ms) == 1 << n:
        return ["-" * n]
    terms = {to_bits(m, n) for m in ms}
    primes = set()
    while terms:
        used, nxt = set(), set()
        tl = sorted(terms)
        for i in range(len(tl)):
            for j in range(i + 1, len(tl)):
                c = _combine(tl[i], tl[j])
                if c:
                    nxt.add(c)
                    used.update((tl[i], tl[j]))
        primes |= terms - used
        terms = nxt
    remaining = set(ms)
    chosen = []
    # существенные импликанты
    for m in sorted(ms):
        cov = [p for p in primes if _covers(p, m, n)]
        if len(cov) == 1 and cov[0] not in chosen:
            chosen.append(cov[0])
    for p in chosen:
        remaining -= {m for m in ms if _covers(p, m, n)}
    while remaining:
        best = max(sorted(primes), key=lambda p: (sum(_covers(p, m, n) for m in remaining), p.count("-")))
        chosen.append(best)
        remaining -= {m for m in ms if _covers(best, m, n)}
    return sorted(chosen, reverse=True)


def term_vhdl(term, vs):
    parts = [(v if b == "1" else f"not {v}") for b, v in zip(term, vs) if b != "-"]
    if not parts:
        return "'1'"
    return parts[0] if len(parts) == 1 else "(" + " and ".join(parts) + ")"


def term_cond(term, vs):
    parts = [f"{v} = '{b}'" for b, v in zip(term, vs) if b != "-"]
    return " and ".join(parts) if parts else "true"


def term_math(term, vs):
    parts = [(v if b == "1" else f"¬{v}") for b, v in zip(term, vs) if b != "-"]
    return "·".join(parts) if parts else "1"


def sop_vhdl(terms, vs):
    if not terms:
        return "'0'"
    return " or ".join(term_vhdl(t, vs) for t in terms)


def sop_math(terms, vs):
    if not terms:
        return "0"
    return " + ".join(term_math(t, vs) for t in terms)


def clause_math(m, vs):
    n = len(vs)
    lits = [(v if var_bit(m, k, n) == 0 else f"¬{v}") for k, v in enumerate(vs)]
    return "(" + " + ".join(lits) + ")"


def clause_vhdl(m, vs):
    n = len(vs)
    lits = [(v if var_bit(m, k, n) == 0 else f"not {v}") for k, v in enumerate(vs)]
    return "(" + " or ".join(lits) + ")"


def func_notation(tt, n, form, vs=None):
    vs = vs or VARS[:n]
    args = ", ".join(vs)
    if form == "sigma":
        return f"F({args}) = Σm({', '.join(map(str, minterms(tt, n)))})"
    if form == "pi":
        return f"F({args}) = ΠM({', '.join(map(str, maxterms(tt, n)))})"
    if form == "sop":
        return f"F({args}) = " + sop_math(minimize(minterms(tt, n), n), vs)
    if form == "pos":
        return f"F({args}) = " + "·".join(clause_math(m, vs) for m in maxterms(tt, n))
    raise ValueError(form)


def entity(name, ports):
    """ports: список (имена, режим, тип)."""
    w = max(len(", ".join(p[0])) for p in ports)
    lines = []
    for i, (names, mode, typ) in enumerate(ports):
        end = ");" if i == len(ports) - 1 else ";"
        lines.append(f"{', '.join(names):<{w}} : {mode:<3} {typ}{end}")
    body = ("\n" + " " * 11).join(lines)
    return f"entity {name} is\n    port ( {body}\nend {name};"


def func_code(tt, n, style, name="my_func", vs=None):
    """Эталонная реализация логической функции в заданном стиле."""
    vs = list(vs or VARS[:n])
    ms = minterms(tt, n)
    ent = entity(name, [(vs, "in", "std_logic"), (["F"], "out", "std_logic")])
    concat = " & ".join(vs)
    pats = " | ".join(f'"{to_bits(m, n)}"' for m in ms)
    terms = minimize(ms, n)
    decl = ""
    if style == "csa":
        body = f"    F <= {sop_vhdl(terms, vs)};"
    elif style == "pos":
        mx = maxterms(tt, n)
        expr = " and ".join(clause_vhdl(m, vs) for m in mx) if mx else "'1'"
        body = f"    F <= {expr};"
    elif style == "when":
        lines = [f"'1' when ({term_cond(t, vs)}) else" for t in terms]
        body = "    F <= " + ("\n" + " " * 9).join(lines + ["'0';"])
    elif style == "select":
        decl = f"    signal ins : std_logic_vector({n - 1} downto 0);\n"
        body = (f"    ins <= {concat};\n    with ins select\n"
                f"        F <= '1' when {pats},\n             '0' when others;")
    elif style == "if":
        cond_lines = []
        for i, t in enumerate(terms):
            kw = "if" if i == 0 else "elsif"
            cond_lines.append(f"        {kw} ({term_cond(t, vs)}) then\n            F <= '1';")
        body = (f"    func_proc: process({', '.join(vs)})\n    begin\n" + "\n".join(cond_lines) +
                "\n        else\n            F <= '0';\n        end if;\n    end process func_proc;")
    elif style == "case":
        decl = f"    signal ins : std_logic_vector({n - 1} downto 0);\n"
        body = (f"    ins <= {concat};\n    func_proc: process(ins)\n    begin\n        case ins is\n"
                f"            when {pats} => F <= '1';\n            when others => F <= '0';\n"
                f"        end case;\n    end process func_proc;")
    else:
        raise ValueError(style)
    return f"{LIB}\n\n{ent}\n\narchitecture {style}_arch of {name} is\n{decl}begin\n{body}\nend {style}_arch;"


STYLE_TITLES = {
    "csa": "оператор параллельного присваивания сигнала",
    "pos": "оператор параллельного присваивания (форма произведения сумм)",
    "when": "оператор условного присваивания when … else",
    "select": "оператор выборочного присваивания with … select",
    "if": "оператор process с оператором if",
    "case": "оператор process с оператором case",
}


# --------------------------------------------------------- выражения
def eval_expr(node, env):
    op = node[0]
    if op == "var":
        return env[node[1]]
    if op == "not":
        return 1 - eval_expr(node[1], env)
    return BIT_OPS[op](eval_expr(node[1], env), eval_expr(node[2], env))


def expr_str(node, top=True):
    op = node[0]
    if op == "var":
        return node[1]
    if op == "not":
        inner = expr_str(node[1], False)
        return f"not {inner}" if node[1][0] == "var" else f"not ({expr_str(node[1], True)})"
    s = f"{expr_str(node[1], False)} {op} {expr_str(node[2], False)}"
    return s if top else f"({s})"


def random_expr(rng, vs, depth=2, ops=("and", "or", "xor", "nand", "nor")):
    if depth == 0 or rng.random() < 0.2:
        leaf = ("var", rng.choice(vs))
        return ("not", leaf) if rng.random() < 0.35 else leaf
    return (rng.choice(ops), random_expr(rng, vs, depth - 1, ops), random_expr(rng, vs, depth - 1, ops))


def expr_tt(node, vs):
    n = len(vs)
    tt = 0
    for i in range(1 << n):
        env = {v: var_bit(i, k, n) for k, v in enumerate(vs)}
        if eval_expr(node, env):
            tt |= 1 << i
    return tt


# ----------------------------------------------------------- триггеры
def ff_code(kind="D", edge="rising", controls=(), enable=None, notq=False, name="my_ff",
            clk_style="func"):
    """controls: [(имя, 'set'|'reset', 'sync'|'async', 'high'|'low')] в порядке приоритета.
    enable: None или (имя, 'high'|'low') – синхронный вход разрешения."""
    data = "D" if kind == "D" else "T"
    ins = [data] + [c[0] for c in controls] + ([enable[0]] if enable else []) + ["CLK"]
    outs = ["Q"] + (["NOTQ"] if notq else [])
    ent = entity(name, [(ins, "in", "std_logic"), (outs, "out", "std_logic")])
    use_tmp = kind == "T" or notq
    tgt = "q_tmp" if use_tmp else "Q"
    lvl = {"high": "'1'", "low": "'0'"}
    val = {"set": "'1'", "reset": "'0'"}
    asyncs = [c for c in controls if c[2] == "async"]
    syncs = [c for c in controls if c[2] == "sync"]
    if clk_style == "func":
        edge_cond = f"{'rising' if edge == 'rising' else 'falling'}_edge(CLK)"
    else:
        edge_cond = f"CLK'event and CLK = '{1 if edge == 'rising' else 0}'"
    action = f"{tgt} <= D;" if kind == "D" else f"{tgt} <= T xor {tgt};"
    lines = []
    first = True
    for c in asyncs:
        kw = "if" if first else "elsif"
        lines.append(f"        {kw} ({c[0]} = {lvl[c[3]]}) then\n            {tgt} <= {val[c[1]]};")
        first = False
    kw = "if" if first else "elsif"
    lines.append(f"        {kw} ({edge_cond}) then")
    inner = []
    ind = "            "
    for i, c in enumerate(syncs):
        kw2 = "if" if i == 0 else "elsif"
        inner.append(f"{ind}{kw2} ({c[0]} = {lvl[c[3]]}) then\n{ind}    {tgt} <= {val[c[1]]};")
    if enable:
        cond = f"{enable[0]} = {lvl[enable[1]]}"
        if syncs:
            inner.append(f"{ind}elsif ({cond}) then\n{ind}    {action}")
            inner.append(f"{ind}end if;")
        else:
            inner.append(f"{ind}if ({cond}) then\n{ind}    {action}\n{ind}end if;")
    else:
        if syncs:
            inner.append(f"{ind}else\n{ind}    {action}\n{ind}end if;")
        else:
            inner.append(f"{ind}{action}")
    lines.append("\n".join(inner))
    lines.append("        end if;")
    sens = ", ".join(["CLK"] + [c[0] for c in asyncs])
    decl = "    signal q_tmp : std_logic;\n" if use_tmp else ""
    tail = ""
    if use_tmp:
        tail = "\n    Q <= q_tmp;" + ("\n    NOTQ <= not q_tmp;" if notq else "")
    return (f"{LIB}\n\n{ent}\n\narchitecture behav of {name} is\n{decl}begin\n"
            f"    ff_proc: process({sens})\n    begin\n" + "\n".join(lines) +
            f"\n    end process ff_proc;{tail}\nend behav;")


def ff_describe(kind, edge, controls, enable=None):
    parts = [f"{kind}-триггер, срабатывающий по {'переднему' if edge == 'rising' else 'заднему'} фронту CLK"]
    for name, what, sync, act in controls:
        parts.append(f"{'синхронный' if sync == 'sync' else 'асинхронный'} вход "
                     f"{'установки' if what == 'set' else 'сброса'} {name} с активным "
                     f"{'высоким' if act == 'high' else 'низким'} уровнем")
    if enable:
        parts.append(f"синхронный вход разрешения {enable[0]} (активный уровень – "
                     f"{'высокий' if enable[1] == 'high' else 'низкий'})")
    return "; ".join(parts)


# ------------------------------------------------------------ автоматы
def fsm_code(states, nxt, out, mealy=False, reset_state=0, reset_name="RESET",
             reset_level="1", name="my_fsm", y_codes=None, encoding_attr=None, in_name="X",
             out_name="Z"):
    """nxt[s][x] – номер следующего состояния; out[s] (Мур) или out[s][x] (Мили)."""
    ports = [([in_name, "CLK", reset_name], "in", "std_logic"), ([out_name], "out", "std_logic")]
    if y_codes:
        ports.append((["Y"], "out", f"std_logic_vector({len(y_codes[0]) - 1} downto 0)"))
    ent = entity(name, ports)
    st = ", ".join(states)
    decl = f"    type state_type is ({st});\n"
    if encoding_attr:
        decl += ("    attribute ENUM_ENCODING : STRING;\n"
                 f"    attribute ENUM_ENCODING of state_type : type is \"{' '.join(encoding_attr)}\";\n")
    decl += "    signal PS, NS : state_type;\n"
    sync = (f"    sync_proc: process(CLK, NS, {reset_name})\n    begin\n"
            f"        if ({reset_name} = '{reset_level}') then\n            PS <= {states[reset_state]};\n"
            f"        elsif (rising_edge(CLK)) then\n            PS <= NS;\n        end if;\n"
            f"    end process sync_proc;")
    cases = []
    for s, sname in enumerate(states):
        lines = [f"            when {sname} =>"]
        if mealy:
            o0, o1 = out[s][0], out[s][1]
            lines.append(f"                if ({in_name} = '0') then NS <= {states[nxt[s][0]]}; {out_name} <= '{o0}';")
            lines.append(f"                else NS <= {states[nxt[s][1]]}; {out_name} <= '{o1}';")
            lines.append("                end if;")
        else:
            lines.append(f"                {out_name} <= '{out[s]}';")
            lines.append(f"                if ({in_name} = '0') then NS <= {states[nxt[s][0]]};")
            lines.append(f"                else NS <= {states[nxt[s][1]]};")
            lines.append("                end if;")
        cases.append("\n".join(lines))
    cases.append(f"            when others =>\n                {out_name} <= '0'; NS <= {states[reset_state]};")
    comb = (f"    comb_proc: process(PS, {in_name})\n    begin\n        {out_name} <= '0';\n"
            f"        case PS is\n" + "\n".join(cases) + "\n        end case;\n    end process comb_proc;")
    ysel = ""
    if y_codes:
        w = len(y_codes[0])
        rows = [f'"{c}" when {states[i]},' for i, c in enumerate(y_codes)]
        rows.append(f'"{"0" * w}" when others;')
        ysel = "\n\n    with PS select\n        Y <= " + ("\n" + " " * 13).join(rows)
    return f"{LIB}\n\n{ent}\n\narchitecture fsm of {name} is\n{decl}begin\n{sync}\n\n{comb}{ysel}\nend fsm;"


def fsm_run(nxt, out, mealy, start, xs):
    s = start
    states, outs = [], []
    for x in xs:
        if mealy:
            outs.append(out[s][x])
        s = nxt[s][x]
        states.append(s)
        if not mealy:
            outs.append(out[s])
    return states, outs


def fsm_table(states, nxt, out, mealy, in_name="X", out_name="Z"):
    rows = []
    for s, sn in enumerate(states):
        if mealy:
            rows.append(f"{sn}: {in_name}='0' → {states[nxt[s][0]]}, {out_name}='{out[s][0]}'; "
                        f"{in_name}='1' → {states[nxt[s][1]]}, {out_name}='{out[s][1]}'")
        else:
            rows.append(f"{sn} ({out_name}='{out[s]}'): {in_name}='0' → {states[nxt[s][0]]}; "
                        f"{in_name}='1' → {states[nxt[s][1]]}")
    return "\n".join(rows)


def flipflops_needed(n_states, encoding):
    if encoding == "onehot":
        return n_states
    return max(1, math.ceil(math.log2(n_states)))


# ------------------------------------------------------------ 7-сегментный
SSEG = {  # формат ABCDEFG, активный низкий уровень (листинг 13.7)
    0: "0000001", 1: "1001111", 2: "0010010", 3: "0000110", 4: "1001100", 5: "0100100",
    6: "0100000", 7: "0001111", 8: "0000000", 9: "0000100", 10: "0001000", 11: "1100000",
    12: "0110001", 13: "1000010", 14: "0110000", 15: "0111000",
}
SSEG_SYM = "0123456789AbCdEF"


def invert(s):
    return "".join("1" if c == "0" else "0" for c in s)
