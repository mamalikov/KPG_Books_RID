"""Проверка всех шаблонов: каждый строит варианты без ошибок, ответы согласованы с вариантами.

Запуск: python tools/smoke_test.py [число_выборок_на_шаблон]
"""
import os
import random
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tasks  # noqa: E402,F401
from core.registry import CHOICE_TYPES, REGISTRY  # noqa: E402


def check(v):
    problems = []
    if not v["question"]:
        problems.append("пустой вопрос")
    if v["qtype"] in CHOICE_TYPES:
        if len(v["options"]) < 2:
            problems.append(f"мало вариантов: {v['options']}")
        if not v["correct"]:
            problems.append("нет правильного ответа")
        if len(set(v["options"])) != len(v["options"]):
            problems.append("повтор вариантов")
        if v["qtype"] == "single" and len(v["correct"]) != 1:
            problems.append("single с несколькими верными")
    elif not v["answer"]:
        problems.append("пустой ответ")
    return problems


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    rng = random.Random(0)
    errors = 0
    t0 = time.time()
    for t in REGISTRY.values():
        size, _ = t.size()
        k = min(n, size)
        try:
            for i, p in enumerate(t.iter_params(cap=k)):
                v = t.make(p)
                pr = check(v)
                if pr:
                    errors += 1
                    print(f"[{t.id}] {p}: {pr}")
                    break
            t.sample(rng)
        except Exception:
            errors += 1
            print(f"[{t.id}] исключение:")
            traceback.print_exc()
    total = sum(t.size()[0] for t in REGISTRY.values())
    print(f"шаблонов: {len(REGISTRY)}, оценка числа вариантов: {total}, ошибок: {errors}, {time.time() - t0:.1f} c")


if __name__ == "__main__":
    main()
