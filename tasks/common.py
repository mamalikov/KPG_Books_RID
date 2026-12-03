"""Вспомогательные функции для построения дистракторов и наборов данных."""

RESERVED = """abs access after alias all and architecture array assert attribute begin block body buffer
bus case component configuration constant disconnect downto else elsif end entity exit file for function
generate generic group guarded if impure in inertial inout is label library linkage literal loop map mod
nand new next nor not null of on open or others out package port postponed procedure process pure range
record register reject rem report return rol ror select severity signal shared sla sll sra srl subtype then
to transport type unaffected units until use variable wait when while with xnor xor""".split()

# слова, похожие на ключевые, но не зарезервированные в VHDL
NOT_RESERVED = """std_logic integer boolean bit natural positive string rising_edge falling_edge unsigned signed
ieee numeric_std clk reset data input output module always wire reg logic switch elseif endif void
default break int def var func then_ cases loops struct enum assign initial forever""".split()

WORDS = ["data", "bus", "clk", "count", "addr", "mem", "reg", "sel", "mux", "load", "state", "enable",
         "ready", "value", "result", "flag", "sum", "carry", "shift", "temp", "write", "read", "led",
         "key", "ctrl", "timer", "pixel", "uart", "byte", "word"]


def num_distractors(correct, cands, rng, n=3):
    out = []
    for c in cands:
        if c != correct and c not in out:
            out.append(c)
    rng.shuffle(out)
    return out[:n]


def near_ints(x, rng, spread=(1, 2, 3, -1, -2, -3), n=3, lo=None):
    c = [x + d for d in spread]
    if lo is not None:
        c = [v for v in c if v >= lo]
    rng.shuffle(c)
    return [str(v) for v in c[:n]]


def bit_variants(s, rng, n=3):
    """Дистракторы для битовой строки: инверсия одного/двух битов."""
    out = set()
    tries = 0
    while len(out) < n and tries < 100:
        tries += 1
        k = rng.choice([1, 1, 2])
        t = list(s)
        for i in rng.sample(range(len(s)), min(k, len(s))):
            t[i] = "1" if t[i] == "0" else "0"
        t = "".join(t)
        if t != s:
            out.add(t)
    return sorted(out)


def q(s):
    """Строковый литерал вектора."""
    return f'"{s}"'
