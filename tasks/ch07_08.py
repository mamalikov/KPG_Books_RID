"""Главы 7–8: последовательностные схемы и конечные автоматы."""
import itertools
import math
import re

from core.registry import template
from core.vhdl import (LIB, entity, ff_code, ff_describe, fsm_code, fsm_run, fsm_table, flipflops_needed,
                       to_bits)
from tasks.common import near_ints

# ============================================================ Глава 7
CTRL_CONFIGS = [
    [],
    [("R", "reset", "async", "high")], [("R", "reset", "async", "low")],
    [("R", "reset", "sync", "high")], [("R", "reset", "sync", "low")],
    [("S", "set", "async", "high")], [("S", "set", "async", "low")],
    [("S", "set", "sync", "high")], [("S", "set", "sync", "low")],
    [("S", "set", "async", "low"), ("R", "reset", "async", "low")],
    [("R", "reset", "async", "low"), ("S", "set", "async", "low")],
    [("S", "set", "sync", "high"), ("R", "reset", "sync", "high")],
    [("R", "reset", "async", "high"), ("S", "set", "sync", "high")],
]


def _ff_variant(kind, edge, ctrls):
    return ff_describe(kind, edge, ctrls)


@template(id="ch07_ff_identify", chapter=7, topic="Синхронные и асинхронные входы", qtype="single",
          title="Определите тип триггера по коду",
          text="Какое описание соответствует коду триггера? {сгенерированный process}",
          space={"kind": ["D", "T"], "edge": ["rising", "falling"], "cfg": list(range(1, 9)),
                 "clk": ["func", "event"]}, source="book_based", difficulty=2)
def _ff_identify(p, rng):
    ctrls = CTRL_CONFIGS[p["cfg"]]
    code = ff_code(p["kind"], p["edge"], ctrls, clk_style=p["clk"], name=f"{p['kind'].lower()}_ff")
    correct = _ff_variant(p["kind"], p["edge"], ctrls)
    c = ctrls[0]
    flips = [
        (p["kind"], p["edge"], [(c[0], c[1], "async" if c[2] == "sync" else "sync", c[3])]),
        (p["kind"], p["edge"], [(c[0], c[1], c[2], "low" if c[3] == "high" else "high")]),
        (p["kind"], "falling" if p["edge"] == "rising" else "rising", ctrls),
        (p["kind"], p["edge"], [(c[0], "reset" if c[1] == "set" else "set", c[2], c[3])]),
    ]
    d = [_ff_variant(*f) for f in flips]
    rng.shuffle(d)
    return {"question": "Какое описание соответствует приведенному коду?", "code": code,
            "correct": correct, "distractors": d[:3],
            "explanation": "Асинхронный вход проверяется до фронта и входит в список чувствительности; "
                           "синхронный – внутри ветви фронта."}


@template(id="ch07_ff_code", chapter=7, topic="D-триггер", qtype="code",
          title="Написать модель триггера", text="Реализуйте поведенческую модель {D|T}-триггера: {фронт, входы установки/сброса, разрешение}",
          space={"kind": ["D", "T"], "edge": ["rising", "falling"], "cfg": list(range(len(CTRL_CONFIGS))),
                 "en": ["none", "high", "low"], "notq": [False, True]},
          filter=lambda p: not (p["en"] != "none" and p["cfg"] in (11,)), source="book_ex", difficulty=2)
def _ff_code(p, rng):
    ctrls = CTRL_CONFIGS[p["cfg"]]
    enable = None if p["en"] == "none" else ("CE", p["en"])
    desc = ff_describe(p["kind"], p["edge"], ctrls, enable)
    prio = ""
    if len(ctrls) == 2:
        prio = f" Вход {ctrls[0][0]} имеет приоритет над входом {ctrls[1][0]}."
    outs = "выходы Q и NOTQ (инверсный)" if p["notq"] else "выход Q"
    return {"question": f"Реализуйте поведенческую VHDL-модель: {desc}.{prio} Используйте {outs}.",
            "answer": ff_code(p["kind"], p["edge"], ctrls, enable, p["notq"]),
            "explanation": "Асинхронные входы – в списке чувствительности и проверяются первыми; синхронные и "
                           "разрешение – внутри ветви фронта. Для T-триггера и NOTQ нужен промежуточный сигнал."}


def _ff_sim(kind, rtype, act, steps, q0):
    q = q0
    out = []
    active = "1" if act == "high" else "0"
    for r, d, edge in steps:
        if rtype == "async" and r == active:
            q = "0"
        elif edge:
            if rtype == "sync" and r == active:
                q = "0"
            else:
                q = d if kind == "D" else ("1" if (q == "1") != (d == "1") else "0")
        out.append(q)
    return out


@template(id="ch07_ff_trace", chapter=7, topic="Синхронные и асинхронные входы", qtype="single",
          title="Временная диаграмма триггера со сбросом",
          text="{D|T}-триггер с {синхронным|асинхронным} сбросом R ({уровень}). Определите Q после каждого шага таблицы.",
          space={"kind": ["D", "T"], "rtype": ["sync", "async"], "act": ["high", "low"], "seed": list(range(250))},
          source="author", difficulty=3)
def _ff_trace(p, rng):
    active = "1" if p["act"] == "high" else "0"
    idle = "0" if active == "1" else "1"
    n = 6
    steps = []
    for i in range(n):
        edge = rng.random() < 0.7
        r = active if rng.random() < 0.3 else idle
        d = rng.choice("01")
        steps.append((r, d, edge))
    if not any(s[0] == active and not s[2] for s in steps):
        k = rng.randrange(n)
        steps[k] = (active, steps[k][1], False)
    q0 = rng.choice("01")
    res = _ff_sim(p["kind"], p["rtype"], p["act"], steps, q0)
    other = _ff_sim(p["kind"], "async" if p["rtype"] == "sync" else "sync", p["act"], steps, q0)
    other_lvl = _ff_sim(p["kind"], p["rtype"], "low" if p["act"] == "high" else "high", steps, q0)
    ign = _ff_sim(p["kind"], p["rtype"], p["act"], [(idle, d, e) for _, d, e in steps], q0)
    dn = "D" if p["kind"] == "D" else "T"
    table = "Шаг | R | " + dn + " | CLK\n" + "\n".join(
        f" {i + 1}  | {r} | {d} | {'↑ (передний фронт)' if e else '– (фронта нет)'}" for i, (r, d, e) in enumerate(steps))
    fmt = lambda xs: " ".join(xs)
    code = ff_code(p["kind"], "rising", [("R", "reset", p["rtype"], p["act"])], name="ff_r")
    distractors = [fmt(x) for x in (other, other_lvl, ign) if x != res]
    for i in rng.sample(range(n), n):
        flipped = list(res)
        flipped[i] = "1" if flipped[i] == "0" else "0"
        distractors.append(fmt(flipped))
    return {"question": f"Исходно Q = '{q0}'. Для триггера, описанного кодом, определите значение Q после каждого "
                        f"шага (значения R и {dn} действуют в течение шага, фронт – в конце шага).\n{table}",
            "code": code, "correct": fmt(res), "distractors": distractors,
            "explanation": "Асинхронный сброс действует сразу, синхронный – только по фронту CLK."}


@template(id="ch07_sens_multi", chapter=7, topic="Синхронные и асинхронные входы", qtype="multi",
          title="Список чувствительности триггера",
          text="Отметьте все сигналы, которые должны входить в список чувствительности процесса триггера {код с пропуском}",
          space={"kind": ["D", "T"], "r": [None, "sync", "async"], "s": [None, "sync", "async"], "en": [False, True],
                 "act": ["high", "low"]},
          filter=lambda p: p["r"] or p["s"], source="book_based", difficulty=2)
def _sens_multi(p, rng):
    controls = [c for c in (("S", "set", p["s"], p["act"]), ("R", "reset", p["r"], p["act"])) if c[2]]
    code = ff_code(p["kind"], "rising", controls, enable=("CE", "high") if p["en"] else None, name="my_ff")
    code = re.sub(r"ff_proc: process\([^)]*\)", "ff_proc: process( ? )", code)
    correct = ["CLK"] + [c[0] for c in controls if c[2] == "async"]
    cands = [p["kind"]] + [c[0] for c in controls if c[2] == "sync"] + (["CE"] if p["en"] else []) + ["Q"]
    return {"question": "Отметьте ВСЕ сигналы, которые должны входить в список чувствительности процесса ff_proc.",
            "code": code, "correct": correct, "distractors": cands, "n_options": len(correct) + len(cands),
            "options_code": True,
            "explanation": "В список включают тактовый сигнал и асинхронные входы; синхронные входы, данные и "
                           "разрешение проверяются только по фронту и в список не входят."}


LATCH_CASES = [
    ("if_else", False, "Значение задано во всех ветвях – защелки нет."),
    ("if_only", True, "При невыполненном условии значение не задано – синтезируется защелка."),
    ("if_elsif", True, "Нет ветви else – при ложных условиях выход сохраняется (защелка)."),
    ("default", False, "Предварительное присваивание задает значение по умолчанию – защелки нет."),
    ("case_full", False, "Во всех ветвях case (включая others) выход задан – защелки нет."),
    ("case_miss", True, "В одной из ветвей case выход не присваивается – защелка."),
    ("two_out", True, "Второй выход задан не во всех ветвях – для него создается защелка."),
    ("when_noelse", True, "Условное присваивание без завершающего else оставляет выход неизменным – защелка."),
]


def _latch_code(kind, n):
    a, b, s, y = n
    if kind == "if_else":
        body = f"if ({s} = '1') then\n    {y} <= {a};\nelse\n    {y} <= {b};\nend if;"
    elif kind == "if_only":
        body = f"if ({s} = '1') then\n    {y} <= {a};\nend if;"
    elif kind == "if_elsif":
        body = f"if ({s} = '1') then\n    {y} <= {a};\nelsif ({b} = '1') then\n    {y} <= '0';\nend if;"
    elif kind == "default":
        body = f"{y} <= '0';\nif ({s} = '1') then\n    {y} <= {a};\nend if;"
    elif kind == "case_full":
        body = (f"case {s} is\n    when '1' => {y} <= {a};\n    when '0' => {y} <= {b};\n"
                f"    when others => {y} <= '0';\nend case;")
    elif kind == "case_miss":
        body = (f"case {s} is\n    when '1' => {y} <= {a};\n    when '0' => null;\n"
                f"    when others => {y} <= '0';\nend case;")
    elif kind == "two_out":
        body = (f"if ({s} = '1') then\n    {y} <= {a};\n    {y}2 <= {b};\nelse\n    {y} <= {b};\nend if;")
    else:
        return f"{y} <= {a} when ({s} = '1');"
    body = "\n".join("        " + l for l in body.split("\n"))
    return f"comb: process ({a}, {b}, {s})\n    begin\n{body}\n    end process comb;"


LATCH_NAMES = [("A", "B", "SEL", "Y"), ("d0", "d1", "en", "q"), ("x", "y", "c", "z"), ("in_a", "in_b", "load", "res")]


@template(id="ch07_latch", chapter=7, topic="Элементы памяти", qtype="truefalse",
          title="Будет ли синтезирована защелка", text="Будет ли синтезирована защелка для описанного кода? {фрагмент}",
          space={"kind": list(range(len(LATCH_CASES))), "names": list(range(len(LATCH_NAMES)))},
          source="book_based", difficulty=2)
def _latch(p, rng):
    kind, truth, ex = LATCH_CASES[p["kind"]]
    return {"question": "Будет ли синтезатор создавать защелку (элемент памяти) для приведенного кода?",
            "code": _latch_code(kind, LATCH_NAMES[p["names"]]), "truth": truth, "explanation": ex}


OUTREAD = [
    ("tmp", "Код корректен: промежуточный сигнал читается и присваивается выходу"),
    ("direct", "Ошибка: порт Q с режимом out используется в правой части присваивания"),
    ("buffer", "Код компилируется, но режим buffer использовать не рекомендуется"),
    ("undeclared", "Ошибка: промежуточный сигнал не объявлен"),
]


@template(id="ch07_out_read", chapter=7, topic="Режимы портов", qtype="single",
          title="Чтение выходного порта (T-триггер)", text="Что можно сказать о коде T-триггера? {вариант с out/buffer/промежуточным сигналом}",
          space={"v": list(range(len(OUTREAD))), "edge": ["rising", "falling"]}, source="book_based", difficulty=2)
def _out_read(p, rng):
    kind, ans = OUTREAD[p["v"]]
    fn = f"{p['edge']}_edge(CLK)"
    mode = "buffer" if kind == "buffer" else "out"
    decl = "    signal t_tmp : std_logic;\n" if kind in ("tmp",) else ""
    tgt = "Q" if kind in ("direct", "buffer") else "t_tmp"
    tail = "\n    Q <= t_tmp;" if kind in ("tmp", "undeclared") else ""
    code = (f"entity t_ff is\n    port ( T, CLK : in  std_logic;\n           Q      : {mode} std_logic);\nend t_ff;\n\n"
            f"architecture arch of t_ff is\n{decl}begin\n    tff: process (CLK)\n    begin\n"
            f"        if ({fn}) then\n            {tgt} <= T xor {tgt};\n        end if;\n"
            f"    end process tff;{tail}\nend arch;")
    return {"question": "Какое утверждение о приведенном коде верно?", "code": code, "correct": ans,
            "distractors": [o[1] for o in OUTREAD if o[1] != ans]}


# ============================================================ Глава 8
@template(id="ch08_ff_count", chapter=8, topic="Кодирование состояний", qtype="single",
          title="Число триггеров для FSM", text="Сколько триггеров нужно для FSM с {N} состояниями при {двоичном|унитарном} кодировании?",
          space={"n": list(range(2, 41)), "enc": ["binary", "onehot"]}, source="book_based")
def _ff_count(p, rng):
    n = p["n"]
    ans = flipflops_needed(n, p["enc"])
    other = flipflops_needed(n, "onehot" if p["enc"] == "binary" else "binary")
    cands = [other, math.floor(math.log2(n)) if n > 2 else 2, ans + 1, ans - 1 if ans > 1 else ans + 2, n // 2]
    return {"question": f"Сколько триггеров потребуется для хранения состояния автомата с {n} состояниями при "
                        f"{'двоичном (полном)' if p['enc'] == 'binary' else 'унитарном (one-hot)'} кодировании?",
            "correct": str(ans), "distractors": [str(c) for c in cands if c != ans and c > 0],
            "explanation": "Двоичное кодирование: ⌈log2(N)⌉ триггеров; унитарное: N триггеров."}


@template(id="ch08_max_states", chapter=8, topic="Кодирование состояний", qtype="single",
          title="Максимальное число состояний", text="Сколько состояний можно закодировать {k} триггерами при {двоичном|унитарном} кодировании?",
          space={"k": list(range(2, 11)), "enc": ["binary", "onehot"]}, source="author")
def _max_states(p, rng):
    k = p["k"]
    ans = 2 ** k if p["enc"] == "binary" else k
    other = k if p["enc"] == "binary" else 2 ** k
    return {"question": f"Какое максимальное число состояний автомата можно закодировать с помощью {k} триггеров "
                        f"при {'двоичном' if p['enc'] == 'binary' else 'унитарном'} кодировании?",
            "correct": str(ans), "distractors": [str(x) for x in {other, 2 * k, 2 ** k - 1, k + 1} if x != ans]}


def random_fsm(rng, k, mealy):
    for _ in range(200):
        nxt = [[rng.randrange(k), rng.randrange(k)] for _ in range(k)]
        reach = {0}
        frontier = [0]
        while frontier:
            s = frontier.pop()
            for t in nxt[s]:
                if t not in reach:
                    reach.add(t)
                    frontier.append(t)
        if len(reach) == k and any(nxt[s][0] != nxt[s][1] for s in range(k)):
            break
    if mealy:
        out = [[rng.choice("01"), rng.choice("01")] for _ in range(k)]
        if all(o[0] == o[1] for o in out):
            out[rng.randrange(k)] = ["0", "1"]
    else:
        out = [rng.choice("01") for _ in range(k)]
        if len(set(out)) == 1:
            out[rng.randrange(k)] = "1" if out[0] == "0" else "0"
    return nxt, out


@template(id="ch08_fsm_trace", chapter=8, topic="Анализ FSM", qtype="single",
          title="Моделирование работы автомата",
          text="После сброса на вход X подается последовательность {X1…Xm}. Определите {конечное состояние | последовательность Z}.",
          space={"k": [2, 3, 4], "mealy": [False, True], "ask": ["state", "outputs"], "seed": list(range(300))},
          source="book_based", difficulty=3)
def _fsm_trace(p, rng):
    k = p["k"]
    states = [f"ST{i}" for i in range(k)]
    nxt, out = random_fsm(rng, k, p["mealy"])
    m = rng.randint(4, 6)
    xs = [rng.randrange(2) for _ in range(m)]
    code = fsm_code(states, nxt, out, mealy=p["mealy"])
    st, zs = fsm_run(nxt, out, p["mealy"], 0, xs)
    xs_s = " ".join(map(str, xs))
    if p["ask"] == "state":
        ans = states[st[-1]]
        d = [s for s in states if s != ans]
        if len(d) < 3:
            d += ["автомат остается в состоянии сброса"]
        alt = fsm_run(nxt, out, p["mealy"], 0, [1 - x for x in xs])[0][-1]
        return {"question": f"После сброса (RESET = '1', затем '0') на вход X перед каждым из {m} передних фронтов "
                            f"CLK подаются значения: {xs_s}. В каком состоянии окажется автомат после последнего фронта?",
                "code": code, "correct": ans, "distractors": d,
                "explanation": "Последовательность состояний: " + " → ".join(["ST0"] + [states[s] for s in st])}
    zs_s = " ".join(zs)
    if p["mealy"]:
        q = (f"После сброса на вход X подаются значения {xs_s} (каждое – в течение одного такта, до фронта). "
             f"Каковы значения выхода Z в каждом такте (непосредственно перед фронтом)?")
    else:
        q = (f"После сброса на вход X перед каждым передним фронтом CLK подаются значения {xs_s}. "
             f"Каковы значения выхода Z после каждого фронта?")
    d = set()
    for _ in range(30):
        zz = list(zs)
        i = rng.randrange(len(zz))
        zz[i] = "1" if zz[i] == "0" else "0"
        d.add(" ".join(zz))
    return {"question": q, "code": code, "correct": zs_s, "distractors": sorted(d - {zs_s}),
            "explanation": "Состояния: " + " → ".join(["ST0"] + [states[s] for s in st])}


@template(id="ch08_moore_mealy", chapter=8, topic="Основы FSM", qtype="single",
          title="Мур или Мили?", text="Каким является автомат, описанный кодом: Мура или Мили?",
          space={"k": [2, 3, 4], "mealy": [False, True], "seed": list(range(150))}, source="book_ex")
def _moore_mealy(p, rng):
    k = p["k"]
    states = [f"S{i}" for i in range(k)]
    nxt, out = random_fsm(rng, k, p["mealy"])
    code = fsm_code(states, nxt, out, mealy=p["mealy"])
    ans = "Автомат Мили: выход зависит от состояния и входа X" if p["mealy"] else \
        "Автомат Мура: выход зависит только от текущего состояния"
    return {"question": "К какому типу относится автомат, описанный кодом?", "code": code, "correct": ans,
            "distractors": ["Автомат Мили: выход зависит от состояния и входа X",
                            "Автомат Мура: выход зависит только от текущего состояния",
                            "Комбинационная схема без памяти", "Автомат Мура: выход зависит только от входа X"]}


@template(id="ch08_next_state", chapter=8, topic="Анализ FSM", qtype="single",
          title="Один переход автомата", text="Автомат в состоянии {S}, X = {x}. Каким будет следующее состояние (и выход)?",
          space={"k": [3, 4], "mealy": [False, True], "seed": list(range(150)), "sx": list(range(8))},
          filter=lambda p: p["sx"] // 2 < p["k"], source="book_based")
def _next_state(p, rng):
    k = p["k"]
    states = [f"ST{i}" for i in range(k)]
    nxt, out = random_fsm(rng, k, p["mealy"])
    s, x = p["sx"] // 2, p["sx"] % 2
    code = fsm_code(states, nxt, out, mealy=p["mealy"])
    if p["mealy"]:
        z = out[s][x]
        fmt = lambda n, zz: f"NS = {n}, Z = '{zz}'"
        correct = fmt(states[nxt[s][x]], z)
        d = {fmt(states[t], zz) for t in range(k) for zz in "01"} - {correct}
    else:
        z = out[s]
        fmt = lambda n, zz: f"NS = {n}, Z = '{zz}'"
        correct = fmt(states[nxt[s][x]], z)
        d = {fmt(states[t], zz) for t in range(k) for zz in "01"} - {correct}
    d = sorted(d)
    rng.shuffle(d)
    return {"question": f"Текущее состояние PS = {states[s]}, вход X = '{x}'. Какие значения сформирует "
                        f"комбинационный процесс для NS и Z?", "code": code, "correct": correct, "distractors": d}


@template(id="ch08_fsm_code", chapter=8, topic="Реализация FSM", qtype="code",
          title="Реализовать автомат по таблице переходов",
          text="Разработайте модель FSM по таблице переходов {таблица}; {Мур|Мили}; выход Y – {нет|двоичное|унитарное кодирование}",
          space={"k": [2, 3, 4], "mealy": [False, True], "y": ["none", "binary", "onehot"], "seed": list(range(150))},
          source="book_ex", difficulty=3)
def _fsm_code(p, rng):
    k = p["k"]
    states = [f"ST{i}" for i in range(k)]
    nxt, out = random_fsm(rng, k, p["mealy"])
    yc, enc_attr, extra = None, None, ""
    if p["y"] == "binary":
        w = max(1, (k - 1).bit_length())
        yc = [to_bits(i, w) for i in range(k)]
        extra = f" Переменные состояния должны выводиться на выход Y: " + ", ".join(f"{s} = \"{c}\"" for s, c in zip(states, yc)) + "."
    elif p["y"] == "onehot":
        yc = [to_bits(1 << (k - 1 - i), k) for i in range(k)]
        enc_attr = yc
        extra = (" Используйте унитарное кодирование состояний (атрибут ENUM_ENCODING) и выведите код состояния "
                 "на выход Y: " + ", ".join(f"{s} = \"{c}\"" for s, c in zip(states, yc)) + ".")
    code = fsm_code(states, nxt, out, mealy=p["mealy"], y_codes=yc, encoding_attr=enc_attr)
    table = fsm_table(states, nxt, out, p["mealy"])
    return {"question": f"Разработайте поведенческую VHDL-модель автомата {'Мили' if p['mealy'] else 'Мура'} "
                        f"(вход X, асинхронный сброс RESET с активным высоким уровнем в состояние ST0, выход Z) "
                        f"по таблице переходов:\n{table}\n{extra}",
            "answer": code}


ENCODINGS = {
    "onehot": lambda k: [to_bits(1 << (k - 1 - i), k) for i in range(k)],
    "binary": lambda k: [to_bits(i, max(1, (k - 1).bit_length())) for i in range(k)],
    "gray": lambda k: [to_bits(i ^ (i >> 1), max(1, (k - 1).bit_length())) for i in range(k)],
}


@template(id="ch08_enum_encoding", chapter=8, topic="Кодирование состояний", qtype="single",
          title="Атрибут ENUM_ENCODING", text='attribute ENUM_ENCODING of state_type : type is "{коды}"; Какой код у состояния {S}?',
          space={"k": [3, 4, 5, 6], "enc": list(ENCODINGS), "i": list(range(6)), "names": [0, 1]},
          filter=lambda p: p["i"] < p["k"], source="book_based")
def _enum_enc(p, rng):
    k = p["k"]
    states = ([f"ST{i}" for i in range(k)] if p["names"] == 0 else ["sA", "sB", "sC", "sD", "sE", "sF"][:k])
    codes = ENCODINGS[p["enc"]](k)
    ans = codes[p["i"]]
    d = [c for c in codes if c != ans] + [ans[::-1]]
    return {"question": f"Какой двоичный код будет иметь состояние {states[p['i']]}?",
            "code": f"type state_type is ({', '.join(states)});\nattribute ENUM_ENCODING : STRING;\n"
                    f"attribute ENUM_ENCODING of state_type : type is \"{' '.join(codes)}\";",
            "correct": f'"{ans}"', "distractors": [f'"{x}"' for x in d if x != ans], "options_code": True,
            "explanation": "Коды в строке атрибута перечисляются в порядке объявления состояний."}
