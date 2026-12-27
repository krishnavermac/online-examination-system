from time import time

from flask import Blueprint, abort, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func, update

from admin_required import student_required
from models import Answer, Attempt, Exam, Question, Result, User, db

bp = Blueprint("student", __name__, url_prefix="/student")


def latest_result_id(user_id, exam_id):
    # Older databases can contain multiple results or results without attempts.
    return db.session.query(func.max(Result.id)).filter_by(
        user_id=user_id, exam_id=exam_id
    ).scalar()


def lock_attempt(attempt_id, user_id):
    # Serialize saves and finalization on SQLite, including submissions from two tabs.
    db.session.execute(
        update(Attempt)
        .where(
            Attempt.id == attempt_id,
            Attempt.user_id == user_id,
            Attempt.result_id.is_(None),
        )
        .values(deadline=Attempt.deadline)
    )
    return (
        Attempt.query.filter_by(id=attempt_id, user_id=user_id)
        .populate_existing()
        .first_or_404()
    )


def questions_for(attempt):
    return (
        Question.query.filter(Question.id.in_(attempt.question_ids))
        .order_by(Question.id)
        .all()
    )


def grade(attempt):
    if attempt.result_id is not None:
        return attempt.result_id
    questions = questions_for(attempt)
    score = sum(attempt.choices.get(str(q.id)) == q.correct_option for q in questions)
    result = Result(
        user_id=attempt.user_id,
        exam_id=attempt.exam_id,
        score=score,
        total_questions=len(questions),
    )
    db.session.add(result)
    db.session.flush()
    for q in questions:
        db.session.add(
            Answer(
                result_id=result.id,
                question_id=q.id,
                selected_option=attempt.choices.get(str(q.id)),
            )
        )
    attempt.result_id = result.id
    return result.id


def close_expired(user_id=None):
    expired = Attempt.query.filter(
        Attempt.result_id.is_(None), Attempt.deadline <= time()
    )
    if user_id is not None:
        expired = expired.filter_by(user_id=user_id)
    for aid, uid in (
        expired.with_entities(Attempt.id, Attempt.user_id).order_by(Attempt.id).all()
    ):
        attempt = lock_attempt(aid, uid)
        if not latest_result_id(uid, attempt.exam_id):
            grade(attempt)
    db.session.commit()


def past_results():
    return (
        db.session.query(Result, Exam)
        .join(Exam, Result.exam_id == Exam.id)
        .filter(Result.user_id == current_user.id)
        .order_by(Result.id.desc())
        .all()
    )


@bp.get("/dashboard")
@student_required
def dashboard():
    close_expired(current_user.id)
    rows = (
        db.session.query(Exam, func.count(Question.id))
        .join(Question, Exam.id == Question.exam_id)
        .group_by(Exam.id)
        .order_by(Exam.id)
        .all()
    )
    visible = {exam.id for exam, _ in rows}
    done = dict(
        db.session.query(Result.exam_id, func.max(Result.id))
        .filter_by(user_id=current_user.id)
        .group_by(Result.exam_id)
        .all()
    )
    active = {
        a.exam_id
        for a in Attempt.query.filter_by(user_id=current_user.id, result_id=None)
        if a.exam_id in visible and a.exam_id not in done
    }
    return render_template(
        "student_dashboard.html",
        rows=rows,
        active=active,
        done=done,
        available=len(visible - active - done.keys()),
        completed=len(visible.intersection(done)),
    )


@bp.get("/results")
@student_required
def history():
    close_expired(current_user.id)
    return render_template("history.html", history=past_results())


@bp.post("/start-exam/<int:exam_id>")
@student_required
def start_exam(exam_id):
    uid = current_user.id
    # Serialize starts even on older SQLite databases with only a partial index.
    db.session.execute(update(User).where(User.id == uid).values(role=User.role))
    exam = db.get_or_404(Exam, exam_id)
    previous = latest_result_id(uid, exam_id)
    if previous:
        return redirect(url_for("student.result", result_id=previous))

    attempt = Attempt.query.filter_by(user_id=uid, exam_id=exam_id).first()
    if attempt:
        if attempt.deadline <= time():
            result_id = grade(attempt)
            db.session.commit()
            return redirect(url_for("student.result", result_id=result_id))
    else:
        ids = [
            q.id
            for q in Question.query.filter_by(exam_id=exam.id).order_by(Question.id)
        ]
        if not ids or not exam.duration or exam.duration < 1:
            abort(409)
        attempt = Attempt(
            user_id=uid,
            exam_id=exam_id,
            deadline=time() + 60 * exam.duration,
            question_ids=ids,
        )
        db.session.add(attempt)
        db.session.commit()
    return redirect(url_for("student.take", aid=attempt.id))


def result_url(attempt):
    return url_for("student.result", result_id=attempt.result_id)


@bp.get("/attempt/<int:aid>")
@student_required
def take(aid):
    attempt = Attempt.query.filter_by(id=aid, user_id=current_user.id).first_or_404()
    previous = attempt.result_id or latest_result_id(current_user.id, attempt.exam_id)
    if previous:
        return redirect(url_for("student.result", result_id=previous))
    if attempt.deadline <= time():
        attempt = lock_attempt(aid, current_user.id)
        grade(attempt)
        db.session.commit()
        return redirect(result_url(attempt))
    return render_template(
        "start_exam.html",
        exam=db.get_or_404(Exam, attempt.exam_id),
        attempt=attempt,
        questions=questions_for(attempt),
        remaining=max(0, round((attempt.deadline - time()) * 1000)),
    )


@bp.post("/attempt/<int:aid>")
@student_required
def save(aid):
    attempt = lock_attempt(aid, current_user.id)
    action = request.form.get("action")
    if action not in {"save", "warning", "submit", "expire"}:
        abort(400)
    # A retake left open by an earlier release cannot produce a second score.
    previous = attempt.result_id or latest_result_id(current_user.id, attempt.exam_id)
    if previous:
        target = url_for("student.result", result_id=previous)
        if action == "submit":
            return redirect(target)
        return {"result": target, "warnings": attempt.warnings, "remaining": 0}

    if time() >= attempt.deadline:
        grade(attempt)
    elif action == "warning":
        attempt.warnings += 1
        if attempt.warnings >= 3:
            grade(attempt)
    elif action in {"save", "submit"}:
        picks = attempt.choices.copy()
        for qid in attempt.question_ids:
            value = request.form.get(f"q_{qid}")
            if value is not None:
                if value not in list("ABCD"):
                    abort(400)
                picks[str(qid)] = value
        attempt.choices = picks
        if action == "submit":
            grade(attempt)
    db.session.commit()
    if action == "submit":
        return redirect(result_url(attempt))
    return {
        "result": result_url(attempt) if attempt.result_id else None,
        "warnings": attempt.warnings,
        "remaining": max(0, round((attempt.deadline - time()) * 1000)),
    }


@bp.get("/result/<int:result_id>")
@student_required
def result(result_id):
    result = Result.query.filter_by(
        id=result_id, user_id=current_user.id
    ).first_or_404()
    answers = (
        db.session.query(Answer, Question)
        .join(Question, Answer.question_id == Question.id)
        .filter(Answer.result_id == result.id)
        .order_by(Question.id)
        .all()
    )
    return render_template(
        "result.html",
        exam=db.get_or_404(Exam, result.exam_id),
        result=result,
        answers=answers,
    )
