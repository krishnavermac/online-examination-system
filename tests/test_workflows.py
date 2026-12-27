import unittest
from time import time
from app import create_app
from models import Answer, Attempt, Exam, Result, User, db
from create_exams import seed_exams


class ExamTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            dict(
                TESTING=True,
                SQLALCHEMY_DATABASE_URI="sqlite://",
                WTF_CSRF_ENABLED=False,
            )
        )
        self.client = self.app.test_client()
        with self.app.app_context():
            seed_exams()
        self.register(self.client, "student@example.test")

    def register(self, client, email):
        return client.post(
            "/register", data=dict(email=email, password="practice-test", role="admin")
        )

    def start(self):
        return self.client.post("/student/start-exam/1").location

    def test_registration_is_student_only(self):
        with self.app.app_context():
            self.assertEqual(User.query.one().role, "student")
        self.assertEqual(self.client.get("/admin/analytics").status_code, 403)

    def test_duplicate_start_keeps_deadline_and_answers(self):
        url = self.start()
        self.client.post(url, data=dict(action="save", q_1="B"))
        with self.app.app_context():
            end = Attempt.query.one().deadline
        self.assertEqual(self.start(), url)
        page = self.client.get(url)
        self.assertIn(b'value="B" checked', page.data)
        with self.app.app_context():
            self.assertEqual(Attempt.query.one().deadline, end)

    def test_one_result_even_after_repeat_submit(self):
        url = self.start()
        first = self.client.post(url, data=dict(action="submit", q_1="B"))
        second = self.client.post(url, data=dict(action="submit", q_1="A"))
        self.assertEqual(first.location, second.location)
        with self.app.app_context():
            self.assertEqual(Result.query.one().score, 1)
            self.assertEqual(Answer.query.count(), 6)

    def test_expiry_grades_saved_data_and_ignores_late_edits(self):
        url = self.start()
        self.client.post(url, data=dict(action="save", q_1="B"))
        with self.app.app_context():
            Attempt.query.one().deadline = time() - 1
            db.session.commit()
        self.client.post(url, data=dict(action="submit", q_1="A", q_2="C"))
        with self.app.app_context():
            self.assertEqual(Result.query.one().score, 1)
            self.assertEqual(
                Answer.query.filter_by(question_id=1).one().selected_option, "B"
            )
            self.assertIsNone(
                Answer.query.filter_by(question_id=2).one().selected_option
            )

    def test_closed_browser_expiry(self):
        self.start()
        with self.app.app_context():
            Attempt.query.one().deadline = time() - 1
            db.session.commit()
        self.client.get("/student/results")
        with self.app.app_context():
            self.assertEqual(Result.query.one().score, 0)

    def test_student_privacy(self):
        url = self.start()
        other = self.app.test_client()
        self.register(other, "another@example.test")
        self.assertEqual(other.get(url).status_code, 404)
        self.assertEqual(other.post(url, data=dict(action="submit")).status_code, 404)
        result = self.client.post(url, data=dict(action="submit")).location
        self.assertEqual(other.get(result).status_code, 404)

    def test_three_warnings_end_attempt(self):
        url = self.start()
        for i in range(3):
            state = self.client.post(url, data=dict(action="warning")).get_json()
            self.assertEqual(state["warnings"], i + 1)
            self.assertEqual(bool(state["result"]), i == 2)
        self.assertEqual(self.client.get(url).location, state["result"])
        self.assertEqual(self.start(), state["result"])

    def test_invalid_option(self):
        url = self.start()
        self.assertEqual(
            self.client.post(url, data=dict(action="save", q_1="invalid")).status_code,
            400,
        )

    def test_admin_workflow(self):
        runner = self.app.test_cli_runner()
        res = runner.invoke(
            args=["create-admin", "admin@example.test"],
            input="practice-test\npractice-test\n",
        )
        self.assertEqual(res.exit_code, 0, res.output)
        admin = self.app.test_client()
        admin.post("/", data=dict(email="admin@example.test", password="practice-test"))
        self.assertEqual(admin.get("/student/dashboard").status_code, 403)
        admin.post("/admin/create-exam", data=dict(title="Test subject", duration=10))
        self.assertNotIn(b"Test subject", self.client.get("/student/dashboard").data)
        admin.post(
            "/admin/add-question/7",
            data=dict(
                question_text="2 + 3?",
                option_a="5",
                option_b="2",
                option_c="4",
                option_d="6",
                correct_option="A",
            ),
        )
        self.assertIn(b"Test subject", self.client.get("/student/dashboard").data)
        self.client.post(self.start(), data=dict(action="submit", q_1="B"))
        self.assertIn(b"16.7%", admin.get("/admin/analytics").data)

    def test_seed_idempotent(self):
        with self.app.app_context():
            self.assertEqual(seed_exams(), 0)
            self.assertEqual(Exam.query.count(), 6)

    def test_csrf_enforced(self):
        self.app.config.update(WTF_CSRF_ENABLED=True)
        self.assertEqual(self.client.post("/student/start-exam/1").status_code, 400)

    def test_completed_exam_stays_closed_after_new_login(self):
        url = self.start()
        result = self.client.post(url, data=dict(action="submit", q_1="B")).location
        self.client.post("/logout")
        self.client.post("/", data=dict(email="student@example.test", password="practice-test"))
        self.assertEqual(self.start(), result)
        self.assertEqual(self.client.get(url).location, result)
        page = self.client.get("/student/dashboard").data
        self.assertIn(b"View result", page)
        self.assertIn(b"<strong>5</strong> available", page)
        self.assertNotIn(b"/student/start-exam/1", page)
        self.assertNotIn(b"Retake exam", page)
        with self.app.app_context():
            self.assertEqual(Attempt.query.count(), 1)
            self.assertEqual(Result.query.count(), 1)

    def test_expiry_prevents_restart(self):
        self.start()
        with self.app.app_context():
            Attempt.query.one().deadline = time() - 1
            db.session.commit()
        result = self.start()
        self.assertTrue(result.startswith("/student/result/"))
        self.assertEqual(self.start(), result)
        with self.app.app_context():
            self.assertEqual(Attempt.query.count(), 1)
            self.assertEqual(Result.query.count(), 1)

    def test_one_attempt_is_per_account_and_exam(self):
        self.client.post(self.start(), data=dict(action="submit"))
        other = self.app.test_client()
        self.register(other, "second@example.test")
        self.assertTrue(other.post("/student/start-exam/1").location.startswith("/student/attempt/"))
        self.assertTrue(self.client.post("/student/start-exam/2").location.startswith("/student/attempt/"))
        with self.app.app_context():
            self.assertEqual(Attempt.query.count(), 3)

    def test_legacy_scores_block_new_attempts(self):
        with self.app.app_context():
            for score in (2, 4):
                db.session.add(Result(user_id=1, exam_id=1, score=score, total_questions=6))
            db.session.commit()
        self.assertEqual(self.start(), "/student/result/2")
        with self.app.app_context():
            self.assertEqual(Attempt.query.count(), 0)
            self.assertEqual(Result.query.count(), 2)

    def test_pre_upgrade_retake_is_closed(self):
        url = self.start()
        with self.app.app_context():
            db.session.add(Result(user_id=1, exam_id=1, score=4, total_questions=6))
            db.session.commit()
        self.assertEqual(self.client.get(url).location, "/student/result/1")
        self.assertEqual(self.client.post(url, data=dict(action="submit")).location, "/student/result/1")
        with self.app.app_context():
            self.assertEqual(Result.query.count(), 1)
