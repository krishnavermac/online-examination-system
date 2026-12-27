from flask import Blueprint, flash, render_template, redirect, request, url_for
from sqlalchemy import func
from admin_required import admin_required
from models import Exam, Question, Result, db
from student import close_expired

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.get("/dashboard")
@admin_required
def dashboard():
    rows = (
        db.session.query(Exam, func.count(Question.id))
        .outerjoin(Question, Exam.id == Question.exam_id)
        .group_by(Exam.id)
        .order_by(Exam.id.desc())
        .all()
    )
    return render_template("admin_dashboard.html", rows=rows)


@bp.route("/create-exam", methods=["GET", "POST"])
@admin_required
def create_exam():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        duration = request.form.get("duration", type=int)
        if (
            0 < len(title) <= 100
            and len(description) <= 200
            and duration
            and 1 <= duration <= 360
        ):
            exam = Exam(title=title, description=description, duration=duration)
            db.session.add(exam)
            db.session.commit()
            flash("Exam created. Add a question to make it available.")
            return redirect(url_for("admin.add_question", exam_id=exam.id))
        flash("Check the title, description and duration (1–360 minutes).", "error")
    return render_template("create_exam.html")


@bp.route("/add-question/<int:exam_id>", methods=["GET", "POST"])
@admin_required
def add_question(exam_id):
    exam = db.get_or_404(Exam, exam_id)
    if request.method == "POST":
        text = request.form.get("question_text", "").strip()
        options = {
            f"option_{k}": request.form.get(f"option_{k}", "").strip() for k in "abcd"
        }
        key = request.form.get("correct_option")
        if (
            key in list("ABCD")
            and 0 < len(text) <= 300
            and all(0 < len(v) <= 200 for v in options.values())
        ):
            db.session.add(
                Question(
                    exam_id=exam.id, question_text=text, correct_option=key, **options
                )
            )
            db.session.commit()
            flash("Question added.")
            return redirect(request.path)
        flash("Enter the question, four options and one correct answer.", "error")
    questions = Question.query.filter_by(exam_id=exam.id).order_by(Question.id).all()
    return render_template("add_question.html", exam=exam, questions=questions)


@bp.get("/analytics")
@admin_required
def analytics():
    close_expired()
    pct = 100.0 * Result.score / func.nullif(Result.total_questions, 0)
    rows = (
        db.session.query(
            Exam, func.count(Result.id), func.avg(pct), func.min(pct), func.max(pct)
        )
        .outerjoin(Result, Exam.id == Result.exam_id)
        .group_by(Exam.id)
        .order_by(Exam.id)
        .all()
    )
    summary = db.session.query(
        func.count(Result.id), func.count(func.distinct(Result.user_id)), func.avg(pct)
    ).one()
    return render_template("analytics.html", rows=rows, summary=summary)
