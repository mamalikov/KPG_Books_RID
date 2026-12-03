"""Упражнения из книги (главы 3–5, 7–10) как статические шаблоны с эталонными решениями.

Решения глав 8–10 взяты из приложения В книги (data/book_solutions.json),
остальные построены генераторами проекта; ошибки решений книги исправлены.
"""
import json
import os
import re

from core.registry import register_static
from core.vhdl import LIB, STYLE_TITLES, entity, ff_code, func_code, maxterms, tt_from_minterms, var_bit
from tasks.ch04_05 import decoder_code, gate_code, mux_code

_DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "book_solutions.json")
with open(_DATA, encoding="utf-8") as _f:
    BOOK = json.load(_f)


def fig(name):
    return f"figures/{name}.png"


def ex(id, chapter, topic, title, question, answer, qtype="code", figures=None, code=None,
       explanation="", difficulty=2, answer_figures=None):
    register_static(id, chapter, topic, qtype, title, question, answer, source="book_ex",
                    difficulty=difficulty, code=code, figures=figures, explanation=explanation,
                    answer_figures=[fig(a) for a in answer_figures or []])


def variants(*parts):
    return "\n\n".join(f"-- ===== {STYLE_TITLES.get(title, title)} =====\n{code}" for title, code in parts)


def tt_of(fn, n):
    return sum(1 << i for i in range(1 << n) if fn(*[var_bit(i, k, n) for k in range(n)]))


def tt_pi(ms_max, n):
    return ((1 << (1 << n)) - 1) ^ tt_from_minterms(ms_max)


# ================================================================ Глава 3
T3 = "Сущность и архитектура"
ex("ch03_ex1", 3, T3, "Упр. 3.1. Понятие «связка»", "Что подразумевается под словом «связка»?",
   "Связка (вектор) – группа связанных между собой сигналов, объединенных общим именем. Ее иногда "
   "называют шиной, но предпочтительнее термин «вектор», чтобы избежать путаницы.", qtype="open", difficulty=1)
ex("ch03_ex2", 3, T3, "Упр. 3.2. Векторы на схемах", "Как принято представлять векторы на схемах модулей?",
   "Вектор изображают в виде провода (линии) с косой чертой и числом рядом с ней, указывающим "
   "количество сигналов (разрядность) вектора.", qtype="open", difficulty=1)
ex("ch03_ex3", 3, T3, "Упр. 3.3. Зачем рисовать схему модуля",
   "Почему при использовании VHDL для моделирования цифровых схем считается правильным всегда рисовать схему модуля?",
   "Схема (блок-схема) дает визуальное представление каждого компонента и его интерфейса (входов/выходов), "
   "из нее напрямую следует объявление сущности; аккуратная общая схема устраняет путаницу при "
   "программировании, особенно в больших проектах, и способствует повторному использованию кода.",
   qtype="open", difficulty=1)
ex("ch03_ex4a", 3, T3, "Упр. 3.4а. Объявление сущности по схеме (sys1)",
   "Разработайте объявление сущности VHDL, которое описывает приведенную схему модуля.",
   f"{LIB}\n\n" + entity("sys1", [(["a_in1", "b_in2", "clk", "ctrl_int"], "in", "std_logic"),
                                  (["out_b"], "out", "std_logic")]),
   figures=[fig("ch03_ex4a")], difficulty=1)
ex("ch03_ex4b", 3, T3, "Упр. 3.4б. Объявление сущности по схеме (sys2)",
   "Разработайте объявление сущности VHDL, которое описывает приведенную схему модуля "
   "(косая черта с числом – разрядность вектора).",
   f"{LIB}\n\n" + entity("sys2", [(["input_w"], "in", "std_logic"),
                                  (["a_data", "b_data"], "in", "std_logic_vector(7 downto 0)"),
                                  (["clk"], "in", "std_logic"),
                                  (["dat_4"], "out", "std_logic_vector(7 downto 0)"),
                                  (["dat_5"], "out", "std_logic_vector(2 downto 0)")]),
   figures=[fig("ch03_ex4b")], difficulty=1)
ex("ch03_ex5a", 3, T3, "Упр. 3.5а. Схема модуля по объявлению (ckt_c)",
   "Создайте (опишите) схему модуля, которая определяется следующим объявлением сущности.",
   "Прямоугольник ckt_c. Слева входы: три 8-разрядных вектора bun_a, bun_b, bun_c (линии с косой чертой и "
   "числом 8) и три одиночных входа lda, ldb, ldc. Справа выходы: три 8-разрядных вектора reg_a, reg_b, reg_c. "
   "Эталонный рисунок – ниже.", qtype="open", difficulty=1,
   code="entity ckt_c is\nport (\n    bun_a, bun_b, bun_c : in  std_logic_vector(7 downto 0);\n"
        "    lda, ldb, ldc       : in  std_logic;\n    reg_a, reg_b, reg_c : out std_logic_vector(7 downto 0));\nend ckt_c;",
   answer_figures=["ch03_ex5a_sol"])
ex("ch03_ex5b", 3, T3, "Упр. 3.5б. Схема модуля по объявлению (ckt_e)",
   "Создайте (опишите) схему модуля, которая определяется следующим объявлением сущности.",
   "Прямоугольник ckt_e. Входы: RAM_CS, RAM_WE, RAM_OE (одиночные), SEL_OP1 и SEL_OP2 (по 4 бита), "
   "RAM_DATA_IN (8 бит), RAM_ADDR_IN (10 бит). Выход: RAM_DATA_OUT (8 бит). Векторы показываются "
   "линиями с косой чертой и разрядностью.", qtype="open", difficulty=1,
   code="entity ckt_e is\nport (\n    RAM_CS, RAM_WE, RAM_OE : in  std_logic;\n"
        "    SEL_OP1, SEL_OP2       : in  std_logic_vector(3 downto 0);\n"
        "    RAM_DATA_IN            : in  std_logic_vector(7 downto 0);\n"
        "    RAM_ADDR_IN            : in  std_logic_vector(9 downto 0);\n"
        "    RAM_DATA_OUT           : out std_logic_vector(7 downto 0));\nend ckt_e;",
   answer_figures=["ch03_ex5b_sol"])
ex("ch03_ex6a", 3, T3, "Упр. 3.6а. Синтаксические ошибки в entity (ckt_a)",
   "Объявление сущности содержит распространенные синтаксические ошибки. Найдите их и исправьте.",
   "1) Пропущена точка с запятой после «CLK : in std_logic» (строка 4).\n"
   "2) Лишняя точка с запятой перед закрывающей скобкой: у последнего порта должно быть «Q : out std_logic);».\n\n"
   "entity ckt_a is\nport (\n    J,K : in  std_logic;\n    CLK : in  std_logic;\n    Q   : out std_logic);\nend ckt_a;",
   qtype="open", difficulty=1,
   code="entity ckt_a is\nport (\n    J,K : in  std_logic;\n    CLK : in  std_logic\n    Q   : out std_logic;)\nend ckt_a;")
ex("ch03_ex6b", 3, T3, "Упр. 3.6б. Синтаксические ошибки в entity (ckt_b)",
   "Объявление сущности содержит распространенную синтаксическую ошибку. Найдите ее и исправьте.",
   "Список портов не закрыт: после последнего порта должна стоять закрывающая скобка списка port и точка "
   "с запятой – «byte_out : out std_logic_vector(3 downto 0));».\n\n"
   "entity ckt_b is\nport (\n    mr_fluffy : in  std_logic_vector(15 downto 0);\n"
   "    mux_ctrl  : in  std_logic_vector(3 downto 0);\n    byte_out  : out std_logic_vector(3 downto 0));\nend ckt_b;",
   qtype="open", difficulty=1,
   code="entity ckt_b is\nport (\nmr_fluffy    : in  std_logic_vector(15 downto 0);\n"
        "mux_ctrl     : in  std_logic_vector(3 downto 0);\nbyte_out     : out std_logic_vector(3 downto 0);\nend ckt_b;",
   explanation="В приложении книги к этому пункту приведен код другой сущности (sys2); здесь дано корректное исправление.")

# ================================================================ Глава 4–5: функции
F_A = ("F(A, B) = A̅B + A + AB̅", lambda a, b: (not a and b) or a or (a and not b), 2)
F_B = ("F(A, B, C, D) = A̅CD̅ + B̅C + BCD̅", lambda a, b, c, d: (not a and c and not d) or (not b and c) or (b and c and not d), 4)
F_C = ("F(A, B, C, D) = (A̅ + B)·(B̅ + C + D̅)·(A̅ + D)", lambda a, b, c, d: (not a or b) and (not b or c or not d) and (not a or d), 4)
F_D = ("F(A, B, C, D) = Π(3, 2)", tt_pi([3, 2], 4), 4)
F_E4 = ("F(A, B, C, D) = Π(5, 1, 4, 3)", tt_pi([5, 1, 4, 3], 4), 4)
F_E3 = ("F(A, B, C) = Π(5, 1, 4, 3)", tt_pi([5, 1, 4, 3], 3), 3)
F_F = ("F(A, B, C, D) = Σ(1, 2)", tt_from_minterms([1, 2]), 4)


def _tt(f):
    return f[1] if isinstance(f[1], int) else tt_of(f[1], f[2])


def _func_ex(id, chapter, topic, num, f, styles, intro):
    tt, n = _tt(f), f[2]
    ans = variants(*[(s, func_code(tt, n, s, name="my_func")) for s in styles])
    ex(id, chapter, topic, f"Упр. {num}. {f[0]}", f"{intro}\n{f[0]}", ans,
       explanation=f"Минтермы: {', '.join(map(str, [i for i in range(1 << n) if (tt >> i) & 1])) or 'нет'}; "
                   f"макстермы: {', '.join(map(str, maxterms(tt, n))) or 'нет'}. Выражения в эталоне минимизированы, "
                   "любая эквивалентная запись также верна.")


T4 = "Параллельные операторы"
for letter, f in zip("abcdef", [F_A, F_B, F_C, F_D, F_E4, F_F]):
    _func_ex(f"ch04_ex1{letter}", 4, T4, f"4.1{letter}", f, ["csa"],
             "Разработайте модель на VHDL, реализующую функцию с помощью оператора параллельного присваивания сигнала:")
for letter, f in zip("abcd", [F_B, F_C, F_D, F_F]):
    _func_ex(f"ch04_ex2{letter}", 4, "Условное и выборочное присваивание", f"4.2{letter}", f, ["when", "select"],
             "Разработайте модели VHDL, реализующие функцию с использованием оператора условного и выборочного "
             "присваивания сигналов:")
ex("ch04_ex3", 4, T4, "Упр. 4.3. 8-входовый элемент И",
   "Реализуйте модель VHDL 8-входового логического элемента И, используя параллельное, условное и выборочное "
   "присваивание сигналов.",
   variants(*[(s, gate_code("and", 8, s)) for s in ("csa", "when", "select")]))
ex("ch04_ex4", 4, T4, "Упр. 4.4. 8-входовый элемент ИЛИ",
   "Реализуйте модель VHDL 8-входового логического элемента ИЛИ, используя параллельное, условное и выборочное "
   "присваивание сигналов.",
   variants(*[(s, gate_code("or", 8, s)) for s in ("csa", "when", "select")]),
   explanation="В решении книги в выражении пропущен вход ins(0) – все восемь входов должны участвовать.")
ex("ch04_ex5", 4, "Мультиплексоры и дешифраторы", "Упр. 4.5. Мультиплексор 8:1",
   "Реализуйте модель VHDL 8:1 MUX с использованием условного и выборочного присваивания сигналов.",
   variants(("when", mux_code(8, "when")), ("select", mux_code(8, "select"))))
ex("ch04_ex6", 4, "Мультиплексоры и дешифраторы", "Упр. 4.6. Дешифратор 3:8 (активный высокий)",
   "Реализуйте модель VHDL декодера 3:8, используя условное и выборочное присваивание сигналов; выходы "
   "декодера активны при высоком уровне сигналов.",
   variants(("when", decoder_code(3, "high", "when")), ("select", decoder_code(3, "high", "select"))))
ex("ch04_ex7", 4, "Мультиплексоры и дешифраторы", "Упр. 4.7. Дешифратор 3:8 (активный низкий)",
   "Реализуйте модель VHDL декодера 3:8 с использованием условного и выборочного присваивания сигналов; "
   "выходы декодера активны при низком уровне сигналов.",
   variants(("when", decoder_code(3, "low", "when")), ("select", decoder_code(3, "low", "select"))))

T5 = "Последовательные операторы"
for letter, f in zip("abcde", [F_A, F_B, F_C, F_E3, F_F]):
    _func_ex(f"ch05_ex1{letter}", 5, T5, f"5.1{letter}", f, ["case", "if"],
             "Разработайте поведенческие VHDL-модели функции двумя способами – с оператором case и с оператором if:")

C52_VS = ["A_1", "A_2", "B_1", "B_2", "D_1"]
C52_TT = tt_of(lambda a1, a2, b1, b2, d1: (a1 and a2) or b1 or b2 or ((not d1) and b2), 5)
C52_FUNC = "E_out = A_1·A_2 + B_1 + B_2 + D̅_1·B_2"


def _e_out(code):
    code = re.sub(r"^(\s+)F {4}", r"\1E_out", code, flags=re.M)
    code = code.replace("    F <= '1' when", "    E_out <= '1' when").replace("\n         '", "\n             '")
    return re.sub(r"\bF <=", "E_out <=", code)
ex("ch05_ex2", 5, T5, "Упр. 5.2. Схема → process (case и if)",
   "Для приведенной схемы разработайте поведенческие модели на языке VHDL, реализующие ее при помощи "
   "операторов case и if (две отдельные модели).",
   variants(*[(s, _e_out(func_code(C52_TT, 5, s, name="ckt_5_2", vs=C52_VS))) for s in ("case", "if")]),
   figures=[fig("ch05_ex2")],
   explanation=f"Схема реализует {C52_FUNC} (A – И, B – ИЛИ, C – И с инвертированным D_1, E – ИЛИ). "
               "Так как B_2 входит в ИЛИ напрямую, функция упрощается до A_1·A_2 + B_1 + B_2.")
ex("ch05_ex3", 5, "Параллельные операторы", "Упр. 5.3. Схема → параллельные операторы",
   "Опишите схему из упражнения 5.2, используя параллельное, условное или выборочное присваивание сигналов.",
   variants(
       ("параллельное присваивание (по схеме)",
        f"{LIB}\n\n" + entity("ckt_5_3", [(C52_VS, "in", "std_logic"), (["E_out"], "out", "std_logic")]) +
        "\n\narchitecture dataflow of ckt_5_3 is\n    signal a_out, b_out, c_out : std_logic;\nbegin\n"
        "    a_out <= A_1 and A_2;\n    b_out <= B_1 or B_2;\n    c_out <= (not D_1) and B_2;\n"
        "    E_out <= a_out or b_out or c_out;\nend dataflow;"),
       *[(s, _e_out(func_code(C52_TT, 5, s, name="ckt_5_3", vs=C52_VS))) for s in ("when", "select")]),
   figures=[fig("ch05_ex2")], explanation=f"Схема реализует {C52_FUNC}.")


def _gate_proc(op, n=8):
    ent = entity(f"{op}{n}", [(["ins"], "in", f"std_logic_vector({n - 1} downto 0)"), (["out1"], "out", "std_logic")])
    special, v1, v0 = ("1" * n, "1", "0") if op == "and" else ("0" * n, "0", "1")
    return (f"{LIB}\n\n{ent}\n\narchitecture behav of {op}{n} is\nbegin\n    gate_proc: process (ins)\n    begin\n"
            f"        if (ins = \"{special}\") then\n            out1 <= '{v1}';\n        else\n"
            f"            out1 <= '{v0}';\n        end if;\n    end process gate_proc;\nend behav;")


def _dec_proc(style):
    ent = entity("dec3to8", [(["D_IN"], "in", "std_logic_vector(2 downto 0)"),
                             (["F_OUT"], "out", "std_logic_vector(7 downto 0)")])
    word = lambda i: "".join("0" if 7 - j == i else "1" for j in range(8))
    if style == "if":
        rows = [f"        {'if' if i == 0 else 'elsif'} (D_IN = \"{i:03b}\") then F_OUT <= \"{word(i)}\";" for i in range(8)]
        body = "\n".join(rows) + "\n        else F_OUT <= \"11111111\";\n        end if;"
    else:
        rows = [f"            when \"{i:03b}\" => F_OUT <= \"{word(i)}\";" for i in range(8)]
        body = "        case D_IN is\n" + "\n".join(rows) + "\n            when others => F_OUT <= \"11111111\";\n        end case;"
    return (f"{LIB}\n\n{ent}\n\narchitecture {style}_arch of dec3to8 is\nbegin\n    dec_proc: process (D_IN)\n"
            f"    begin\n{body}\n    end process dec_proc;\nend {style}_arch;")


ex("ch05_ex4", 5, "Оператор process", "Упр. 5.4. 8-входовый И (process)",
   "Разработайте VHDL-модель для 8-входового логического элемента И, используя оператор process.", _gate_proc("and"))
ex("ch05_ex5", 5, "Оператор process", "Упр. 5.5. 8-входовый ИЛИ (process)",
   "Разработайте VHDL-модель для 8-входового логического элемента ИЛИ, используя оператор process.", _gate_proc("or"))
ex("ch05_ex6", 5, T5, "Упр. 5.6. Мультиплексор 8:1 (if и case)",
   "Разработайте VHDL-модель мультиплексора 8:1 с использованием оператора process: одну модель с оператором if, "
   "вторую – с оператором case.", variants(("if", mux_code(8, "if")), ("case", mux_code(8, "case"))))
ex("ch05_ex7", 5, T5, "Упр. 5.7. Дешифратор 3:8 (process, активный ноль)",
   "Разработайте VHDL-модель дешифратора 3:8 с использованием оператора process: одну модель с оператором if, "
   "вторую – с оператором case. Выходы активны на уровне логического нуля.",
   variants(("if", _dec_proc("if")), ("case", _dec_proc("case"))))

# ================================================================ Глава 7
T7 = "Триггеры"
SR_LOW = [("S", "set", "async", "low"), ("R", "reset", "async", "low")]
ex("ch07_ex1", 7, T7, "Упр. 7.1. D-триггер с асинхронными S и R (активный ноль)",
   "Реализуйте поведенческую модель D-триггера (рисунок). Входы S и R – асинхронные входы установки и сброса "
   "с активным низким уровнем; S и R никогда не активируются одновременно.",
   ff_code("D", "rising", SR_LOW, notq=True, name="d_ff_sr"), figures=[fig("ch07_ex1")])
ex("ch07_ex2", 7, T7, "Упр. 7.2. D-триггер: приоритет S над R",
   "Реализуйте поведенческую модель D-триггера (рисунок). Входы S и R – асинхронные входы установки и сброса "
   "с активным низким уровнем; S имеет приоритет над R, если оба активированы одновременно.",
   ff_code("D", "rising", SR_LOW, notq=True, name="d_ff_sr"), figures=[fig("ch07_ex2")],
   explanation="Приоритет задается порядком проверок: условие S проверяется первым (if), R – во второй ветви (elsif).")
ex("ch07_ex3", 7, T7, "Упр. 7.3. D-триггер с синхронными S и R",
   "Реализуйте поведенческую модель D-триггера (рисунок). Входы S и R – синхронные установка и сброс "
   "(активный низкий уровень); S и R никогда не активируются одновременно.",
   ff_code("D", "rising", [("S", "set", "sync", "low"), ("R", "reset", "sync", "low")], notq=True, name="d_ff_sr"),
   figures=[fig("ch07_ex3")], explanation="Синхронные входы проверяются внутри ветви фронта и не входят в список чувствительности.")
ex("ch07_ex4", 7, T7, "Упр. 7.4. D-триггер: одновременные S и R → переключение",
   "Реализуйте поведенческую модель D-триггера (рисунок). Входы S и R – асинхронные входы установки и сброса "
   "с активным низким уровнем. Если S и R активированы одновременно, выход триггера переключается.",
   f"{LIB}\n\n" + entity("d_ff_sr", [(["D", "S", "R", "CLK"], "in", "std_logic"), (["Q", "NOTQ"], "out", "std_logic")]) +
   "\n\narchitecture behav of d_ff_sr is\n    signal q_tmp : std_logic;\nbegin\n"
   "    ff_proc: process(CLK, S, R)\n    begin\n"
   "        if (S = '0' and R = '0') then\n            q_tmp <= not q_tmp;\n"
   "        elsif (S = '0') then\n            q_tmp <= '1';\n"
   "        elsif (R = '0') then\n            q_tmp <= '0';\n"
   "        elsif (rising_edge(CLK)) then\n            q_tmp <= D;\n        end if;\n"
   "    end process ff_proc;\n    Q <= q_tmp;\n    NOTQ <= not q_tmp;\nend behav;",
   figures=[fig("ch07_ex4")], difficulty=3,
   explanation="Случай одновременной активации проверяется первым; для чтения выхода используется промежуточный сигнал q_tmp.")
T_BEHAV = (f"{LIB}\n\n" + entity("t_ff_sr", [(["T", "S", "R", "CLK"], "in", "std_logic"), (["Q", "NOTQ"], "out", "std_logic")]) +
           "\n\narchitecture behav of t_ff_sr is\n    signal q_tmp : std_logic;\nbegin\n"
           "    ff_proc: process(CLK, S, R)\n    begin\n"
           "        if (S = '0') then\n            q_tmp <= '1';\n"
           "        elsif (R = '0') then\n            q_tmp <= '0';\n"
           "        elsif (rising_edge(CLK)) then\n            if (T = '1') then\n                q_tmp <= not q_tmp;\n"
           "            end if;\n        end if;\n    end process ff_proc;\n    Q <= q_tmp;\n    NOTQ <= not q_tmp;\nend behav;")
ex("ch07_ex5", 7, T7, "Упр. 7.5. T-триггер: уравнение и поведение",
   "Реализуйте модель T-триггера (рисунок). Входы S и R – асинхронные установка и сброс с активным низким "
   "уровнем, никогда не активируются одновременно. Реализуйте триггер сначала через уравнение выхода "
   "(Q+ = T xor Q), затем поведенческим описанием выхода.",
   variants(("уравнение выхода", ff_code("T", "rising", SR_LOW, notq=True, name="t_ff_sr")),
            ("поведенческое описание", T_BEHAV)), figures=[fig("ch07_ex5")], difficulty=3)
ex("ch07_ex6", 7, T7, "Упр. 7.6. T-триггер с асинхронными S и R",
   "Реализуйте поведенческую модель T-триггера (рисунок). Входы S и R – асинхронные установка и сброс с "
   "активным низким уровнем; S и R никогда не активируются одновременно.",
   T_BEHAV, figures=[fig("ch07_ex6")])

# ================================================================ Глава 8
T8 = "Конечные автоматы"
EX8_1 = """library IEEE;
use IEEE.std_logic_1164.all;
entity fsm is
   port ( X,CLK : in  std_logic;
          RESET : in  std_logic;
          Z1,Z2 : out std_logic;
end fsm;
architecture fsm of fsm is
   type state_type is (A,B,C);
   signal PS,NS : state_type;
begin
   sync_proc: process(CLK,NS,RESET)
   begin
      if (RESET = '0') then PS <= C;
      elsif (rising_edge(CLK)) then PS <= NS;
      end if;
   end process sync_proc;

   comb_proc: process(PS,X)
   begin
      case PS is
         Z1 <= '0'; Z2 <= '0';
         when A =>
            Z1 <= '0';
            if (X='0') then NS<=A; Z2<='1';
            else NS <= B; Z2 <= '0';
            end if;
         when B =>
            Z1 <= '1';
            if (X='0') then NS<=A; Z2<='0';
            else NS <= C; Z2 <= '1';
            end if;
         when C =>
            Z1 <= '1';
            if (X='0') then NS<=B; Z2<='1';
            else NS <= A; Z2 <= '0';
            end if;
         when others =>
            Z1 <= '1'; NS<=A; Z2<='0';
      end case;
   end process comb_proc;
end fsm;"""
FSM_1_TABLE = ("Состояния A, B, C; асинхронный сброс RESET = '0' переводит автомат в C. Z1 зависит только от "
               "состояния (выход Мура), Z2 – от состояния и входа X (выход Мили).\n"
               "A (Z1=0): X=0 → A, Z2=1; X=1 → B, Z2=0\n"
               "B (Z1=1): X=0 → A, Z2=0; X=1 → C, Z2=1\n"
               "C (Z1=1): X=0 → B, Z2=1; X=1 → A, Z2=0\n"
               "Легенда: в кружке – имя состояния/Z1, на дугах – X/Z2.")
ex("ch08_ex1", 8, T8, "Упр. 8.1. Диаграмма состояний по коду (A, B, C)",
   "Нарисуйте диаграмму состояний, соответствующую коду. Приведите легенду и промаркируйте все элементы.",
   FSM_1_TABLE, qtype="open", code=EX8_1,
   answer_figures=["ch08_ex1_sol"],
   explanation="В коде книги есть синтаксические ошибки: "
               "не закрыт список портов «Z1,Z2 : out std_logic);», а присваивания по умолчанию стоят внутри case "
               "до первой ветви when (их нужно вынести перед case).")
EX8_3 = """library IEEE;
use IEEE.std_logic_1164.all;
entity fsmx is
    port ( BUM1,BUM2 : in  std_logic;
                 CLK : in  std_logic;
            TOUT,CTA : out std_logic);
end fsmx;
architecture my_fsmx of fsmx is
   type state_type is (S1,S2,S3);
   signal PS,NS : state_type;
begin
   sync_p: process (CLK,NS)
   begin
      if (rising_edge(CLK)) then
         PS <= NS;
      end if;
   end process sync_p;

   comb_p: process (CLK,BUM1,BUM2)
   begin
      case PS is
         when S1 =>
            CTA <= '0';
            if (BUM1 ='0') then
               TOUT <='0';
               NS <= S1;
            elsif (BUM1 ='1') then
               TOUT <='1';
               NS <= S2;
            end if;
         when S2 =>
            CTA <= '0';
            TOUT <='0';
            NS <= S3;
         when S3 =>
            CTA <='1';
            TOUT <='0';
            if (BUM2 ='1') then
               NS <= S1;
            elsif (BUM2 ='0') then
               NS <= S2;
            end if;
         when others => CTA <='0';
                        TOUT <='0';
                        NS <= S1;
      end case;
   end process comb_p;
end my_fsmx;"""
ex("ch08_ex3", 8, T8, "Упр. 8.3. Диаграмма состояний по коду (fsmx)",
   "Нарисуйте диаграмму состояний, соответствующую коду. Приведите легенду и подпишите все элементы диаграммы.",
   "Состояния S1, S2, S3, сброса нет. CTA – выход Мура, TOUT – выход Мили.\n"
   "S1 (CTA=0): BUM1=0 → S1, TOUT=0; BUM1=1 → S2, TOUT=1\n"
   "S2 (CTA=0): безусловно → S3, TOUT=0\n"
   "S3 (CTA=1): BUM2=1 → S1, TOUT=0; BUM2=0 → S2, TOUT=0\n"
   "Легенда: в кружке – имя состояния/CTA, на дугах – вход/TOUT.",
   qtype="open", code=EX8_3,
   answer_figures=["ch08_ex3_sol"],
   explanation="В списке чувствительности comb_p вместо PS указан "
               "CLK – это ошибка: комбинационный процесс должен реагировать на PS, BUM1, BUM2.")
EX8_5 = """library IEEE;
use IEEE.std_logic_1164.all;
entity fsm is
port (     X,CLK : in  std_logic;
           RESET : in  std_logic;
           Z1,Z2 : out std_logic;
               Y : out std_logic_vector(2 downto 0));
end fsm;
architecture my_fsm of fsm is
   type state_type is (A,B,C);
   attribute ENUM_ENCODING: STRING;
   attribute ENUM_ENCODING of state_type: type is "001 010 100";
   signal PS,NS : state_type;
begin
sync_proc: process(CLK,NS,RESET)
   begin
     if (RESET = '0') then PS <= C;
     elsif (rising_edge(CLK)) then PS <= NS;
     end if;
   end process sync_proc;

comb_proc: process(PS,X)
   begin
     case PS is
        when A =>
           Z1 <= '0';
           if (X = '0') then NS <= A; Z2 <= '1';
           else NS <= B; Z2 <= '0';
           end if;
        when B =>
           Z1 <= '1';
           if (X = '0') then NS <= A; Z2 <= '0';
           else NS <= C; Z2 <= '1';
           end if;
        when C =>
           Z1 <= '1';
           if (X = '0') then NS <= B; Z2 <= '1';
           else NS <= A; Z2 <= '0';
           end if;
        when others =>
           Z1 <= '1'; NS <= A; Z2 <= '0';
     end case;
   end process comb_proc;
   with PS select
      Y <= "001" when A,
           "010" when B,
           "100" when C,
           "001" when others;
end my_fsm;"""
ex("ch08_ex5", 8, T8, "Упр. 8.5. Диаграмма состояний по коду с кодированием",
   "Нарисуйте диаграмму состояний для кода. Выходы Y – переменные состояния. Опишите легенду, обозначьте "
   "состояния переменными состояния и их символическими эквивалентами.",
   "A = \"001\", B = \"010\", C = \"100\" (one-hot); RESET = '0' → C (\"100\").\n"
   "A/001 (Z1=0): X=0 → A, Z2=1; X=1 → B, Z2=0\n"
   "B/010 (Z1=1): X=0 → A, Z2=0; X=1 → C, Z2=1\n"
   "C/100 (Z1=1): X=0 → B, Z2=1; X=1 → A, Z2=0\n"
   "Легенда: в кружке – символ/код Y и Z1, на дугах – X/Z2.",
   qtype="open", code=EX8_5, answer_figures=["ch08_ex5_sol"])
EX8_7 = """library IEEE;
use IEEE.std_logic_1164.all;
entity fsm is
    Port ( CLK,CLR,SET,X1,X2 : in  std_logic;
                       Z1,Z2 : out std_logic);
end fsm;
architecture my_fsm of fsm is
   type state_type is (sA,sB,sC,sD);
   attribute ENUM_ENCODING: STRING;
   attribute ENUM_ENCODING of state_type: type
       is "1000 0100 0010 0001";
   signal PS,NS : state_type;
begin
   sync_p: process (CLK,NS,CLR,SET)
   begin
      if (CLR = '1' and SET = '0') then
         PS <= sA;
      elsif (CLR = '0' and SET = '1') then
         PS <= sD;
      elsif (rising_edge(CLK)) then
         PS <= NS;
      end if;
   end process sync_p;

   comb_p: process (X1,X2,PS)
   begin
      case PS is
         when sA =>
            if ( X1 = '1') then
               Z1 <= '0'; Z2 <= '0';
               NS <= sA;
            else
               Z1 <= '0'; Z2 <= '0';
               NS <= sB;
            end if;
         when sB =>
            if ( X2 = '1') then
               Z1 <= '1'; Z2 <= '1';
               NS <= sC;
            else
               Z1 <= '1'; Z2 <= '0';
               NS <= sB;
            end if;
         when sC =>
            if ( X2 = '1') then
               Z1 <= '0'; Z2 <= '0';
               NS <= sB;
            else
               Z1 <= '0'; Z2 <= '1';
               NS <= sC;
            end if;
         when sD =>
               if ( X1 = '1') then
               Z1 <= '1'; Z2 <= '1';
               NS <= sD;
            else
               Z1 <= '1'; Z2 <= '1';
               NS <= sC;
            end if;
      end case;
   end process comb_p;
end my_fsm;"""
ex("ch08_ex7", 8, T8, "Упр. 8.7. Диаграмма состояний и тип автомата",
   "Нарисуйте диаграмму состояний, соответствующую модели, и определите, является ли FSM автоматом Мили или Мура.",
   "Кодирование: sA=1000, sB=0100, sC=0010, sD=0001. CLR=1,SET=0 → sA; CLR=0,SET=1 → sD (асинхронно).\n"
   "sA: X1=1 → sA, Z1Z2=00; X1=0 → sB, 00\n"
   "sB: X2=1 → sC, 11; X2=0 → sB, 10\n"
   "sC: X2=1 → sB, 00; X2=0 → sC, 01\n"
   "sD: X1=1 → sD, 11; X1=0 → sC, 11\n"
   "Это автомат Мили: выход Z2 (в состояниях sB, sC) зависит не только от состояния, но и от входа X2.",
   qtype="open", code=EX8_7, difficulty=3, answer_figures=["ch08_ex7_sol"])

FSM_TASK = ("Разработайте код поведенческой модели на языке VHDL для диаграммы состояний на рисунке. "
            "Переменные состояния должны быть закодированы {how} и представлены в качестве выходов FSM.")
for num, how in [(2, "в виде списка"), (4, None), (6, "в виде списка"), (8, "в виде списка"), (9, "в виде списка"),
                 (10, "в виде списка"), (12, "как указано на диаграмме"), (13, "как указано на диаграмме"),
                 (14, "как указано на диаграмме")]:
    text = FSM_TASK.format(how=how) if how else "Разработайте код поведенческой модели на языке VHDL для диаграммы состояний на рисунке."
    sol = BOOK[f"ch08_ex{num}"]
    if not sol.startswith("LIBRARY"):
        sol = "LIBRARY IEEE;\nUSE IEEE.STD_LOGIC_1164.ALL;\n\n" + sol
    ex(f"ch08_ex{num}", 8, T8, f"Упр. 8.{num}. Код FSM по диаграмме состояний", text, sol,
       figures=[fig(f"ch08_ex{num}")], difficulty=3, explanation="Эталон – решение из приложения В книги.")

ex("ch08_ex11", 8, T8, "Упр. 8.11. Код FSM по диаграмме состояний",
   FSM_TASK.format(how="как указано на диаграмме"),
   """LIBRARY IEEE;
USE IEEE.STD_LOGIC_1164.ALL;

ENTITY Exercise_8_11 IS
    PORT(
        CLK : IN  STD_LOGIC;
        X   : IN  STD_LOGIC_VECTOR(1 TO 2);
        Y   : OUT STD_LOGIC_VECTOR(1 TO 3);
        Z   : OUT STD_LOGIC);
END Exercise_8_11;

ARCHITECTURE Exercise_8_11_arc OF Exercise_8_11 IS
    TYPE STATE_TYPE IS (ST001,ST010,ST100);
    SIGNAL PS,NS : STATE_TYPE;
BEGIN
    sync_process: PROCESS(CLK) IS
    BEGIN
        IF(RISING_EDGE(CLK)) THEN
            PS <= NS;
        END IF;
    END PROCESS sync_process;

    comb_process: PROCESS(X,PS) IS
    BEGIN
        Z <= '0';
        CASE (PS) IS
            WHEN ST001 =>
                Z <= '1';
                IF ( X(1) = '0' ) THEN
                    NS <= ST010;
                ELSE
                    NS <= ST100;
                END IF;
            WHEN ST010 =>
                Z <= '0';
                IF ( X(1) = '1' ) THEN
                    NS <= ST010;
                ELSE
                    NS <= ST100;
                END IF;
            WHEN ST100 =>
                IF ( X(2) = '1' ) THEN
                    Z <= '1';
                    NS <= ST100;
                ELSE
                    Z <= '0';
                    NS <= ST001;
                END IF;
            WHEN OTHERS =>
                Z <= '0';
                NS <= ST001;
        END CASE;
    END PROCESS comb_process;

    WITH PS SELECT
        Y <= "001" WHEN ST001,
             "010" WHEN ST010,
             "100" WHEN ST100,
             "001" WHEN OTHERS;
END Exercise_8_11_arc;""",
   figures=[fig("ch08_ex11")], difficulty=3,
   explanation="В приложении книги для этого упражнения ошибочно повторено решение упр. 8.10; эталон составлен по "
               "диаграмме: (a) X1'/Z → (b), X1/Z → (c); (b) X1/Z' – петля, X1'/Z' → (c); (c) X2/Z – петля, "
               "X2'/Z' → (a). Подпись «-/Z» в середине рисунка не относится ни к одной дуге.")

# ================================================================ Глава 9
T9 = "Структурное моделирование"
EX9_1 = """library IEEE;
use IEEE.std_logic_1164.all;
entity ckt1 is
    Port ( EN1, EN2 : in  std_logic;
                CLK : in  std_logic;
                  Z : out std_logic);
end ckt1;
architecture arch of ckt1 is
    component T_FF
        port ( T,CLK : in  std_logic;
                   Q : out std_logic);
    end component;
    signal t_in, t1_s, t2_s : std_logic;
begin
    t1 : T_FF
    port map (T => t_in,
            CLK => CLK,
              Q => t1_s );
    t2 : T_FF
    port map (T => t1_s,
            CLK => CLK,
              Q => t2_s );
    Z <= t2_s OR t1_s;
    t_in <= EN1 AND EN2;
end arch;"""
ex("ch09_ex1", 9, T9, "Упр. 9.1. Блок-схема по структурному коду (ckt1)",
   "Разработайте (опишите) блок-схему цифровой схемы, представленной кодом.",
   "Внешний блок ckt1 с входами EN1, EN2, CLK и выходом Z. Внутри: элемент И (EN1, EN2) → сигнал t_in → вход T "
   "триггера t1; выход t1 (t1_s) → вход T триггера t2; оба T-триггера тактируются общим CLK; элемент ИЛИ "
   "объединяет t1_s и t2_s и формирует Z.", qtype="open", code=EX9_1,
   answer_figures=["ch09_ex1_sol"])
EX9_2 = """library IEEE;
use IEEE.std_logic_1164.all;
entity ckt is
    port ( A,B : in  std_logic;
             C : out std_logic);
end ckt;
architecture my_ckt of ckt is
    component bb1
        port (D,E : in  std_logic;
            F,G,H : out std_logic);
    end component;
    component bb2
        port ( L,M,N : in  std_logic;
                   P : out std_logic);
    end component;
    signal x1,x2,x3 : std_logic;
begin
    b1: bb1
    port map ( D => A, E => B, F => x1, G => x2, H => x3);
    b2: bb2
    port map ( L => x1, M => x2, N => x3, P => C);
end my_ckt;"""
ex("ch09_ex2", 9, T9, "Упр. 9.2. Блок-схема по структурному коду (ckt)",
   "Разработайте (опишите) блок-схему цифровой схемы, представленной кодом.",
   "Внешний блок ckt (входы A, B; выход C) содержит два блока: b1 типа bb1 – входы D←A, E←B, выходы F, G, H "
   "соединены сигналами x1, x2, x3 со входами L, M, N блока b2 типа bb2; выход P блока b2 – выход C.",
   qtype="open", code=EX9_2, answer_figures=["ch09_ex2_sol"])
for letter, descr in [("a", "F = A·B̅ + A̅·C̅"), ("b", "дешифратор 3:8 и 4-входовый ИЛИ: F = m0 + m1 + m3 + m4"),
                      ("c", "F = A·C + C̅·B̅"), ("d", "F = A̅·C̅ + A·B (элементы И-НЕ и ИЛИ с инверсными входами)")]:
    ex(f"ch09_ex3{letter}", 9, T9, f"Упр. 9.3{letter}. Структурная модель по схеме",
       "Разработайте структурную модель на VHDL для схемы на рисунке (используйте компоненты базовых элементов).",
       BOOK[f"ch09_ex3{letter}"], figures=[fig(f"ch09_ex3{letter}")], difficulty=3,
       explanation=f"Схема реализует {descr}. Эталон – решение из приложения В"
                   + (" (исправлен диапазон outs(0 TO 7))." if letter == "b" else "."))

# ================================================================ Глава 10
T10 = "Регистры и RTL"
COMPONENTS = "-" * 35 + "\n" + BOOK["ch10_components"]
for num in range(1, 7):
    ex(f"ch10_ex{num}", 10, T10, f"Упр. 10.{num}. RTL-модель по схеме (рис. 10.{num})",
       f"Разработайте модель на VHDL, которая реализует схему на рис. 10.{num}.",
       BOOK[f"ch10_ex{num}"], figures=[fig(f"ch10_ex{num}")], difficulty=3,
       explanation="Эталон – решение из приложения В; используемые компоненты (mux2i1o8w, mux4i1o8w, decoder1to2, "
                   "reg8) описаны так:\n\n" + COMPONENTS)
