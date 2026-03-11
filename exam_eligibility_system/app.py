"""
Student Summative Eligibility & Exam Card System — Flask Web App
Run with: python app.py
Access at: http://YOUR_IP:5000 on the local network
"""

from flask import Flask, render_template, request, redirect, url_for, flash, make_response
import json, datetime
from pathlib import Path

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "school-exam-system-2024")

import os
DATA_FILE = os.environ.get("DATA_FILE", "students_data.json")

# ── Default config (editable via Settings page) ──────────────────────────────
CONFIG = {
    "course_name": "Introduction to Computer Science",
    "lecturer_name": "Dr. Smith",
    "min_cat_score": 30,
    "summative_date": "2025-12-10"
}

# ── Data helpers ─────────────────────────────────────────────────────────────

def load():
    if Path(DATA_FILE).exists():
        with open(DATA_FILE) as f:
            return json.load(f)
    return {"students": {}, "cats": [], "signed_cards": [], "config": CONFIG}

def save(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def check_eligibility(student, cats, min_score):
    issues = []
    for cat in cats:
        score = student["cats"].get(cat)
        if score is None:
            issues.append(f"Did not sit {cat}")
        elif float(score) < float(min_score):
            issues.append(f"{cat} score ({score}) below minimum ({min_score})")
    return len(issues) == 0, issues

# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    data = load()
    cfg = data.get("config", CONFIG)
    cats = data["cats"]
    min_score = float(cfg.get("min_cat_score", 30))
    total = len(data["students"])
    eligible = sum(1 for s in data["students"].values() if check_eligibility(s, cats, min_score)[0])
    signed = sum(1 for s in data["students"].values() if s.get("exam_card_signed"))
    return render_template("index.html", cfg=cfg, total=total, eligible=eligible, signed=signed, cat_count=len(cats))


# ── Students ──────────────────────────────────────────────────────────────────

@app.route("/students")
def students():
    data = load()
    cfg = data.get("config", CONFIG)
    min_score = float(cfg.get("min_cat_score", 30))
    students_list = []
    for reg, info in sorted(data["students"].items()):
        eligible, issues = check_eligibility(info, data["cats"], min_score)
        students_list.append({**info, "reg_no": reg, "eligible": eligible, "issues": issues})
    return render_template("students.html", students=students_list, cfg=cfg, cats=data["cats"])


@app.route("/students/add", methods=["POST"])
def add_student():
    data = load()
    reg = request.form.get("reg_no", "").strip().upper()
    name = request.form.get("name", "").strip().title()
    if not reg or not name:
        flash("Registration number and name are required.", "error")
    elif reg in data["students"]:
        flash(f"Student {reg} already exists.", "error")
    else:
        data["students"][reg] = {"name": name, "cats": {}, "exam_card_signed": False}
        save(data)
        flash(f"✓ {name} ({reg}) added successfully.", "success")
    return redirect(url_for("students"))


@app.route("/students/delete/<reg_no>", methods=["POST"])
def delete_student(reg_no):
    data = load()
    if reg_no in data["students"]:
        name = data["students"][reg_no]["name"]
        del data["students"][reg_no]
        data["signed_cards"] = [c for c in data.get("signed_cards", []) if c["reg_no"] != reg_no]
        save(data)
        flash(f"✓ {name} ({reg_no}) removed.", "success")
    return redirect(url_for("students"))


# ── CATs ──────────────────────────────────────────────────────────────────────

@app.route("/cats")
def cats():
    data = load()
    cfg = data.get("config", CONFIG)
    return render_template("cats.html", cfg=cfg, cats=data["cats"], students=data["students"])


@app.route("/cats/add", methods=["POST"])
def add_cat():
    data = load()
    cat_name = request.form.get("cat_name", "").strip()
    if not cat_name:
        flash("CAT name is required.", "error")
    elif cat_name in data["cats"]:
        flash(f"{cat_name} already exists.", "error")
    else:
        data["cats"].append(cat_name)
        save(data)
        flash(f"✓ {cat_name} added.", "success")
    return redirect(url_for("cats"))


@app.route("/cats/delete/<cat_name>", methods=["POST"])
def delete_cat(cat_name):
    data = load()
    if cat_name in data["cats"]:
        data["cats"].remove(cat_name)
        for s in data["students"].values():
            s["cats"].pop(cat_name, None)
        save(data)
        flash(f"✓ {cat_name} removed.", "success")
    return redirect(url_for("cats"))


@app.route("/cats/scores", methods=["GET", "POST"])
def cat_scores():
    data = load()
    cfg = data.get("config", CONFIG)
    if request.method == "POST":
        cat_name = request.form.get("cat_name")
        updated = 0
        for reg in data["students"]:
            val = request.form.get(f"score_{reg}", "").strip()
            if val != "":
                try:
                    score = float(val)
                    if 0 <= score <= 100:
                        data["students"][reg]["cats"][cat_name] = score
                        updated += 1
                except ValueError:
                    pass
        save(data)
        flash(f"✓ Scores saved for {cat_name} ({updated} students updated).", "success")
        return redirect(url_for("cat_scores"))
    selected_cat = request.args.get("cat", data["cats"][0] if data["cats"] else None)
    return render_template("scores.html", cfg=cfg, cats=data["cats"],
                           students=data["students"], selected_cat=selected_cat)


# ── Eligibility ───────────────────────────────────────────────────────────────

@app.route("/eligibility")
def eligibility():
    data = load()
    cfg = data.get("config", CONFIG)
    min_score = float(cfg.get("min_cat_score", 30))
    rows = []
    for reg, info in sorted(data["students"].items()):
        eligible, issues = check_eligibility(info, data["cats"], min_score)
        rows.append({**info, "reg_no": reg, "eligible": eligible, "issues": issues})
    eligible_count = sum(1 for r in rows if r["eligible"])
    return render_template("eligibility.html", cfg=cfg, rows=rows,
                           cats=data["cats"], eligible_count=eligible_count,
                           total=len(rows))


# ── Exam Cards ────────────────────────────────────────────────────────────────

@app.route("/exam-cards")
def exam_cards():
    data = load()
    cfg = data.get("config", CONFIG)
    min_score = float(cfg.get("min_cat_score", 30))
    rows = []
    for reg, info in sorted(data["students"].items()):
        eligible, issues = check_eligibility(info, data["cats"], min_score)
        rows.append({**info, "reg_no": reg, "eligible": eligible, "issues": issues})
    return render_template("exam_cards.html", cfg=cfg, rows=rows, cats=data["cats"])


@app.route("/exam-cards/sign/<reg_no>", methods=["POST"])
def sign_card(reg_no):
    data = load()
    cfg = data.get("config", CONFIG)
    min_score = float(cfg.get("min_cat_score", 30))
    if reg_no not in data["students"]:
        flash("Student not found.", "error")
        return redirect(url_for("exam_cards"))
    student = data["students"][reg_no]
    eligible, issues = check_eligibility(student, data["cats"], min_score)
    if not eligible:
        flash(f"✗ Cannot sign — student is not eligible: {'; '.join(issues)}", "error")
        return redirect(url_for("exam_cards"))
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    data["students"][reg_no]["exam_card_signed"] = True
    data.setdefault("signed_cards", [])
    data["signed_cards"] = [c for c in data["signed_cards"] if c["reg_no"] != reg_no]
    data["signed_cards"].append({"reg_no": reg_no, "name": student["name"],
                                  "signed_at": ts, "signed_by": cfg.get("lecturer_name", "Lecturer")})
    save(data)
    flash(f"✓ Exam card signed for {student['name']} ({reg_no}).", "success")
    return redirect(url_for("exam_cards"))


@app.route("/exam-cards/sign-all", methods=["POST"])
def sign_all():
    data = load()
    cfg = data.get("config", CONFIG)
    min_score = float(cfg.get("min_cat_score", 30))
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    count = 0
    for reg, info in data["students"].items():
        eligible, _ = check_eligibility(info, data["cats"], min_score)
        if eligible and not info.get("exam_card_signed"):
            data["students"][reg]["exam_card_signed"] = True
            data.setdefault("signed_cards", [])
            data["signed_cards"].append({"reg_no": reg, "name": info["name"],
                                          "signed_at": ts, "signed_by": cfg.get("lecturer_name", "Lecturer")})
            count += 1
    save(data)
    flash(f"✓ Signed exam cards for {count} eligible student(s).", "success")
    return redirect(url_for("exam_cards"))


@app.route("/exam-cards/unsign/<reg_no>", methods=["POST"])
def unsign_card(reg_no):
    data = load()
    if reg_no in data["students"]:
        data["students"][reg_no]["exam_card_signed"] = False
        data["signed_cards"] = [c for c in data.get("signed_cards", []) if c["reg_no"] != reg_no]
        save(data)
        flash(f"✓ Signature removed for {reg_no}.", "success")
    return redirect(url_for("exam_cards"))


@app.route("/exam-cards/print/<reg_no>")
def print_card(reg_no):
    data = load()
    cfg = data.get("config", CONFIG)
    if reg_no not in data["students"]:
        flash("Student not found.", "error")
        return redirect(url_for("exam_cards"))
    student = data["students"][reg_no]
    card = next((c for c in data.get("signed_cards", []) if c["reg_no"] == reg_no), {})
    return render_template("print_card.html", student=student, reg_no=reg_no,
                           cfg=cfg, cats=data["cats"], card=card)


# ── Settings ──────────────────────────────────────────────────────────────────

@app.route("/settings", methods=["GET", "POST"])
def settings():
    data = load()
    cfg = data.get("config", CONFIG)
    if request.method == "POST":
        cfg["course_name"] = request.form.get("course_name", cfg["course_name"]).strip()
        cfg["lecturer_name"] = request.form.get("lecturer_name", cfg["lecturer_name"]).strip()
        cfg["summative_date"] = request.form.get("summative_date", cfg["summative_date"]).strip()
        try:
            cfg["min_cat_score"] = float(request.form.get("min_cat_score", 30))
        except ValueError:
            pass
        data["config"] = cfg
        save(data)
        flash("✓ Settings saved.", "success")
        return redirect(url_for("settings"))
    return render_template("settings.html", cfg=cfg)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
