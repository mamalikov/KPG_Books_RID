"""Веб-интерфейс тренажера VHDL: просмотр БД шаблонов, генерация заданий, тестирование, база вариантов.

Запуск: python app.py  →  http://127.0.0.1:5000
"""
import json
import os
import random
import re
import sqlite3
import time
import uuid
from collections import OrderedDict

from flask import Flask, abort, g, jsonify, redirect, render_template, request, url_for
from markupsafe import Markup, escape

import tasks  # noqa: F401
from core.registry import (CHAPTERS, CHOICE_TYPES, QTYPES, REGISTRY, SOURCES, generate_test,
                           select_templates, topics_by_chapter)

ROOT = os.path.dirname(os.path.abspath(__file__))
VARIANTS_DB = os.path.join(ROOT, "db", "variants.db")
TEMPLATES_DB = os.path.join(ROOT, "db", "templates.db")
MAX_QUESTIONS = 1000
MAX_ALL = MAX_QUESTIONS

app = Flask(__name__, template_folder="templates", static_folder="static")
app.json.ensure_ascii = False
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

TESTS = OrderedDict()


# ------------------------------------------------------------------ база вариантов
def vdb():
    if not os.path.exists(VARIANTS_DB):
        return None
    if "vdb" not in g:
        g.vdb = sqlite3.connect(f"file:{VARIANTS_DB}?mode=ro", uri=True)
        g.vdb.row_factory = sqlite3.Row
    return g.vdb


@app.teardown_appcontext
def _close(_exc):
    db = g.pop("vdb", None)
    if db is not None:
        db.close()


_COUNTS = {"mtime": None, "data": {}}


def variant_counts():
    """template_id -> (уникальных вариантов в БД, перебраны ли все наборы параметров)."""
    try:
        mtime = os.path.getmtime(TEMPLATES_DB)
    except OSError:
        return {}
    if _COUNTS["mtime"] != mtime:
        con = sqlite3.connect(f"file:{TEMPLATES_DB}?mode=ro", uri=True)
        try:
            rows = con.execute("SELECT id, variants_count, variants_complete FROM templates "
                               "WHERE variants_count IS NOT NULL").fetchall()
        except sqlite3.OperationalError:
            rows = []
        con.close()
        _COUNTS.update(mtime=mtime, data={r[0]: (r[1], bool(r[2])) for r in rows})
    return _COUNTS["data"]


def n_variants(t):
    """(число уникальных вариантов шаблона, точное ли значение)."""
    c = variant_counts().get(t.id)
    return (c[0], True) if c and c[1] else t.size()


def row_to_variant(r):
    return {
        "id": r["id"], "uid": r["uid"], "template_id": r["template_id"], "chapter": r["chapter"],
        "topic": r["topic"], "qtype": r["qtype"], "difficulty": r["difficulty"], "title": r["title"],
        "question": r["question"], "code": r["code"], "figures": json.loads(r["figures_json"] or "[]"),
        "answer_figures": json.loads(r["answer_figures_json"] or "[]"),
        "options": json.loads(r["options_json"] or "[]"), "correct": json.loads(r["correct_json"] or "[]"),
        "options_code": bool(r["options_code"]), "answer": r["answer"],
        "accept": json.loads(r["accept_json"] or "[]"), "explanation": r["explanation"],
        "params": json.loads(r["params_json"] or "{}"),
    }


def variant_filter_sql(f):
    where, args = [], []
    for col, key in (("chapter", "chapters"), ("topic", "topics"), ("template_id", "ids"), ("qtype", "qtypes")):
        vals = f.get(key)
        if vals:
            where.append(f"{col} IN ({','.join('?' * len(vals))})")
            args += list(vals)
    if f.get("sources"):
        ids = [t.id for t in REGISTRY.values() if t.source in f["sources"]]
        where.append(f"template_id IN ({','.join('?' * len(ids))})" if ids else "0")
        args += ids
    if f.get("max_difficulty"):
        where.append("difficulty <= ?")
        args.append(f["max_difficulty"])
    if f.get("q"):
        where.append("(question LIKE ? OR code LIKE ? OR title LIKE ?)")
        args += [f"%{f['q']}%"] * 3
    return (" WHERE " + " AND ".join(where)) if where else "", args


def db_test(f, total, per_template, seed):
    db = vdb()
    if db is None:
        return []
    where, args = variant_filter_sql(f)
    rng = random.Random(seed)
    if per_template:
        ids = [r[0] for r in db.execute(f"SELECT DISTINCT template_id FROM variants{where}", args)]
        out = []
        for tid in ids:
            w2, a2 = variant_filter_sql({**f, "ids": [tid]})
            rows = db.execute(f"SELECT id FROM variants{w2}", a2).fetchall()
            out += rng.sample([r[0] for r in rows], min(per_template, len(rows)))
        rng.shuffle(out)
        pick = out[:MAX_QUESTIONS]
    else:
        rows = [r[0] for r in db.execute(f"SELECT id FROM variants{where}", args)]
        pick = rng.sample(rows, min(total, len(rows)))
    if not pick:
        return []
    rows = db.execute(f"SELECT * FROM variants WHERE id IN ({','.join('?' * len(pick))})", pick).fetchall()
    order = {vid: i for i, vid in enumerate(pick)}
    return [row_to_variant(r) for r in sorted(rows, key=lambda r: order[r["id"]])]


# ------------------------------------------------------------------ параметры фильтра
def read_filter(src):
    """src – MultiDict (request.args / request.form); списки передаются повторяющимися ключами."""
    as_list = lambda k: [x for x in src.getlist(k) if x]
    return {
        "chapters": [int(x) for x in as_list("chapters")],
        "topics": as_list("topics"),
        "ids": as_list("ids"),
        "qtypes": as_list("qtypes"),
        "sources": as_list("sources"),
        "max_difficulty": int(src.get("max_difficulty") or 0) or None,
    }


def store_test(variants, settings):
    tid = uuid.uuid4().hex[:10]
    for i, v in enumerate(variants):
        v["n"] = i + 1
    TESTS[tid] = {"variants": variants, "settings": settings, "created": time.strftime("%H:%M:%S")}
    while len(TESTS) > 200:
        TESTS.popitem(last=False)
    return tid


def generate_from_form(form):
    f = read_filter(form)
    mode = form.get("mode", "live")
    count = max(1, min(int(form.get("count") or 10), MAX_QUESTIONS))
    per_template = int(form.get("per_template") or 0)
    seed_raw = (form.get("seed") or "").strip()
    seed = seed_raw if seed_raw else random.randrange(10 ** 9)
    if mode == "db":
        variants = db_test(f, count, per_template, seed)
    else:
        tpls = select_templates(**f)
        if mode == "all":
            variants, seen = [], set()
            for t in tpls:
                for p in t.iter_params(cap=max(1, MAX_ALL // max(1, len(tpls)))):
                    v = t.make(p)
                    if v["uid"] not in seen:
                        seen.add(v["uid"])
                        variants.append(v)
            variants = variants[:MAX_ALL]
        else:
            variants = generate_test(tpls, total=count, per_template=per_template or None, seed=seed)
            variants = variants[:MAX_QUESTIONS]
    return variants, {"filter": f, "mode": mode, "count": count, "per_template": per_template, "seed": seed}


# ------------------------------------------------------------------ контекст шаблонов
@app.context_processor
def inject():
    return {"CHAPTERS": CHAPTERS, "QTYPES": QTYPES, "SOURCES": SOURCES, "CHOICE_TYPES": CHOICE_TYPES,
            "has_vdb": os.path.exists(VARIANTS_DB), "n_variants": n_variants, "MAX_QUESTIONS": MAX_QUESTIONS}


@app.template_filter("tojson_attr")
def tojson_attr(x):
    return json.dumps(x, ensure_ascii=False)


INLINE_CODE = re.compile(r"`([^`\n]+)`")


@app.template_filter("inline_code")
def inline_code(text):
    return Markup(INLINE_CODE.sub(r"<code>\1</code>", str(escape(text or ""))))


# ------------------------------------------------------------------ страницы
@app.route("/")
def index():
    stats = []
    db = vdb()
    vcounts = {}
    if db is not None:
        vcounts = dict(db.execute("SELECT chapter, count(*) FROM variants GROUP BY chapter").fetchall())
    by_ch = {}
    for t in REGISTRY.values():
        s = by_ch.setdefault(t.chapter, {"templates": 0, "space": 0, "book": 0, "types": set()})
        s["templates"] += 1
        s["space"] += n_variants(t)[0]
        s["book"] += t.source in ("book_q", "book_ex")
        s["types"].add(t.qtype)
    for ch, title in CHAPTERS.items():
        s = by_ch.get(ch, {"templates": 0, "space": 0, "book": 0, "types": set()})
        stats.append({"chapter": ch, "title": title, **s, "types": sorted(s["types"]),
                      "variants": vcounts.get(ch, 0)})
    totals = {"templates": len(REGISTRY), "space": sum(s["space"] for s in stats),
              "variants": sum(vcounts.values()),
              "by_type": {q: sum(1 for t in REGISTRY.values() if t.qtype == q) for q in QTYPES},
              "by_source": {s: sum(1 for t in REGISTRY.values() if t.source == s) for s in SOURCES}}
    return render_template("index.html", stats=stats, totals=totals)


@app.route("/templates")
def templates_list():
    f = read_filter(request.args)
    q = (request.args.get("q") or "").strip().lower()
    items = select_templates(**f)
    if q:
        items = [t for t in items if q in t.title.lower() or q in t.text.lower() or q in t.id.lower()]
    items.sort(key=lambda t: (t.chapter, t.topic, t.id))
    return render_template("templates_list.html", items=items, f=f, q=q, topics=topics_by_chapter(),
                           space=sum(n_variants(t)[0] for t in items))


@app.route("/templates/<tid>")
def template_detail(tid):
    t = REGISTRY.get(tid) or abort(404)
    n = int(request.args.get("n", 3))
    seed = request.args.get("seed") or random.randrange(10 ** 6)
    rng = random.Random(seed)
    samples, seen = [], set()
    for _ in range(n * 5):
        v = t.sample(rng)
        if v["uid"] not in seen:
            seen.add(v["uid"])
            samples.append(v)
        if len(samples) >= n:
            break
    for i, v in enumerate(samples):
        v["n"] = i + 1
    vcount = 0
    db = vdb()
    if db is not None:
        vcount = db.execute("SELECT count(*) FROM variants WHERE template_id = ?", (tid,)).fetchone()[0]
    return render_template("template_detail.html", t=t, m=t.meta(), samples=samples, vcount=vcount,
                           complete=variant_counts().get(tid, (0, False))[1])


@app.route("/generate", methods=["GET", "POST"])
def generate():
    if request.method == "POST":
        variants, settings = generate_from_form(request.form)
        if not variants:
            return render_template("generate.html", error="По выбранным условиям не найдено ни одного задания.",
                                   topics=topics_by_chapter(), templates=_tpl_groups(), form=request.form)
        tid = store_test(variants, settings)
        return redirect(url_for("test_view", tid=tid))
    return render_template("generate.html", topics=topics_by_chapter(), templates=_tpl_groups(),
                           form=request.args, error=None)


def _tpl_groups():
    groups = OrderedDict()
    for t in sorted(REGISTRY.values(), key=lambda t: (t.chapter, t.topic, t.id)):
        groups.setdefault(t.chapter, []).append(t)
    return groups


@app.route("/test/<tid>")
def test_view(tid):
    test = TESTS.get(tid) or abort(404)
    return render_template("test.html", tid=tid, test=test, variants=test["variants"],
                           reveal=request.args.get("answers") == "1")


@app.route("/test/<tid>.json")
def test_json(tid):
    test = TESTS.get(tid) or abort(404)
    return jsonify(test)


@app.route("/quick")
def quick():
    """Быстрый тест по одному шаблону/главе/теме из ссылок."""
    variants, settings = generate_from_form(request.args)
    if not variants:
        abort(404)
    return redirect(url_for("test_view", tid=store_test(variants, settings)))


@app.route("/variants")
def variants_list():
    db = vdb()
    if db is None:
        return render_template("variants.html", rows=[], total=0, page=1, pages=1, f={}, q="",
                               topics=topics_by_chapter(), missing=True, args={})
    f = read_filter(request.args)
    f["q"] = (request.args.get("q") or "").strip()
    page = max(1, int(request.args.get("page") or 1))
    per = min(100, int(request.args.get("per") or 20))
    where, args = variant_filter_sql(f)
    total = db.execute(f"SELECT count(*) FROM variants{where}", args).fetchone()[0]
    rows = db.execute(f"SELECT * FROM variants{where} ORDER BY id LIMIT ? OFFSET ?",
                      args + [per, (page - 1) * per]).fetchall()
    items = [row_to_variant(r) for r in rows]
    for i, v in enumerate(items):
        v["n"] = (page - 1) * per + i + 1
    pages = max(1, (total + per - 1) // per)
    args_no_page = [(k, v) for k in request.args for v in request.args.getlist(k) if k != "page"]
    return render_template("variants.html", rows=items, total=total, page=page, pages=pages, f=f,
                           q=f["q"], topics=topics_by_chapter(), missing=False, args=args_no_page)


@app.route("/variants/<int:vid>")
def variant_detail(vid):
    db = vdb() or abort(404)
    r = db.execute("SELECT * FROM variants WHERE id = ?", (vid,)).fetchone() or abort(404)
    v = row_to_variant(r)
    v["n"] = 1
    return render_template("variant_detail.html", v=v, t=REGISTRY.get(v["template_id"]))


# ------------------------------------------------------------------ API
@app.route("/api/templates")
def api_templates():
    f = read_filter(request.args)
    return jsonify([t.meta() for t in select_templates(**f)])


@app.route("/api/templates/<tid>")
def api_template(tid):
    t = REGISTRY.get(tid) or abort(404)
    return jsonify(t.meta())


@app.route("/api/generate", methods=["GET", "POST"])
def api_generate():
    src = request.form if request.method == "POST" else request.args
    variants, settings = generate_from_form(src)
    return jsonify({"settings": settings, "count": len(variants), "variants": variants})


@app.route("/api/variants")
def api_variants():
    db = vdb() or abort(404)
    f = read_filter(request.args)
    f["q"] = (request.args.get("q") or "").strip()
    limit = min(1000, int(request.args.get("limit") or 100))
    offset = int(request.args.get("offset") or 0)
    where, args = variant_filter_sql(f)
    total = db.execute(f"SELECT count(*) FROM variants{where}", args).fetchone()[0]
    rows = db.execute(f"SELECT * FROM variants{where} ORDER BY id LIMIT ? OFFSET ?", args + [limit, offset])
    return jsonify({"total": total, "items": [row_to_variant(r) for r in rows]})


@app.route("/api/topics")
def api_topics():
    return jsonify({str(k): v for k, v in topics_by_chapter().items()})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
