"""Сборка баз данных.

db/templates.db – уникальные шаблоны заданий (главы, темы, описание вариативной части, пример).
db/variants.db  – сгенерированные варианты заданий с готовыми ответами.

Запуск:
    python build_db.py                 # шаблоны + все варианты (полный перебор пространств параметров)
    python build_db.py --cap 5000      # не больше 5000 наборов параметров на шаблон (быстрее, меньше файл)
    python build_db.py --only templates

Разные наборы параметров иногда дают одинаковое задание (например, параметр влияет только на выбор
неверных вариантов ответа, а выпадает тот же набор). Такие повторы в variants.db не попадают: вариант
определяется содержимым (uid), а templates.db хранит и число наборов параметров, и число уникальных вариантов.
"""
import argparse
import json
import os
import sqlite3
import time

import tasks  # noqa: F401
from core.registry import CHAPTERS, QTYPES, REGISTRY, SOURCES

ROOT = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(ROOT, "db")
TEMPLATES_DB = os.path.join(DB_DIR, "templates.db")
VARIANTS_DB = os.path.join(DB_DIR, "variants.db")

J = lambda x: json.dumps(x, ensure_ascii=False, default=str)


def build_templates():
    if os.path.exists(TEMPLATES_DB):
        os.remove(TEMPLATES_DB)
    con = sqlite3.connect(TEMPLATES_DB)
    con.executescript("""
        CREATE TABLE chapters (id INTEGER PRIMARY KEY, title TEXT NOT NULL);
        CREATE TABLE qtypes (id TEXT PRIMARY KEY, title TEXT NOT NULL);
        CREATE TABLE sources (id TEXT PRIMARY KEY, title TEXT NOT NULL);
        CREATE TABLE topics (id INTEGER PRIMARY KEY AUTOINCREMENT, chapter INTEGER REFERENCES chapters(id),
                             name TEXT NOT NULL, UNIQUE (chapter, name));
        CREATE TABLE templates (
            id TEXT PRIMARY KEY, chapter INTEGER REFERENCES chapters(id), topic TEXT NOT NULL,
            qtype TEXT REFERENCES qtypes(id), source TEXT REFERENCES sources(id), difficulty INTEGER,
            title TEXT NOT NULL, text TEXT NOT NULL,
            space_json TEXT NOT NULL,      -- описание вариативной части: параметры и их значения
            space_size INTEGER NOT NULL,   -- число наборов параметров
            space_exact INTEGER NOT NULL,  -- 1, если число наборов посчитано точно
            variants_count INTEGER,        -- число уникальных вариантов в variants.db
            variants_complete INTEGER,     -- 1, если перебраны все наборы параметров
            example_json TEXT NOT NULL     -- пример сгенерированного варианта
        );
        CREATE INDEX ix_t_chapter ON templates(chapter);
        CREATE INDEX ix_t_topic ON templates(topic);
    """)
    con.executemany("INSERT INTO chapters VALUES (?, ?)", CHAPTERS.items())
    con.executemany("INSERT INTO qtypes VALUES (?, ?)", QTYPES.items())
    con.executemany("INSERT INTO sources VALUES (?, ?)", SOURCES.items())
    for t in REGISTRY.values():
        con.execute("INSERT OR IGNORE INTO topics (chapter, name) VALUES (?, ?)", (t.chapter, t.topic))
        m = t.meta()
        example = t.make(next(t.iter_params(cap=1)))
        con.execute("INSERT INTO templates VALUES (?,?,?,?,?,?,?,?,?,?,?,NULL,NULL,?)",
                    (t.id, t.chapter, t.topic, t.qtype, t.source, t.difficulty, t.title, t.text,
                     J(m["space"]), m["space_size"], int(m["space_exact"]), J(example)))
    con.commit()
    n = con.execute("SELECT count(*) FROM templates").fetchone()[0]
    con.close()
    print(f"templates.db: {n} шаблонов")


def build_variants(cap):
    if os.path.exists(VARIANTS_DB):
        os.remove(VARIANTS_DB)
    con = sqlite3.connect(VARIANTS_DB)
    con.executescript("""
        PRAGMA journal_mode = OFF;
        PRAGMA synchronous = OFF;
        CREATE TABLE variants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT UNIQUE NOT NULL,
            template_id TEXT NOT NULL, chapter INTEGER NOT NULL, topic TEXT NOT NULL,
            qtype TEXT NOT NULL, difficulty INTEGER, title TEXT,
            question TEXT NOT NULL, code TEXT,
            figures_json TEXT, answer_figures_json TEXT,
            options_json TEXT,       -- варианты ответа (для тестовых заданий)
            correct_json TEXT,       -- индексы правильных вариантов
            options_code INTEGER,
            answer TEXT NOT NULL,    -- готовый ответ (текст/код)
            accept_json TEXT,        -- допустимые формы краткого ответа
            explanation TEXT,
            params_json TEXT         -- значения вариативной части
        );
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
    """)
    t0 = time.time()
    total = 0
    counts = {}
    for t in REGISTRY.values():
        rows = []
        before = con.total_changes
        for p in t.iter_params(cap=cap or None):
            v = t.make(p)
            rows.append((v["uid"], v["template_id"], v["chapter"], v["topic"], v["qtype"], v["difficulty"],
                         v["title"], v["question"], v["code"], J(v["figures"]), J(v["answer_figures"]),
                         J(v["options"]), J(v["correct"]), int(v["options_code"]), v["answer"], J(v["accept"]),
                         v["explanation"], J(v["params"])))
        con.executemany("""INSERT OR IGNORE INTO variants (uid, template_id, chapter, topic, qtype, difficulty,
                           title, question, code, figures_json, answer_figures_json, options_json, correct_json,
                           options_code, answer, accept_json, explanation, params_json)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", rows)
        total += len(rows)
        counts[t.id] = (con.total_changes - before, not cap or t.total <= cap)
    con.executescript("""
        CREATE INDEX ix_v_template ON variants(template_id);
        CREATE INDEX ix_v_chapter ON variants(chapter);
        CREATE INDEX ix_v_topic ON variants(topic);
        CREATE INDEX ix_v_qtype ON variants(qtype);
    """)
    n = con.execute("SELECT count(*) FROM variants").fetchone()[0]
    con.executemany("INSERT INTO meta VALUES (?, ?)",
                    [("cap", str(cap)), ("built", time.strftime("%Y-%m-%d %H:%M:%S")), ("count", str(n))])
    con.commit()
    con.execute("VACUUM")
    con.close()
    size = os.path.getsize(VARIANTS_DB) / 2 ** 20
    print(f"variants.db: {n} уникальных вариантов (наборов параметров {total}), {size:.1f} МБ, {time.time() - t0:.0f} c")
    if os.path.exists(TEMPLATES_DB):
        tcon = sqlite3.connect(TEMPLATES_DB)
        tcon.executemany("UPDATE templates SET variants_count = ?, variants_complete = ? WHERE id = ?",
                         [(c, int(full), tid) for tid, (c, full) in counts.items()])
        tcon.commit()
        tcon.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cap", type=int, default=0,
                    help="максимум наборов параметров на шаблон (0 – полный перебор, по умолчанию)")
    ap.add_argument("--only", choices=["templates", "variants"])
    a = ap.parse_args()
    os.makedirs(DB_DIR, exist_ok=True)
    if a.only != "variants":
        build_templates()
    if a.only != "templates":
        build_variants(a.cap)


if __name__ == "__main__":
    main()
