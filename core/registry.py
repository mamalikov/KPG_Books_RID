"""Реестр шаблонов заданий и механизм генерации вариантов.

Шаблон = неизменяемая часть (формулировка, тема, тип) + пространство
параметров (вариативная часть) + функция build(params, rng), которая по
набору параметров строит конкретный вариант: текст, код, варианты ответа,
правильный ответ и пояснение.
"""
import hashlib
import itertools
import json
import math
import random

QTYPES = {
    "single": "Выбор одного ответа",
    "multi": "Выбор нескольких ответов",
    "truefalse": "Верно / неверно",
    "short": "Краткий ответ (ввод)",
    "open": "Открытый вопрос",
    "code": "Написание кода",
}
CHOICE_TYPES = ("single", "multi", "truefalse")

CHAPTERS = {
    1: "Введение в VHDL",
    2: "Инварианты VHDL",
    3: "Основные сущности при проектировании",
    4: "Парадигма программирования: параллельные операторы",
    5: "Стандартные модели: поведенческий стиль",
    6: "Операторы",
    7: "Последовательностные схемы",
    8: "Конечные автоматы",
    9: "Структурное моделирование",
    10: "Регистры и уровень регистровых передач",
    11: "Объекты данных",
    12: "Циклы",
    13: "Стандартные цифровые схемы",
}

SOURCES = {
    "book_q": "Книга: контрольные вопросы",
    "book_ex": "Книга: упражнения",
    "book_based": "На основе примеров и листингов книги",
    "author": "Авторское (по материалам книги)",
}

REGISTRY = {}

_EXACT_COUNT_LIMIT = 300_000


class BuildError(Exception):
    pass


class Template:
    def __init__(self, id, chapter, topic, qtype, title, text, build, space=None,
                 source="author", difficulty=1, filter=None, n_options=4):
        if qtype not in QTYPES:
            raise ValueError(f"{id}: неизвестный тип {qtype}")
        self.id = id
        self.chapter = chapter
        self.topic = topic
        self.qtype = qtype
        self.title = title
        self.text = text
        self.build = build
        self.space = dict(space or {})
        self.keys = list(self.space)
        self.values = [list(v) for v in self.space.values()]
        self.radix = [len(v) for v in self.values]
        self.total = math.prod(self.radix) if self.radix else 1
        self.source = source
        self.difficulty = difficulty
        self.filter = filter
        self.n_options = n_options
        self._size = None

    # ---------- пространство параметров ----------
    def decode(self, index):
        params = {}
        for key, vals, r in zip(reversed(self.keys), reversed(self.values), reversed(self.radix)):
            index, rem = divmod(index, r)
            params[key] = vals[rem]
        return {k: params[k] for k in self.keys}

    def _ok(self, params):
        return self.filter is None or self.filter(params)

    def size(self):
        """(число вариантов, точное ли значение)."""
        if self._size is None:
            if self.filter is None:
                self._size = (self.total, True)
            elif self.total <= _EXACT_COUNT_LIMIT:
                n = sum(1 for i in range(self.total) if self._ok(self.decode(i)))
                self._size = (n, True)
            else:
                rng = random.Random(1)
                probe = 20000
                hits = sum(1 for _ in range(probe) if self._ok(self.decode(rng.randrange(self.total))))
                self._size = (int(self.total * hits / probe), False)
        return self._size

    def iter_params(self, cap=None):
        """Детерминированный перебор: все пространство или выборка из cap наборов."""
        if cap is None or self.total <= cap:
            for i in range(self.total):
                p = self.decode(i)
                if self._ok(p):
                    yield p
            return
        rng = random.Random(f"enum:{self.id}")
        seen = set()
        produced = 0
        attempts = 0
        while produced < cap and attempts < cap * 20:
            attempts += 1
            i = rng.randrange(self.total)
            if i in seen:
                continue
            seen.add(i)
            p = self.decode(i)
            if self._ok(p):
                produced += 1
                yield p

    def random_params(self, rng):
        for _ in range(2000):
            p = self.decode(rng.randrange(self.total))
            if self._ok(p):
                return p
        raise BuildError(f"{self.id}: не удалось подобрать параметры")

    def describe_space(self):
        out = []
        for k, vals in zip(self.keys, self.values):
            shown = [_short(v) for v in vals[:8]]
            out.append({"name": k, "count": len(vals),
                        "values": shown + (["…"] if len(vals) > 8 else [])})
        return out

    # ---------- построение варианта ----------
    def make(self, params):
        key = self.id + json.dumps(params, sort_keys=True, ensure_ascii=False, default=str)
        seed = int(hashlib.md5(key.encode("utf-8")).hexdigest()[:12], 16)
        rng = random.Random(seed)
        r = self.build(params, rng)
        return finalize(self, params, r, rng)

    def sample(self, rng):
        return self.make(self.random_params(rng))

    def meta(self):
        size, exact = self.size()
        return {
            "id": self.id, "chapter": self.chapter, "chapter_title": CHAPTERS.get(self.chapter, ""),
            "topic": self.topic, "qtype": self.qtype, "qtype_title": QTYPES[self.qtype],
            "title": self.title, "text": self.text, "source": self.source,
            "source_title": SOURCES.get(self.source, self.source),
            "difficulty": self.difficulty, "space": self.describe_space(),
            "space_size": size, "space_exact": exact,
        }


def _short(v):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str)
    return s if len(s) <= 40 else s[:37] + "…"


def finalize(t, params, r, rng):
    qtype = r.get("qtype", t.qtype)
    v = {
        "template_id": t.id, "chapter": t.chapter, "topic": t.topic, "qtype": qtype,
        "difficulty": t.difficulty, "title": t.title,
        "question": r["question"].strip(),
        "code": (r.get("code") or "").rstrip() or None,
        "figures": r.get("figures", []), "answer_figures": r.get("answer_figures", []),
        "options": [], "correct": [], "options_code": bool(r.get("options_code")),
        "answer": "", "explanation": (r.get("explanation") or "").strip(),
        "accept": [], "params": params,
    }
    if qtype == "truefalse":
        v["options"] = ["Верно", "Неверно"]
        v["correct"] = [0 if r["truth"] else 1]
        v["answer"] = v["options"][v["correct"][0]]
    elif qtype in ("single", "multi"):
        correct = [str(c) for c in _as_list(r["correct"])]
        distract = []
        for d in r.get("distractors", []):
            d = str(d)
            if d not in correct and d not in distract:
                distract.append(d)
        n = r.get("n_options", t.n_options)
        need = max(n - len(correct), 1 if qtype == "single" else 0)
        if qtype == "single" and len(distract) < 1:
            raise BuildError(f"{t.id}: нет дистракторов для {params}")
        distract = distract[:need]
        opts = correct + distract
        if not r.get("keep_order"):
            rng.shuffle(opts)
        v["options"] = opts
        v["correct"] = sorted(opts.index(c) for c in correct)
        v["answer"] = "; ".join(correct)
    elif qtype == "short":
        v["answer"] = str(r["answer"])
        v["accept"] = [normalize_answer(a) for a in _as_list(r.get("accept") or r["answer"])]
    else:
        v["answer"] = r["answer"].rstrip()
    v["uid"] = hashlib.sha1(json.dumps(
        [t.id, v["question"], v["code"], sorted(v["options"]), v["answer"]],
        ensure_ascii=False).encode("utf-8")).hexdigest()
    return v


def _as_list(x):
    return list(x) if isinstance(x, (list, tuple)) else [x]


def normalize_answer(s):
    s = str(s).strip().lower().replace("\u0451", "е").replace(",", ".")
    s = s.replace('"', "").replace("'", "")
    return " ".join(s.split())


def template(**meta):
    """Декоратор регистрации шаблона."""
    def deco(fn):
        t = Template(build=fn, **meta)
        if t.id in REGISTRY:
            raise ValueError(f"Повторный id шаблона: {t.id}")
        REGISTRY[t.id] = t
        return fn
    return deco


def register_static(id, chapter, topic, qtype, title, question, answer,
                    source="book_q", difficulty=1, code=None, figures=None, explanation="",
                    answer_figures=None):
    """Шаблон без вариативной части (вопрос/упражнение из книги)."""
    def build(_p, _rng):
        return {"question": question, "answer": answer, "code": code, "figures": figures or [],
                "answer_figures": answer_figures or [], "explanation": explanation}
    t = Template(id=id, chapter=chapter, topic=topic, qtype=qtype, title=title,
                 text=question, build=build, source=source, difficulty=difficulty)
    if t.id in REGISTRY:
        raise ValueError(f"Повторный id шаблона: {t.id}")
    REGISTRY[t.id] = t
    return t


# ---------- выборка шаблонов и генерация теста ----------
def select_templates(chapters=None, topics=None, ids=None, qtypes=None, sources=None,
                     max_difficulty=None):
    out = []
    for t in REGISTRY.values():
        if ids and t.id not in ids:
            continue
        if chapters and t.chapter not in chapters:
            continue
        if topics and t.topic not in topics:
            continue
        if qtypes and t.qtype not in qtypes:
            continue
        if sources and t.source not in sources:
            continue
        if max_difficulty and t.difficulty > max_difficulty:
            continue
        out.append(t)
    return out


def generate_test(templates, total=None, per_template=None, seed=None):
    """Генерирует набор различных вариантов по выбранным шаблонам."""
    rng = random.Random(seed)
    templates = list(templates)
    rng.shuffle(templates)
    result, seen = [], set()

    def try_add(t):
        for _ in range(30):
            v = t.sample(rng)
            if v["uid"] not in seen:
                seen.add(v["uid"])
                result.append(v)
                return True
        return False

    if per_template:
        for t in templates:
            for _ in range(per_template):
                if not try_add(t):
                    break
    else:
        total = total or 10
        exhausted = set()
        while len(result) < total and len(exhausted) < len(templates):
            progressed = False
            for t in templates:
                if len(result) >= total:
                    break
                if t.id in exhausted:
                    continue
                if try_add(t):
                    progressed = True
                else:
                    exhausted.add(t.id)
            if not progressed:
                break
    return result


def topics_by_chapter():
    res = {}
    for t in REGISTRY.values():
        res.setdefault(t.chapter, set()).add(t.topic)
    return {ch: sorted(v) for ch, v in sorted(res.items())}


def all_combinations(seq, k):
    return list(itertools.combinations(seq, k))
