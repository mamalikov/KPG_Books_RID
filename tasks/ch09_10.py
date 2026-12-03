"""Главы 9–10: структурное моделирование, регистры и RTL."""
import random

from core.registry import template
from core.vhdl import LIB, VARS, entity, minimize, minterms, func_notation, to_bits
from tasks.common import WORDS, near_ints, q
from tasks.ch04_05 import FUNCS

# ============================================================ Глава 9
PORT_POOL = ["A", "B", "C", "D", "EN", "SEL", "CLK", "RST", "DIN", "DOUT", "F", "Q", "LD", "CS", "WE"]
SIG_POOL = ["s_a", "s_b", "x1", "x2", "x3", "bus_en", "clk_sys", "data_q", "sel_i", "res_o", "w1", "w2", "t_in", "p1_out"]


def _component(rng):
    k = rng.randint(3, 5)
    ports = rng.sample(PORT_POOL, k)
    n_out = 1 if k < 5 else 2
    modes = ["in"] * (k - n_out) + ["out"] * n_out
    sigs = rng.sample(SIG_POOL, k)
    name = rng.choice(["big_blk", "unit_x", "ctrl_a", "my_comp", "alu_lite", "sub_mod"])
    decl = (f"component {name}\n    port ( " +
            ";\n           ".join(f"{p:<4} : {m:<3} std_logic" for p, m in zip(ports, modes)) +
            ");\nend component;")
    return name, ports, modes, sigs, decl


@template(id="ch09_positional", chapter=9, topic="Отображение портов", qtype="single",
          title="Неявное (позиционное) отображение портов",
          text="u1: {comp} port map ({сигналы}); К какому порту подключен сигнал {s} / какой сигнал подключен к порту {P}?",
          space={"seed": list(range(600)), "ask": ["sig2port", "port2sig"]}, source="book_based", difficulty=2)
def _positional(p, rng):
    name, ports, modes, sigs, decl = _component(rng)
    inst = f"u1: {name} port map ({', '.join(sigs)});"
    i = rng.randrange(len(ports))
    if p["ask"] == "sig2port":
        return {"question": f"К какому порту компонента подключен сигнал {sigs[i]}?",
                "code": decl + "\n...\n" + inst, "correct": ports[i],
                "distractors": [x for x in ports if x != ports[i]], "options_code": True,
                "explanation": "При неявном отображении соответствие определяется порядком портов в объявлении компонента."}
    return {"question": f"Какой сигнал подключен к порту {ports[i]} экземпляра u1?",
            "code": decl + "\n...\n" + inst, "correct": sigs[i],
            "distractors": [x for x in sigs if x != sigs[i]], "options_code": True}


@template(id="ch09_pos_to_named", chapter=9, topic="Отображение портов", qtype="single",
          title="Преобразование отображения в прямое",
          text="Какая запись с прямым отображением эквивалентна u1: {comp} port map ({сигналы})?",
          space={"seed": list(range(500))}, source="book_based", difficulty=2)
def _pos_to_named(p, rng):
    name, ports, modes, sigs, decl = _component(rng)
    fmt = lambda pairs: f"u1: {name} port map (" + ", ".join(f"{a} => {b}" for a, b in pairs) + ");"
    pairs = list(zip(ports, sigs))
    shuffled = pairs[:]
    rng.shuffle(shuffled)
    correct = fmt(shuffled)
    d = []
    for _ in range(10):
        s2 = sigs[:]
        i, j = rng.sample(range(len(s2)), 2)
        s2[i], s2[j] = s2[j], s2[i]
        x = list(zip(ports, s2))
        rng.shuffle(x)
        d.append(fmt(x))
    d.append(fmt([(b, a) for a, b in shuffled]))
    return {"question": "Какая запись с прямым (именованным) отображением эквивалентна приведенному экземпляру?",
            "code": decl + "\n...\n" + f"u1: {name} port map ({', '.join(sigs)});",
            "correct": correct, "distractors": d, "options_code": True,
            "explanation": "При прямом отображении слева от => указывается порт компонента, порядок пар не важен."}


STEPS = ["создание объявления сущности верхнего уровня", "объявление используемых компонентов",
         "объявление внутренних сигналов", "создание экземпляров компонентов и отображение портов"]


@template(id="ch09_steps", chapter=9, topic="Компоненты", qtype="single",
          title="Порядок шагов структурного моделирования", text="Какой шаг выполняется {после|перед} шагом «{шаг}»?",
          space={"i": [0, 1, 2, 3], "dir": ["after", "before"]},
          filter=lambda p: (p["dir"] == "after" and p["i"] < 3) or (p["dir"] == "before" and p["i"] > 0),
          source="book_based")
def _steps(p, rng):
    i = p["i"]
    ans = STEPS[i + 1] if p["dir"] == "after" else STEPS[i - 1]
    rel = "выполняется непосредственно после шага" if p["dir"] == "after" else "предшествует шагу"
    return {"question": f"В процессе структурного моделирования какой шаг {rel} «{STEPS[i]}»?",
            "correct": ans, "distractors": [s for s in STEPS if s not in (ans, STEPS[i])] + ["синтез схемы"]}


C_VHDL = [("описание интерфейса функции", "сущность (entity)"), ("описание того, что делает функция", "архитектура"),
          ("прототип функции для основной программы", "объявление компонента"),
          ("вызов функции из основной программы", "создание экземпляра компонента (port map)")]


@template(id="ch09_c_analogy", chapter=9, topic="Компоненты", qtype="single",
          title="Аналогия C и VHDL", text="Чему в VHDL соответствует {элемент C} / чему в C соответствует {элемент VHDL}?",
          space={"i": [0, 1, 2, 3], "dir": ["c2v", "v2c"]}, source="book_based")
def _c_analogy(p, rng):
    c, v = C_VHDL[p["i"]]
    if p["dir"] == "c2v":
        return {"question": f"Что в VHDL соответствует понятию языка C «{c}»?", "correct": v,
                "distractors": [x[1] for x in C_VHDL if x[1] != v]}
    return {"question": f"Какому понятию языка C соответствует «{v}» в VHDL?", "correct": c,
            "distractors": [x[0] for x in C_VHDL if x[0] != c]}


@template(id="ch09_generic", chapter=9, topic="Generic", qtype="single",
          title="Параметр generic и разрядность порта",
          text="gen_parity_check generic map ({N}) – какой диапазон/разрядность у порта X экземпляра?",
          space={"n": list(range(2, 33)), "ask": ["bits", "range"]}, source="book_based")
def _generic(p, rng):
    n = p["n"]
    code = ("component gen_parity_check is\n    generic ( N : positive );\n"
            "    port    ( X : in  std_logic_vector(N-1 downto 0);\n              Y : out std_logic );\n"
            f"end component;\n...\ncp1: gen_parity_check generic map ({n}) port map (input, output);")
    if p["ask"] == "bits":
        return {"question": "Сколько разрядов имеет порт X созданного экземпляра cp1?", "code": code,
                "correct": str(n), "distractors": [str(n - 1), str(n + 1), str(2 * n)]}
    return {"question": "Какой диапазон индексов будет у порта X экземпляра cp1?", "code": code,
            "correct": f"{n - 1} downto 0", "distractors": [f"{n} downto 0", f"{n} downto 1", f"0 to {n}"],
            "options_code": True}


@template(id="ch09_parity", chapter=9, topic="Generic", qtype="single",
          title="Работа модуля gen_parity_check",
          text="Что выдаст модуль проверки четности (XOR всех битов в цикле) для X = {вектор}?",
          space={"w": [4, 6, 8], "v": list(range(256))}, filter=lambda p: p["v"] < (1 << p["w"]),
          source="book_based", difficulty=2)
def _parity(p, rng):
    s = to_bits(p["v"], p["w"])
    ones = s.count("1")
    y = ones % 2
    code = ("process(x)\n    variable temp : std_logic;\nbegin\n    temp := '0';\n"
            "    for i in x'range loop\n        temp := temp xor x(i);\n    end loop;\n    y <= temp;\nend process;")
    return {"question": f"Какое значение получит y при x = \"{s}\"?", "code": code,
            "correct": f"'{y}'", "distractors": [f"'{1 - y}'"], "n_options": 2, "options_code": True,
            "explanation": f"В векторе {ones} единиц(ы); XOR всех битов равен '1' при нечетном числе единиц."}


def struct_code(tt, n, name="my_struct"):
    """Структурная модель ДНФ на компонентах big_not, big_and, big_or (двухвходовых)."""
    vs = list(VARS[:n])
    terms = minimize(minterms(tt, n), n)
    insts, sigs = [], []
    nots = sorted({vs[k] for t in terms for k, b in enumerate(t) if b == "0"})
    for v in nots:
        sigs.append(f"n{v}")
        insts.append(f"    inv_{v}: big_not port map (in1 => {v}, out1 => n{v});")
    lit = lambda k, b: vs[k] if b == "1" else f"n{vs[k]}"
    term_out = []
    ac = 0
    for ti, t in enumerate(terms):
        ls = [lit(k, b) for k, b in enumerate(t) if b != "-"]
        cur = ls[0]
        for l in ls[1:]:
            ac += 1
            o = f"and{ac}_out"
            sigs.append(o)
            insts.append(f"    a{ac}: big_and port map (in1 => {cur}, in2 => {l}, out1 => {o});")
            cur = o
        term_out.append(cur)
    oc = 0
    cur = term_out[0]
    for i, t in enumerate(term_out[1:]):
        oc += 1
        last = i == len(term_out) - 2
        o = "F" if last else f"or{oc}_out"
        if not last:
            sigs.append(o)
        insts.append(f"    o{oc}: big_or port map (in1 => {cur}, in2 => {t}, out1 => {o});")
        cur = o
    if len(term_out) == 1:
        insts.append(f"    F <= {cur};")
    ent = entity(name, [(vs, "in", "std_logic"), (["F"], "out", "std_logic")])
    comps = ("    component big_and is\n        port ( in1, in2 : in  std_logic;\n               out1     : out std_logic);\n    end component;\n"
             "    component big_or is\n        port ( in1, in2 : in  std_logic;\n               out1     : out std_logic);\n    end component;\n"
             "    component big_not is\n        port ( in1  : in  std_logic;\n               out1 : out std_logic);\n    end component;\n")
    sig_decl = f"    signal {', '.join(sigs)} : std_logic;\n" if sigs else ""
    return (f"{LIB}\n\n{ent}\n\narchitecture structural of {name} is\n{comps}{sig_decl}begin\n" +
            "\n".join(insts) + "\nend structural;"), len([i for i in insts if " port map " in i]), sigs


STRUCT_FUNCS = [i for i, (n, t) in enumerate(FUNCS) if n == 3 and len(minimize(minterms(t, 3), 3)) >= 2
                and all(b for b in minimize(minterms(t, 3), 3))]


@template(id="ch09_struct_code", chapter=9, topic="Компоненты", qtype="code",
          title="Структурная модель логической функции",
          text="Разработайте структурную модель функции {F} на компонентах big_and, big_or, big_not",
          space={"f": STRUCT_FUNCS, "form": ["sigma", "sop"]}, source="book_ex", difficulty=3)
def _struct_code(p, rng):
    n, tt = FUNCS[p["f"]]
    code, ninst, sigs = struct_code(tt, n)
    return {"question": f"Разработайте структурную VHDL-модель функции {func_notation(tt, n, p['form'])}, используя "
                        "компоненты двухвходовых элементов big_and, big_or (порты in1, in2, out1) и инвертора big_not "
                        "(порты in1, out1). Их сущности считаются уже описанными.",
            "answer": code,
            "explanation": f"Эталон использует {ninst} экземпляров компонентов и {len(sigs)} внутренних сигналов."}


@template(id="ch09_struct_count", chapter=9, topic="Компоненты", qtype="single",
          title="Анализ структурной модели", text="Сколько {экземпляров компонентов | внутренних сигналов} в структурной модели?",
          space={"f": STRUCT_FUNCS, "ask": ["inst", "sigs"]}, source="author")
def _struct_count(p, rng):
    n, tt = FUNCS[p["f"]]
    code, ninst, sigs = struct_code(tt, n)
    ans = ninst if p["ask"] == "inst" else len(sigs)
    what = "экземпляров компонентов создано" if p["ask"] == "inst" else "внутренних (промежуточных) сигналов объявлено"
    return {"question": f"Сколько {what} в приведенной структурной модели?", "code": code,
            "correct": str(ans), "distractors": near_ints(ans, rng, lo=0)}


def comparator_code(n):
    ent = entity(f"cmp{n}", [(["A_IN", "B_IN"], "in", f"std_logic_vector({n - 1} downto 0)"), (["EQ_OUT"], "out", "std_logic")])
    insts = [f"    x{i}: big_xnor port map (A => A_IN({i}), B => B_IN({i}), F => p_out({i}));" for i in range(n - 1, -1, -1)]
    return (f"{LIB}\n\n{ent}\n\narchitecture structural of cmp{n} is\n"
            f"    component big_xnor is\n        port ( A, B : in  std_logic;\n               F    : out std_logic);\n    end component;\n"
            f"    component big_and{n} is\n        port ( X : in  std_logic_vector({n - 1} downto 0);\n               F : out std_logic);\n    end component;\n"
            f"    signal p_out : std_logic_vector({n - 1} downto 0);\nbegin\n" + "\n".join(insts) +
            f"\n    a1: big_and{n} port map (X => p_out, F => EQ_OUT);\nend structural;")


@template(id="ch09_comparator_code", chapter=9, topic="Компоненты", qtype="code",
          title="Структурный компаратор на равенство",
          text="Разработайте структурную модель {N}-битного компаратора на равенство (XNOR + AND{N})",
          space={"n": list(range(2, 9))}, source="book_based", difficulty=2)
def _cmp_code(p, rng):
    n = p["n"]
    return {"question": f"Разработайте структурную модель {n}-битного компаратора на равенство (входы A_IN, B_IN, "
                        f"выход EQ_OUT), используя компоненты big_xnor (порты A, B, F) и big_and{n} (вход X – вектор "
                        f"из {n} бит, выход F), по аналогии с примером 22.",
            "answer": comparator_code(n)}


# ============================================================ Глава 10
def _hex(v, w=8):
    return f"\"{to_bits(v, w)}\""


@template(id="ch10_reg_trace", chapter=10, topic="Регистры", qtype="single",
          title="Работа регистра с загрузкой",
          text="Регистр с синхронной загрузкой LD{ и асинхронным сбросом CLR}. Каким будет REG_OUT после последнего фронта?",
          space={"seed": list(range(500)), "clr": [False, True], "ld": ["high", "low"]}, source="book_based", difficulty=2)
def _reg_trace(p, rng):
    w = 4
    act = "1" if p["ld"] == "high" else "0"
    n = rng.randint(4, 6)
    val = rng.randrange(16)
    rows, outs = [], []
    first_loaded = None
    for i in range(n):
        din = rng.randrange(16)
        ld = rng.choice("01")
        clr = "1" if (p["clr"] and rng.random() < 0.2) else "0"
        if clr == "1":
            val = 0
        elif ld == act:
            val = din
            first_loaded = din if first_loaded is None else first_loaded
        rows.append((din, ld, clr))
    last_din = rows[-1][0]
    init = rows and 0
    lines = []
    for i, (d, l, c) in enumerate(rows):
        lines.append(f" {i + 1} | {to_bits(d, w)} | {l}" + (f" | {c}" if p["clr"] else ""))
    head = " # | REG_IN | LD" + (" | CLR" if p["clr"] else "")
    lvl = "'1'" if act == "1" else "'0'"
    reset_part = ("    reg: process(CLK, CLR)\n    begin\n        if (CLR = '1') then\n            REG_OUT <= (others => '0');\n"
                  "        elsif (rising_edge(CLK)) then\n") if p["clr"] else "    reg: process(CLK)\n    begin\n        if (rising_edge(CLK)) then\n"
    code = (reset_part + f"            if (LD = {lvl}) then\n                REG_OUT <= REG_IN;\n            end if;\n"
            "        end if;\n    end process reg;")
    d = {to_bits(x, w) for x in (last_din, first_loaded or 0, 0, rows[0][0])} - {to_bits(val, w)}
    return {"question": f"Начальное значение REG_OUT = \"0000\". Перед каждым передним фронтом CLK на входы подаются "
                        f"значения из таблицы (CLR – асинхронный, действует в течение такта). Каким будет REG_OUT "
                        f"после последнего фронта?\n{head}\n" + "\n".join(lines),
            "code": code, "correct": q(to_bits(val, w)), "distractors": [q(x) for x in d] +
            [q(to_bits(rng.randrange(16), w))], "options_code": True}


@template(id="ch10_two_reg", chapter=10, topic="RTL", qtype="single",
          title="Схема из двух регистров и мультиплексора (пример 24)",
          text="Определите REG_A и REG_B после последовательности тактов {SEL, LDA, LDB, D1_IN, D2_IN}",
          space={"seed": list(range(600))}, source="book_based", difficulty=3)
def _two_reg(p, rng):
    w = 4
    a = b = 0
    n = rng.randint(3, 5)
    rows = []
    for _ in range(n):
        d1, d2 = rng.randrange(16), rng.randrange(16)
        sel, lda, ldb = rng.choice("01"), rng.choice("01"), rng.choice("01")
        mux = d1 if sel == "1" else d2
        if lda == "1":
            a = mux
        if ldb == "1":
            b = mux
        rows.append((d1, d2, sel, lda, ldb))
    fmt = lambda x, y: f"REG_A = \"{to_bits(x, w)}\", REG_B = \"{to_bits(y, w)}\""
    correct = fmt(a, b)
    a2 = b2 = 0
    for d1, d2, sel, lda, ldb in rows:
        mux = d2 if sel == "1" else d1
        if lda == "1":
            a2 = mux
        if ldb == "1":
            b2 = mux
    d = {fmt(b, a), fmt(a2, b2), fmt(a, rows[-1][0]), fmt(rows[-1][1], b)} - {correct}
    table = " # | D1_IN | D2_IN | SEL | LDA | LDB\n" + "\n".join(
        f" {i + 1} | {to_bits(r[0], w)}  | {to_bits(r[1], w)}  |  {r[2]}  |  {r[3]}  |  {r[4]}" for i, r in enumerate(rows))
    code = ("ra: process(CLK) begin\n    if (rising_edge(CLK)) then\n        if (LDA = '1') then REG_A <= s_mux_result; end if;\n"
            "    end if;\nend process;\nrb: process(CLK) begin\n    if (rising_edge(CLK)) then\n"
            "        if (LDB = '1') then REG_B <= s_mux_result; end if;\n    end if;\nend process;\n"
            "with SEL select\n    s_mux_result <= D1_IN when '1',\n                    D2_IN when '0',\n"
            "                    (others => '0') when others;")
    return {"question": "Схема примера 24 (4-разрядные регистры). Начальные значения регистров \"0000\". Перед каждым "
                        f"передним фронтом CLK действуют значения из таблицы. Каковы значения регистров после "
                        f"последнего фронта?\n{table}", "code": code, "correct": correct, "distractors": sorted(d) +
            [fmt(rng.randrange(16), rng.randrange(16))]}


SENS_CASES = [
    ("регистр с синхронной загрузкой LD", ["CLK"], ["LD", "REG_IN"]),
    ("регистр с синхронной загрузкой LD и асинхронным сбросом CLR", ["CLK", "CLR"], ["LD", "REG_IN"]),
    ("регистр с синхронным сбросом RST и загрузкой LD", ["CLK"], ["RST", "LD", "REG_IN"]),
    ("счетчик с асинхронным сбросом RESET и синхронной загрузкой LD", ["CLK", "RESET"], ["LD", "UP", "DIN"]),
    ("D-триггер с асинхронной установкой S и асинхронным сбросом R", ["CLK", "S", "R"], ["D"]),
    ("регистр с синхронным разрешением CE и асинхронной предустановкой PRE", ["CLK", "PRE"], ["CE", "D_IN"]),
]


@template(id="ch10_sens", chapter=10, topic="Регистры", qtype="single",
          title="Список чувствительности синхронного процесса",
          text="Какой список чувствительности нужен процессу «{схема}»?",
          space={"i": list(range(len(SENS_CASES))), "seed": list(range(4))}, source="book_based")
def _sens(p, rng):
    what, need, sync = SENS_CASES[p["i"]]
    fmt = lambda xs: "(" + ", ".join(xs) + ")"
    correct = fmt(need)
    d = [fmt(need + sync), fmt(sync), fmt(["CLK"] + sync[:1]) if len(need) > 1 else fmt(need + sync[:1])]
    if len(need) > 1:
        d.append(fmt(need[:1]))
    return {"question": f"Какой список чувствительности должен иметь процесс, описывающий {what}?",
            "correct": correct, "distractors": d, "options_code": True,
            "explanation": "В список включают тактовый сигнал и асинхронные входы; синхронные сигналы не включают."}


def reg_code(w, ld, rst, rst_lvl):
    ports = [(["REG_IN"], "in", f"std_logic_vector({w - 1} downto 0)"),
             (["LD", "CLK"] + (["RST"] if rst != "none" else []), "in", "std_logic"),
             (["REG_OUT"], "out", f"std_logic_vector({w - 1} downto 0)")]
    ent = entity(f"reg{w}", ports)
    l = "'1'" if ld == "high" else "'0'"
    r = "'1'" if rst_lvl == "high" else "'0'"
    load = f"if (LD = {l}) then\n                REG_OUT <= REG_IN;\n            end if;"
    if rst == "async":
        body = (f"    reg: process(CLK, RST)\n    begin\n        if (RST = {r}) then\n            REG_OUT <= (others => '0');\n"
                f"        elsif (rising_edge(CLK)) then\n            {load}\n        end if;\n    end process reg;")
    elif rst == "sync":
        body = (f"    reg: process(CLK)\n    begin\n        if (rising_edge(CLK)) then\n            if (RST = {r}) then\n"
                f"                REG_OUT <= (others => '0');\n            elsif (LD = {l}) then\n"
                f"                REG_OUT <= REG_IN;\n            end if;\n        end if;\n    end process reg;")
    else:
        body = (f"    reg: process(CLK)\n    begin\n        if (rising_edge(CLK)) then\n            {load}\n"
                f"        end if;\n    end process reg;")
    return f"{LIB}\n\n{ent}\n\narchitecture behav of reg{w} is\nbegin\n{body}\nend behav;"


@template(id="ch10_reg_code", chapter=10, topic="Регистры", qtype="code",
          title="Написать модель регистра", text="Разработайте {W}-разрядный регистр с загрузкой LD ({уровень}) и {без сброса|синхр.|асинхр.} сбросом",
          space={"w": [4, 8, 16, 32], "ld": ["high", "low"], "rst": ["none", "sync", "async"], "lvl": ["high", "low"]},
          filter=lambda p: not (p["rst"] == "none" and p["lvl"] == "low"), source="book_ex", difficulty=2)
def _reg_code(p, rng):
    rst = {"none": "без сброса", "sync": "с синхронным сбросом RST", "async": "с асинхронным сбросом RST"}[p["rst"]]
    lvl = "" if p["rst"] == "none" else f" (активный уровень сброса – {'высокий' if p['lvl'] == 'high' else 'низкий'})"
    return {"question": f"С помощью поведенческого моделирования разработайте {p['w']}-разрядный регистр {rst}{lvl} и "
                        f"синхронной загрузкой LD с активным {'высоким' if p['ld'] == 'high' else 'низким'} уровнем, "
                        f"загружаемый по переднему фронту CLK.",
            "answer": reg_code(p["w"], p["ld"], p["rst"], p["lvl"])}


def rtl_code(w, topology):
    v = f"std_logic_vector({w - 1} downto 0)"
    if topology == "parallel":
        ent = entity("ckt_rtl", [(["D1_IN", "D2_IN"], "in", v), (["CLK", "SEL", "LDA", "LDB"], "in", "std_logic"),
                                 (["REG_A", "REG_B"], "out", v)])
        body = ("    signal s_mux_result : " + v + ";\nbegin\n"
                "    ra: process(CLK)\n    begin\n        if (rising_edge(CLK)) then\n            if (LDA = '1') then\n"
                "                REG_A <= s_mux_result;\n            end if;\n        end if;\n    end process ra;\n\n"
                "    rb: process(CLK)\n    begin\n        if (rising_edge(CLK)) then\n            if (LDB = '1') then\n"
                "                REG_B <= s_mux_result;\n            end if;\n        end if;\n    end process rb;\n\n"
                "    with SEL select\n        s_mux_result <= D1_IN when '1',\n                        D2_IN when '0',\n"
                "                        (others => '0') when others;")
    else:
        ent = entity("ckt_rtl", [(["D1_IN", "D2_IN"], "in", v), (["CLK", "SEL", "LDA", "LDB"], "in", "std_logic"),
                                 (["RA", "RB"], "out", v)])
        body = (f"    signal s_mux_result, s_ra, s_rb : {v};\nbegin\n"
                "    ra: process(CLK)\n    begin\n        if (rising_edge(CLK)) then\n            if (LDA = '1') then\n"
                "                s_ra <= s_mux_result;\n            end if;\n        end if;\n    end process ra;\n\n"
                "    rb: process(CLK)\n    begin\n        if (rising_edge(CLK)) then\n            if (LDB = '1') then\n"
                "                s_rb <= s_ra;\n            end if;\n        end if;\n    end process rb;\n\n"
                "    with SEL select\n        s_mux_result <= D1_IN when '1',\n                        D2_IN when '0',\n"
                "                        (others => '0') when others;\n\n    RA <= s_ra;\n    RB <= s_rb;")
    return f"{LIB}\n\n{ent}\n\narchitecture rtl_behavioral of ckt_rtl is\n{body}\nend rtl_behavioral;"


@template(id="ch10_rtl_code", chapter=10, topic="RTL", qtype="code",
          title="RTL-схема: регистры и мультиплексор",
          text="Разработайте RTL-модель: {W}-разрядные регистры A и B, мультиплексор 2:1, {параллельно | цепочкой A→B}",
          space={"w": [4, 8, 16], "topology": ["parallel", "chain"]}, source="book_based", difficulty=3)
def _rtl_code(p, rng):
    if p["topology"] == "parallel":
        desc = ("выход мультиплексора 2:1 (D1_IN при SEL = '1', D2_IN при SEL = '0') подключен к входам обоих "
                "регистров REG_A и REG_B; регистры загружаются сигналами LDA и LDB")
    else:
        desc = ("выход мультиплексора 2:1 (D1_IN при SEL = '1', D2_IN при SEL = '0') подключен ко входу регистра A, "
                "выход регистра A – ко входу регистра B; регистры загружаются сигналами LDA и LDB, их выходы "
                "выведены на порты RA и RB")
    return {"question": f"С помощью поведенческого моделирования разработайте схему с {p['w']}-разрядными регистрами: "
                        f"{desc}. Загрузка – по переднему фронту CLK, управляющие сигналы активны на высоком уровне. "
                        f"Используйте отдельный процесс для каждого регистра.",
            "answer": rtl_code(p["w"], p["topology"])}
