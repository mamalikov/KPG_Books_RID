"""Главы 11–13: объекты данных, циклы, стандартные цифровые схемы."""
from core.registry import template
from core.vhdl import LIB, LIB_NUM, entity, to_bits, signed_val, SSEG, SSEG_SYM, invert
from tasks.common import near_ints, bit_variants, q

# ============================================================ Глава 11
SV_STMTS = [
    ("v := a + {k};", "var", lambda e, k: ("v", e["a"] + k)),
    ("v := v * 2;", "var", lambda e, k: ("v", e["v"] * 2)),
    ("v := v + b;", "var", lambda e, k: ("v", e["v"] + e["b"])),
    ("b <= v;", "sig", lambda e, k: ("b", e["v"])),
    ("b <= a + {k};", "sig", lambda e, k: ("b", e["a"] + k)),
    ("a <= a + {k};", "sig", lambda e, k: ("a", e["a"] + k)),
    ("c <= b;", "sig", lambda e, k: ("c", e["b"])),
    ("c <= v + a;", "sig", lambda e, k: ("c", e["v"] + e["a"])),
    ("c <= a;", "sig", lambda e, k: ("c", e["a"])),
]


def _sv_run(prog, init, immediate_signals=False):
    old = dict(init)
    cur = dict(init)
    sched = {}
    for idx, k in prog:
        _, kind, f = SV_STMTS[idx]
        env = dict(old)
        env["v"] = cur["v"]
        if immediate_signals:
            env = dict(cur)
        name, val = f(env, k)
        if kind == "var":
            cur["v"] = val
        else:
            sched[name] = val
            if immediate_signals:
                cur[name] = val
    res = dict(old)
    res.update(sched)
    if immediate_signals:
        res = {x: cur[x] for x in ("a", "b", "c")}
    return res


@template(id="ch11_sig_var", chapter=11, topic="Сигналы и переменные", qtype="single",
          title="Сигналы и переменные в процессе",
          text="Каковы значения сигналов a, b, c после однократного выполнения процесса? {последовательность := и <=}",
          space={"seed": list(range(1500))}, source="book_based", difficulty=3)
def _sig_var(p, rng):
    for _ in range(50):
        n = rng.randint(3, 5)
        prog = [(rng.randrange(len(SV_STMTS)), rng.randint(1, 5)) for _ in range(n)]
        if not any(SV_STMTS[i][1] == "var" for i, _ in prog) or not any(SV_STMTS[i][1] == "sig" for i, _ in prog):
            continue
        init = {"a": rng.randint(0, 9), "b": rng.randint(0, 9), "c": rng.randint(0, 9), "v": 0}
        res = _sv_run(prog, init)
        wrong = _sv_run(prog, init, immediate_signals=True)
        if res != wrong:
            break
    lines = [SV_STMTS[i][0].format(k=k) for i, k in prog]
    code = ("signal a, b, c : integer;\n...\nproc: process (CLK)\n    variable v : integer := 0;\nbegin\n"
            "    if (rising_edge(CLK)) then\n" + "\n".join("        " + l for l in lines) +
            "\n    end if;\nend process proc;")
    fmt = lambda r: f"a = {r['a']}, b = {r['b']}, c = {r['c']}"
    correct = fmt(res)
    d = {fmt(wrong), fmt(init)}
    for _ in range(10):
        r = dict(res)
        key = rng.choice("abc")
        r[key] += rng.choice([-2, -1, 1, 2])
        d.add(fmt(r))
    d.discard(correct)
    return {"question": f"До фронта a = {init['a']}, b = {init['b']}, c = {init['c']}; процесс выполняется по "
                        f"переднему фронту CLK впервые (v = 0). Каковы значения сигналов после завершения процесса?",
            "code": code, "correct": correct, "distractors": sorted(d)[:6],
            "explanation": "Переменная v изменяется немедленно; сигналы внутри процесса читаются со старыми "
                           "значениями, а новые значения (последнее присваивание) появляются после завершения процесса."}


@template(id="ch11_range", chapter=11, topic="Типы данных", qtype="single",
          title="Диапазон signed/unsigned", text="Каково {минимальное|максимальное} значение {signed|unsigned} из {N} бит?",
          space={"n": list(range(2, 33)), "t": ["signed", "unsigned"], "ask": ["min", "max"]}, source="book_based")
def _range(p, rng):
    n = p["n"]
    lo, hi = (-(2 ** (n - 1)), 2 ** (n - 1) - 1) if p["t"] == "signed" else (0, 2 ** n - 1)
    ans = lo if p["ask"] == "min" else hi
    cands = {-(2 ** (n - 1)), 2 ** (n - 1) - 1, 2 ** n - 1, 2 ** n, 2 ** (n - 1), -(2 ** (n - 1)) + 1, 0, -(2 ** n)}
    cands.discard(ans)
    d = sorted(cands, key=lambda x: abs(abs(x) - abs(ans)))[:3]
    return {"question": f"Каково {'минимальное' if p['ask'] == 'min' else 'максимальное'} значение, представимое типом "
                        f"{p['t']}({n - 1} downto 0)?", "correct": str(ans), "distractors": [str(x) for x in d],
            "explanation": "signed: от −2^(N−1) до 2^(N−1)−1; unsigned: от 0 до 2^N−1."}


SUBTYPES = [("natural", "минимальное", "0"), ("positive", "минимальное", "1"),
            ("integer", "максимальное", "2147483647"), ("integer", "минимальное", "-2147483648"),
            ("natural", "максимальное", "2147483647")]


@template(id="ch11_subtypes", chapter=11, topic="Типы данных", qtype="single",
          title="Диапазоны integer, natural, positive", text="Каково {мин|макс} значение типа {integer|natural|positive}?",
          space={"i": list(range(len(SUBTYPES)))}, source="book_based")
def _subtypes(p, rng):
    t, w, ans = SUBTYPES[p["i"]]
    pool = ["0", "1", "-1", "2147483647", "-2147483648", "4294967295", "65535"]
    return {"question": f"Каково {w} значение типа {t}?", "correct": ans,
            "distractors": rng.sample([x for x in pool if x != ans], 3)}


LEGAL = [
    ("out1 <= in1 + 1;", False, "сложение std_logic_vector с integer не определено в numeric_std"),
    ("out1 <= in1 + in2;", False, "сложение для std_logic_vector не определено"),
    ("unsig_out <= unsig_in + 1;", True, ""),
    ("unsig_out <= unsigned(in1) + 1;", True, ""),
    ("out1 <= std_logic_vector(unsigned(in1) + 1);", True, ""),
    ("i <= to_integer(unsig_in);", True, ""),
    ("i <= unsig_in;", False, "нужно преобразование to_integer"),
    ("out1 <= std_logic_vector(to_unsigned(i, 8));", True, ""),
    ("out1 <= to_unsigned(i, 8);", False, "результат unsigned нельзя присвоить std_logic_vector без преобразования"),
    ("unsig_out <= unsigned(in1) + unsigned(in2);", True, ""),
    ("unsig_out <= in1;", False, "нужно явное преобразование unsigned(in1)"),
    ("out1 <= std_logic_vector(unsig_in);", True, ""),
]
L_OK = [x for x in LEGAL if x[1]]
L_BAD = [x for x in LEGAL if not x[1]]


@template(id="ch11_legal", chapter=11, topic="Типы данных", qtype="single",
          title="Допустимые операции с типами (numeric_std)",
          text="Какой оператор {допустим|недопустим}? in1, in2, out1 – std_logic_vector; unsig_* – unsigned; i – integer",
          space={"ok": [True, False], "k": list(range(len(LEGAL))), "seed": list(range(6))},
          filter=lambda p: LEGAL[p["k"]][1] == p["ok"], source="book_based", difficulty=2)
def _legal(p, rng):
    stmt, ok, why = LEGAL[p["k"]]
    others = rng.sample(L_BAD if ok else L_OK, 3)
    return {"question": f"Подключены std_logic_1164 и numeric_std. Какой из операторов {'ДОПУСТИМ' if ok else 'НЕДОПУСТИМ'}?",
            "code": "signal in1, in2, out1 : std_logic_vector(7 downto 0);\n"
                    "signal unsig_in, unsig_out : unsigned(7 downto 0);\nsignal i : integer range 0 to 255;",
            "correct": stmt, "distractors": [o[0] for o in others], "options_code": True,
            "explanation": why or "Типы согласованы с помощью явных преобразований."}


@template(id="ch11_user_type", chapter=11, topic="Типы данных", qtype="truefalse",
          title="Пользовательские целочисленные типы",
          text="type t1 is range {a} to {b}; type t2 is range …; Допустим ли оператор {присваивание}?",
          space={"seed": list(range(400)), "kind": ["in_range", "out_range", "cross", "same"]}, source="book_based")
def _user_type(p, rng):
    names = rng.sample(["scores", "apples", "oranges", "years", "levels", "counts"], 2)
    lo, hi = rng.choice([(0, 15), (0, 100), (-3000, 3000), (1, 12), (0, 255)])
    code = (f"type {names[0]} is range {lo} to {hi};\ntype {names[1]} is range {lo} to {hi};\n"
            f"signal x1 : {names[0]} := {lo};\nsignal x2 : {names[0]} := {lo};\nsignal y1 : {names[1]} := {lo};\n...\n")
    if p["kind"] == "in_range":
        v = rng.randint(lo, hi)
        code += f"x1 <= {v};"
        truth, ex = True, "Значение в пределах диапазона типа."
    elif p["kind"] == "out_range":
        v = hi + rng.randint(1, 20) if rng.random() < 0.6 else lo - rng.randint(1, 20)
        code += f"x1 <= {v};"
        truth, ex = False, "Значение выходит за пределы диапазона – синтезатор выполняет проверку диапазона."
    elif p["kind"] == "cross":
        code += "y1 <= x1;"
        truth, ex = False, "Типы с одинаковыми диапазонами все равно разные – присваивать их друг другу нельзя."
    else:
        code += "x2 <= x1;"
        truth, ex = True, "Сигналы одного типа."
    return {"question": "Допустим ли последний оператор?", "code": code, "truth": truth, "explanation": ex}


@template(id="ch11_rom", chapter=11, topic="Типы данных", qtype="single",
          title="Пользовательский тип-массив (ROM)",
          text="type memory is array (0 to {N-1}) of std_logic_vector({W-1} downto 0); constant my_rom … Найдите {значение | объем}",
          space={"seed": list(range(400)), "ask": ["value", "bits", "default"]}, source="book_based", difficulty=2)
def _rom(p, rng):
    n = rng.choice([8, 16, 20, 32, 64])
    w = rng.choice([4, 8, 16]) if p["ask"] == "bits" else 8
    addrs = sorted(rng.sample(range(n), 5))
    vals = {a: to_bits(rng.randrange(1, 256), 8) for a in addrs}
    rows = ",\n    ".join(f"{a} => \"{vals[a]}\"" for a in addrs) + ",\n    others => \"00000000\""
    code = (f"type memory is array (0 to {n - 1}) of std_logic_vector({w - 1} downto 0);\n"
            f"constant my_rom : memory := (\n    {rows});") if w == 8 else \
        f"type memory is array (0 to {n - 1}) of std_logic_vector({w - 1} downto 0);"
    if p["ask"] == "bits":
        ans = n * w
        return {"question": "Сколько бит информации может хранить объект типа memory?", "code": code,
                "correct": str(ans), "distractors": [str((n - 1) * w), str(n * (w - 1)), str(n + w)]}
    if p["ask"] == "value":
        a = rng.choice(addrs)
        ans = vals[a]
        d = [vals[x] for x in addrs if x != a] + ["00000000"]
        return {"question": f"Чему равно my_rom({a})?", "code": code, "correct": q(ans),
                "distractors": [q(x) for x in d], "options_code": True}
    free = [x for x in range(n) if x not in addrs]
    a = rng.choice(free)
    return {"question": f"Чему равно my_rom({a})?", "code": code, "correct": q("00000000"),
            "distractors": [q(vals[x]) for x in addrs[:3]], "options_code": True,
            "explanation": "Адрес не указан явно – действует others."}


@template(id="ch11_clkdiv", chapter=11, topic="Типы данных", qtype="single",
          title="Делитель частоты (пример 26)", text="max_count = {M}, частота clk = {f} МГц. Какова частота sclk?",
          space={"m": list(range(1, 64)), "f": [10, 20, 25, 50, 100, 125]}, source="book_based", difficulty=2)
def _clkdiv(p, rng):
    m, f = p["m"], p["f"]
    div = 2 * (m + 1)
    fmt = lambda x: f"{x:.6g} МГц"
    ans = f / div
    d = [f / (m + 1), f / (2 * m) if m else f / 3, f / (2 * (m + 2)), f / m if m else f / 5]
    code = ("my_div: process (clk, div_en)\n    variable div_count : my_count := 0;\nbegin\n"
            "    if (div_en = '0') then\n        div_count := 0;\n        tmp_sclk <= '0';\n"
            "    elsif (rising_edge(clk)) then\n        if (div_count = max_count) then\n"
            "            tmp_sclk <= not tmp_sclk;\n            div_count := 0;\n        else\n"
            "            div_count := div_count + 1;\n        end if;\n    end if;\nend process my_div;")
    return {"question": f"В делителе частоты из примера 26 константа max_count = {m}, частота clk = {f} МГц, "
                        f"div_en = '1'. Какова частота сигнала sclk?", "code": code, "correct": fmt(ans),
            "distractors": [fmt(x) for x in d if abs(x - ans) > 1e-9],
            "explanation": f"tmp_sclk переключается каждые {m + 1} тактов, период sclk = {div} тактов clk."}


def clkdiv_code(k):
    m = k // 2 - 1
    return (f"{LIB}\n\nentity clk_div is\n    port ( clk    : in  std_logic;\n           div_en : in  std_logic;\n"
            f"           sclk   : out std_logic);\nend clk_div;\n\narchitecture my_clk_div of clk_div is\n"
            f"    type my_count is range 0 to {max(m, 1)};\n    constant max_count : my_count := {m};\n"
            f"    signal tmp_sclk : std_logic;\nbegin\n    my_div: process (clk, div_en)\n"
            f"        variable div_count : my_count := 0;\n    begin\n        if (div_en = '0') then\n"
            f"            div_count := 0;\n            tmp_sclk <= '0';\n        elsif (rising_edge(clk)) then\n"
            f"            if (div_count = max_count) then\n                tmp_sclk <= not tmp_sclk;\n"
            f"                div_count := 0;\n            else\n                div_count := div_count + 1;\n"
            f"            end if;\n        end if;\n    end process my_div;\n    sclk <= tmp_sclk;\nend my_clk_div;")


@template(id="ch11_clkdiv_code", chapter=11, topic="Типы данных", qtype="code",
          title="Написать делитель частоты", text="Разработайте делитель частоты в {K} раз со входом разрешения div_en",
          space={"k": [2 * i for i in range(1, 65)]}, source="book_based", difficulty=2)
def _clkdiv_code(p, rng):
    return {"question": f"Разработайте делитель частоты, уменьшающий частоту входного сигнала clk в {p['k']} раз. "
                        "При div_en = '0' выход sclk равен '0', счет сбрасывается. Используйте пользовательский "
                        "целочисленный тип для счетчика и константу max_count (по аналогии с примером 26).",
            "answer": clkdiv_code(p["k"]),
            "explanation": f"max_count = {p['k']} / 2 − 1 = {p['k'] // 2 - 1}."}


@template(id="ch11_convert", chapter=11, topic="Типы данных", qtype="single",
          title="Функции преобразования numeric_std",
          text="Чему равно {to_unsigned(x, n) | to_signed(x, n) | to_integer(unsigned(…)) | to_integer(signed(…))}?",
          space={"fn": ["to_unsigned", "to_signed", "int_u", "int_s"], "w": [4, 6, 8], "v": list(range(256))},
          filter=lambda p: p["v"] < (1 << p["w"]), source="book_based", difficulty=2)
def _convert(p, rng):
    w, v = p["w"], p["v"]
    s = to_bits(v, w)
    if p["fn"] == "to_unsigned":
        return {"question": f"Чему равно значение `to_unsigned({v}, {w})`?", "correct": q(s),
                "distractors": [q(x) for x in [s[::-1]] + bit_variants(s, rng) if x != s], "options_code": True}
    if p["fn"] == "to_signed":
        sv = signed_val(s)
        return {"question": f"Чему равно значение `to_signed({sv}, {w})`?", "correct": q(s),
                "distractors": [q(x) for x in [to_bits(abs(sv), w), invert(s)] + bit_variants(s, rng) if x != s],
                "options_code": True, "explanation": "Отрицательные числа представляются в дополнительном коде."}
    if p["fn"] == "int_u":
        ans = v
        alt = signed_val(s)
        return {"question": f"Чему равно `to_integer(unsigned'(\"{s}\"))`?", "correct": str(ans),
                "distractors": [str(x) for x in {alt, int(s[::-1], 2), ans + 1, ans - 1} if x != ans]}
    ans = signed_val(s)
    return {"question": f"Чему равно `to_integer(signed'(\"{s}\"))`?", "correct": str(ans),
            "distractors": [str(x) for x in {v, -v, ans + 1, ans - 1, int(s[::-1], 2)} if x != ans][:4]}


# ============================================================ Глава 12
def _loop_case(rng, kind):
    a, b = rng.randint(0, 5), rng.randint(8, 30)
    k = rng.randint(2, 5)
    t = rng.randint(10, 60)
    if kind == "next_mod":
        code = (f"variable s : integer := 0;\n...\nfor i in {a} to {b} loop\n    if (i mod {k} = 0) then\n"
                f"        next;\n    end if;\n    s := s + i;\nend loop;")
        val = sum(i for i in range(a, b + 1) if i % k != 0)
        wrong = sum(i for i in range(a, b + 1))
    elif kind == "exit_sum":
        code = f"variable s : integer := 0;\n...\nfor i in {a} to {b} loop\n    s := s + i;\n    exit when (s > {t});\nend loop;"
        s = 0
        for i in range(a, b + 1):
            s += i
            if s > t:
                break
        val = s
        wrong = sum(range(a, b + 1))
    elif kind == "next_when_down":
        code = (f"variable s : integer := 0;\n...\nfor i in {b} downto {a} loop\n    next when (i mod {k} /= 0);\n"
                f"    s := s + 1;\nend loop;")
        val = sum(1 for i in range(a, b + 1) if i % k == 0)
        wrong = sum(1 for i in range(a, b + 1) if i % k != 0)
    elif kind == "while_cnt":
        step = rng.randint(2, 7)
        code = (f"variable s   : integer := 0;\nvariable cnt : integer := 0;\n...\nwhile (s < {t}) loop\n"
                f"    s := s + {step};\n    cnt := cnt + 1;\nend loop;\n-- значение cnt?")
        s, cnt = 0, 0
        while s < t:
            s += step
            cnt += 1
        val, wrong = cnt, t // step
        if wrong == val:
            wrong = val - 1
    elif kind == "book_next":
        code = (f"variable my_sum : integer := 0;\n...\nfor cnt_val in 0 to {b + 20} loop\n"
                f"    if (my_sum = {b}) then\n        next;\n    end if;\n    my_sum := my_sum + 1;\nend loop;")
        val, wrong = b, b + 21
    else:  # fib
        mx = rng.choice([100, 300, 500, 1000, 2000, 5000])
        code = (f"constant max_fib : integer := {mx};\nvariable fib_sum : integer := 1;\nvariable tmp_sum : integer := 0;\n"
                f"...\nwhile (fib_sum < max_fib) loop\n    fib_sum := fib_sum + tmp_sum;\n    tmp_sum := fib_sum;\nend loop;\n-- значение fib_sum?")
        f, tm = 1, 0
        while f < mx:
            f = f + tm
            tm = f
        val, wrong = f, f // 2
    return code, val, wrong


@template(id="ch12_loop_value", chapter=12, topic="next и exit", qtype="single",
          title="Результат выполнения цикла",
          text="Какое значение получит переменная после выполнения цикла {for/while с next/exit}?",
          space={"kind": ["next_mod", "exit_sum", "next_when_down", "while_cnt", "book_next", "fib"],
                 "seed": list(range(300))}, source="book_based", difficulty=2)
def _loop_value(p, rng):
    code, val, wrong = _loop_case(rng, p["kind"])
    cands = {wrong, val + 1, val - 1, val + 2}
    cands.discard(val)
    var = "cnt" if p["kind"] == "while_cnt" else "fib_sum" if p["kind"] == "fib" else "my_sum" if p["kind"] == "book_next" else "s"
    return {"question": f"Какое значение будет у переменной {var} после завершения цикла?", "code": code,
            "correct": str(val), "distractors": [str(c) for c in sorted(cands)]}


@template(id="ch12_iterations", chapter=12, topic="Циклы", qtype="single",
          title="Число итераций цикла for", text="Сколько раз выполнится тело цикла for i in {A} {to|downto} {B} loop?",
          space={"a": list(range(0, 16)), "b": list(range(0, 16)), "dir": ["to", "downto"]}, source="author")
def _iterations(p, rng):
    a, b = p["a"], p["b"]
    n = max(0, b - a + 1) if p["dir"] == "to" else max(0, a - b + 1)
    cands = {abs(b - a) + 1, abs(b - a), n + 1, abs(b - a) + 2} - {n}
    return {"question": f"Сколько раз выполнится тело цикла `for i in {a} {p['dir']} {b} loop`?",
            "correct": str(n), "distractors": [str(c) for c in sorted(cands)],
            "explanation": "Если диапазон пуст (например, 5 to 2), тело не выполняется ни разу."}


LOOP_TASKS = {
    "ones": ("подсчитывает количество единиц во входном векторе X и выдает его на выход CNT (тип integer range 0 to N)",
             "variable c : integer range 0 to {n};", "c := 0;", "if (X(i) = '1') then\n                c := c + 1;\n            end if;", "CNT <= c;",
             "CNT : out integer range 0 to {n}"),
    "parity": ("вычисляет бит четности Y (XOR всех разрядов X)", "variable t : std_logic;", "t := '0';",
               "t := t xor X(i);", "Y <= t;", "Y : out std_logic"),
    "reverse": ("переставляет разряды X в обратном порядке (Y(i) = X(N-1-i))",
                "variable t : std_logic_vector({m} downto 0);", "", "t(i) := X({m} - i);", "Y <= t;",
                "Y : out std_logic_vector({m} downto 0)"),
    "allones": ("выдает Y = '1', если все разряды X равны '1' (используйте exit при первом нуле)",
                "variable t : std_logic;", "t := '1';", "if (X(i) = '0') then\n                t := '0';\n                exit;\n            end if;",
                "Y <= t;", "Y : out std_logic"),
}


@template(id="ch12_loop_code", chapter=12, topic="Циклы", qtype="code",
          title="Комбинационная схема с циклом for", text="Разработайте модель, которая с помощью цикла for {функция} для {N}-битного X",
          space={"task": list(LOOP_TASKS), "n": [4, 8, 16, 32]}, source="author", difficulty=2)
def _loop_code(p, rng):
    n, m = p["n"], p["n"] - 1
    desc, var, init, body, out, port = [x.format(n=n, m=m) for x in LOOP_TASKS[p["task"]]]
    code = (f"{LIB}\n\nentity loop_{p['task']} is\n    port ( X : in  std_logic_vector({m} downto 0);\n"
            f"           {port});\nend loop_{p['task']};\n\narchitecture behav of loop_{p['task']} is\nbegin\n"
            f"    proc: process (X)\n        {var}\n    begin\n" + (f"        {init}\n" if init else "") +
            f"        for i in 0 to {m} loop\n            {body}\n        end loop;\n        {out}\n"
            f"    end process proc;\nend behav;")
    return {"question": f"Разработайте модель, которая с помощью цикла for {desc} для {n}-разрядного входа X.",
            "answer": code}


# ============================================================ Глава 13
@template(id="ch13_sseg", chapter=13, topic="Стандартные схемы", qtype="single",
          title="Дешифратор BCD → 7-сегментный индикатор",
          text="Какой код SSEG (ABCDEFG, {активный низкий|высокий}) соответствует BCD_IN = {код}? / Какой символ отображается?",
          space={"d": list(range(16)), "dir": ["in2out", "out2in"], "act": ["low", "high"]}, source="book_based", difficulty=2)
def _sseg(p, rng):
    d = p["d"]
    conv = (lambda s: s) if p["act"] == "low" else invert
    lvl = "активным низким" if p["act"] == "low" else "активным высоким"
    others = [x for x in range(16) if x != d]
    rng.shuffle(others)
    if p["dir"] == "in2out":
        return {"question": f"Дешифратор BCD для 7-сегментного индикатора (листинг 13.7, формат SSEG = ABCDEFG) с "
                            f"{lvl} уровнем выходов. Какой код SSEG соответствует BCD_IN = \"{to_bits(d, 4)}\" "
                            f"(символ «{SSEG_SYM[d]}»)?",
                "correct": q(conv(SSEG[d])), "distractors": [q(conv(SSEG[x])) for x in others[:2]] + [q(SSEG[d][::-1])],
                "options_code": True}
    return {"question": f"На выходе SSEG (ABCDEFG, выходы с {lvl} уровнем) дешифратора из листинга 13.7 – \"{conv(SSEG[d])}\". "
                        f"Какой символ отображается на индикаторе?",
            "correct": SSEG_SYM[d], "distractors": [SSEG_SYM[x] for x in others[:3]]}


@template(id="ch13_counter_trace", chapter=13, topic="Стандартные схемы", qtype="single",
          title="Работа счетчика COUNT_8B", text="Каким будет COUNT после последовательности тактов {RESET, LD, UP, DIN}?",
          space={"seed": list(range(800))}, source="book_based", difficulty=3)
def _counter(p, rng):
    cnt = rng.randrange(256)
    start = cnt
    rows = []
    n = rng.randint(4, 7)
    for _ in range(n):
        ld = "1" if rng.random() < 0.25 else "0"
        up = rng.choice("01")
        din = rng.randrange(256)
        rst = "1" if rng.random() < 0.08 else "0"
        if rst == "1":
            cnt = 0
        elif ld == "1":
            cnt = din
        else:
            cnt = (cnt + 1) % 256 if up == "1" else (cnt - 1) % 256
        rows.append((rst, ld, up, din))
    no_wrap = start
    for rst, ld, up, din in rows:
        if rst == "1":
            no_wrap = 0
        elif ld == "1":
            no_wrap = din
        else:
            no_wrap = no_wrap + (1 if up == "1" else -1)
    table = " # | RESET | LD | UP | DIN\n" + "\n".join(
        f" {i + 1} |   {r[0]}   |  {r[1]} |  {r[2]} | {r[3]} (\"{to_bits(r[3], 8)}\")" for i, r in enumerate(rows))
    cands = {no_wrap, cnt + 1, cnt - 1, (cnt + 2) % 256, start} - {cnt}
    return {"question": f"Счетчик COUNT_8B (листинг 13.4) имеет значение {start}. Перед каждым передним фронтом "
                        f"CLK действуют сигналы из таблицы (RESET асинхронный). Каким будет COUNT (как беззнаковое "
                        f"число) после последнего фронта?\n{table}",
            "correct": str(cnt), "distractors": [str(c) for c in sorted(cands)],
            "explanation": "RESET имеет наивысший приоритет, затем LD; счет ведется по модулю 256."}


@template(id="ch13_shift_trace", chapter=13, topic="Стандартные схемы", qtype="single",
          title="Сдвиговый регистр с параллельной загрузкой",
          text="REG_TMP = {начальное}; после тактов {P_LOAD, D_IN} каким будет REG_TMP?",
          space={"seed": list(range(800))}, source="book_based", difficulty=2)
def _shift(p, rng):
    reg = to_bits(rng.randrange(256), 8)
    start = reg
    rows = []
    for _ in range(rng.randint(3, 6)):
        pl = "1" if rng.random() < 0.2 else "0"
        din = rng.choice("01")
        data = to_bits(rng.randrange(256), 8)
        reg = data if pl == "1" else reg[1:] + din
        rows.append((pl, din, data))
    wrong = start
    for pl, din, data in rows:
        wrong = data if pl == "1" else din + wrong[:-1]
    table = " # | P_LOAD | D_IN | P_LOAD_DATA\n" + "\n".join(
        f" {i + 1} |   {r[0]}    |  {r[1]}   | \"{r[2]}\"" for i, r in enumerate(rows))
    d = {wrong, reg[::-1]} | set(bit_variants(reg, rng, 2))
    d.discard(reg)
    return {"question": f"Сдвиговый регистр из листинга 13.5 содержит REG_TMP = \"{start}\". Перед каждым передним "
                        f"фронтом CLK действуют сигналы из таблицы. Каким будет REG_TMP после последнего фронта?\n{table}",
            "code": "if (P_LOAD = '1') then\n    REG_TMP <= P_LOAD_DATA;\nelse\n    REG_TMP <= REG_TMP(6 downto 0) & D_IN;\nend if;",
            "correct": q(reg), "distractors": [q(x) for x in sorted(d)], "options_code": True}


@template(id="ch13_comparator", chapter=13, topic="Стандартные схемы", qtype="single",
          title="Выходы 8-разрядного компаратора", text="A_IN = {A}, B_IN = {B}. Каковы ALB, AGB, AEB?",
          space={"a": list(range(256)), "b": list(range(256))}, source="book_based")
def _cmp(p, rng):
    a, b = p["a"], p["b"]
    fmt = lambda l, g, e: f"ALB = '{l}', AGB = '{g}', AEB = '{e}'"
    res = fmt(int(a < b), int(a > b), int(a == b))
    opts = [fmt(1, 0, 0), fmt(0, 1, 0), fmt(0, 0, 1), fmt(1, 1, 0)]
    return {"question": f"Компаратор из листинга 13.6: A_IN = \"{to_bits(a, 8)}\", B_IN = \"{to_bits(b, 8)}\". "
                        f"Какие значения будут на выходах?", "correct": res, "distractors": [o for o in opts if o != res]}


def counter_code(w, direction, rst, load, enable):
    ports_in = ["CLK", "RESET"] + (["LD"] if load else []) + (["UP"] if direction == "updown" else []) + (["EN"] if enable else [])
    ports = [(ports_in, "in", "std_logic")]
    if load:
        ports.append((["DIN"], "in", f"std_logic_vector({w - 1} downto 0)"))
    ports.append((["COUNT"], "out", f"std_logic_vector({w - 1} downto 0)"))
    ent = entity(f"count_{w}b", ports)
    if direction == "up":
        step = "t_cnt <= t_cnt + 1;"
    elif direction == "down":
        step = "t_cnt <= t_cnt - 1;"
    else:
        step = "if (UP = '1') then t_cnt <= t_cnt + 1;\n                else t_cnt <= t_cnt - 1;\n                end if;"
    inner = []
    ind = "            "
    if load:
        inner.append(f"{ind}if (LD = '1') then\n{ind}    t_cnt <= unsigned(DIN);")
        if enable:
            inner.append(f"{ind}elsif (EN = '1') then\n{ind}    {step.replace(chr(10), chr(10) + '    ')}")
        else:
            inner.append(f"{ind}else\n{ind}    {step.replace(chr(10), chr(10) + '    ')}")
        inner.append(f"{ind}end if;")
    elif enable:
        inner.append(f"{ind}if (EN = '1') then\n{ind}    {step.replace(chr(10), chr(10) + '    ')}\n{ind}end if;")
    else:
        inner.append(f"{ind}{step}")
    inner_s = "\n".join(inner)
    if rst == "async":
        proc = (f"    process (CLK, RESET)\n    begin\n        if (RESET = '1') then\n            t_cnt <= (others => '0');\n"
                f"        elsif (rising_edge(CLK)) then\n{inner_s}\n        end if;\n    end process;")
    else:
        inner_s2 = "\n".join("    " + l for l in inner_s.split("\n"))
        proc = (f"    process (CLK)\n    begin\n        if (rising_edge(CLK)) then\n            if (RESET = '1') then\n"
                f"                t_cnt <= (others => '0');\n            else\n{inner_s2}\n            end if;\n"
                f"        end if;\n    end process;")
    return (f"{LIB_NUM}\n\n{ent}\n\narchitecture my_count of count_{w}b is\n    signal t_cnt : unsigned({w - 1} downto 0);\n"
            f"begin\n{proc}\n    COUNT <= std_logic_vector(t_cnt);\nend my_count;")


@template(id="ch13_counter_code", chapter=13, topic="Стандартные схемы", qtype="code",
          title="Написать модель счетчика",
          text="Разработайте {W}-разрядный {суммирующий|вычитающий|реверсивный} счетчик с {синхр.|асинхр.} сбросом{, загрузкой}{, разрешением}",
          space={"w": [4, 8, 12, 16], "dir": ["up", "down", "updown"], "rst": ["async", "sync"],
                 "load": [False, True], "en": [False, True]}, source="book_based", difficulty=2)
def _counter_code(p, rng):
    dname = {"up": "суммирующего", "down": "вычитающего", "updown": "реверсивного (направление задает UP)"}[p["dir"]]
    feats = [f"{'асинхронным' if p['rst'] == 'async' else 'синхронным'} сбросом RESET"]
    if p["load"]:
        feats.append("синхронной параллельной загрузкой LD/DIN (приоритет над счетом)")
    if p["en"]:
        feats.append("синхронным разрешением счета EN")
    return {"question": f"Разработайте поведенческую модель {p['w']}-разрядного {dname} счетчика с "
                        f"{', '.join(feats)}. Все управляющие сигналы активны на высоком уровне; используйте "
                        f"внутренний сигнал типа unsigned.",
            "answer": counter_code(p["w"], p["dir"], p["rst"], p["load"], p["en"])}


def shiftreg_code(w, direction, load):
    ins = ["CLK", "D_IN"] + (["P_LOAD"] if load else [])
    ports = [(ins, "in", "std_logic")]
    if load:
        ports.append((["P_LOAD_DATA"], "in", f"std_logic_vector({w - 1} downto 0)"))
    ports.append((["D_OUT"], "out", "std_logic"))
    ent = entity(f"shreg{w}", ports)
    sh = (f"REG_TMP <= REG_TMP({w - 2} downto 0) & D_IN;" if direction == "left"
          else f"REG_TMP <= D_IN & REG_TMP({w - 1} downto 1);")
    out = f"REG_TMP({w - 1})" if direction == "left" else "REG_TMP(0)"
    if load:
        body = (f"            if (P_LOAD = '1') then\n                REG_TMP <= P_LOAD_DATA;\n            else\n"
                f"                {sh}\n            end if;")
    else:
        body = f"            {sh}"
    return (f"{LIB}\n\n{ent}\n\narchitecture behav of shreg{w} is\n    signal REG_TMP : std_logic_vector({w - 1} downto 0);\n"
            f"begin\n    process (CLK)\n    begin\n        if (rising_edge(CLK)) then\n{body}\n        end if;\n"
            f"    end process;\n    D_OUT <= {out};\nend behav;")


@template(id="ch13_shiftreg_code", chapter=13, topic="Стандартные схемы", qtype="code",
          title="Написать модель сдвигового регистра",
          text="Разработайте {W}-разрядный сдвиговый регистр (сдвиг {влево|вправо}{, синхронная параллельная загрузка})",
          space={"w": [4, 8, 16], "dir": ["left", "right"], "load": [False, True]}, source="book_based", difficulty=2)
def _shiftreg_code(p, rng):
    d = "влево (D_IN входит в младший разряд, D_OUT – старший разряд)" if p["dir"] == "left" else \
        "вправо (D_IN входит в старший разряд, D_OUT – младший разряд)"
    ld = " и синхронной параллельной загрузкой P_LOAD/P_LOAD_DATA" if p["load"] else ""
    return {"question": f"Разработайте поведенческую модель {p['w']}-разрядного сдвигового регистра со сдвигом {d}{ld}. "
                        "Сдвиг выполняется по переднему фронту CLK.",
            "answer": shiftreg_code(p["w"], p["dir"], p["load"])}


@template(id="ch13_comparator_code", chapter=13, topic="Стандартные схемы", qtype="code",
          title="Написать модель компаратора", text="Разработайте {W}-разрядный компаратор (выходы ALB, AGB, AEB) для {беззнаковых|знаковых} чисел",
          space={"w": [4, 8, 16], "t": ["unsigned", "signed"]}, source="book_based", difficulty=2)
def _comparator_code(p, rng):
    w, t = p["w"], p["t"]
    ent = entity(f"cmp{w}", [(["A_IN", "B_IN"], "in", f"std_logic_vector({w - 1} downto 0)"),
                             (["ALB", "AGB", "AEB"], "out", "std_logic")])
    a, b = f"{t}(A_IN)", f"{t}(B_IN)"
    code = (f"{LIB_NUM}\n\n{ent}\n\narchitecture behav of cmp{w} is\nbegin\n    process (A_IN, B_IN)\n    begin\n"
            f"        if ({a} < {b}) then ALB <= '1'; else ALB <= '0'; end if;\n"
            f"        if ({a} > {b}) then AGB <= '1'; else AGB <= '0'; end if;\n"
            f"        if (A_IN = B_IN) then AEB <= '1'; else AEB <= '0'; end if;\n    end process;\nend behav;")
    return {"question": f"Разработайте комбинационную поведенческую модель {w}-разрядного компаратора, интерпретирующего "
                        f"входы как {'беззнаковые' if t == 'unsigned' else 'знаковые'} числа (выходы ALB – A<B, "
                        f"AGB – A>B, AEB – A=B).",
            "answer": code,
            "explanation": "В отличие от листинга 13.6, список чувствительности содержит входы A_IN и B_IN, а "
                           "числовое сравнение выполняется после преобразования к типу из numeric_std."}
