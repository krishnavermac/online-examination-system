<div align="center">
  <img src="static/img/mark.svg" width="60" alt="">
  <h1>Examdesk</h1>
  <strong>Online Examination Management System</strong>
  <p>Create multiple-choice exams, resume timed attempts and review each answer.</p>
  <a href="#quick-start">Quick start</a> ·
  <a href="#walkthrough">Walkthrough</a> ·
  <a href="#under-the-hood">Architecture</a> ·
  <a href="#testing">Tests</a>
</div>

<br>

![Student dashboard with six practice exams and title search](docs/dashboard.png)

## Quick start

Use Python 3.11–3.13. Open a terminal in the folder that contains `app.py`. On macOS or Linux, run the following commands.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 create_exams.py
python3 app.py
```

Open [localhost:8000](http://localhost:8000), choose **Create student account** and sign up. The optional `create_exams.py` step adds six sample exams with 31 questions to an empty database. Running it again skips existing titles.

<details>
<summary>Windows PowerShell</summary>

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe create_exams.py
.\.venv\Scripts\python.exe app.py
```

</details>

### Create an administrator

Use a separate email address. Run the command from your activated environment and set a password when prompted.

```bash
python3 -m flask --app app create-admin admin@example.com
```

Sign out of your student account and sign in with the administrator email. Public registration creates student accounts only. The project ships without default credentials.

## Walkthrough

| Student | Administrator |
| --- | --- |
| Search exams and see durations before starting. | Create an exam with a duration of 1–360 minutes. |
| Jump between questions and track answered items. | Add four options and mark the correct choice. The first question publishes the exam. |
| Resume a saved attempt with its original deadline. | Inspect attempts and the number of distinct students tested. |
| Review correct, incorrect and skipped answers. | Compare mean, lowest and highest percentage scores across exams. |

| Timed exam | Administrator analytics |
| --- | --- |
| [![Exam with question navigation, timer and answer status](docs/exam.png)](docs/exam.png) | [![Exam-level performance with sample scores](docs/analytics.png)](docs/analytics.png) |

<details>
<summary>View the sign-in screen</summary>

![Sign-in screen](docs/login.png)

</details>

Screenshots use demonstration data. Seeding creates questions and exams only. Analytics populate as students submit attempts.

## Under the hood

**Flask** serves Jinja templates and JSON responses for autosave. **Flask-Login** manages sessions, **Flask-WTF** validates CSRF tokens and **SQLAlchemy** stores data in SQLite. CSS, JavaScript, icons and fonts are served locally.

| Module | Responsibility |
| --- | --- |
| `app.py`, `config.py` | Application factory, configuration, error pages and CLI |
| `auth.py`, `admin_required.py` | Password hashing, account creation and role checks |
| `admin.py` | Exam authoring and aggregate queries |
| `student.py` | Attempts, saved answers, grading and private result history |
| `models.py` | User, Exam, Question, Attempt, Result and Answer |
| `templates/`, `static/` | Responsive views, timer and question navigation |

### One attempt per student per exam

Choosing **Start exam** opens a confirmation. Cancelling leaves the attempt unused. **Begin exam** starts the timer and uses the single attempt for that student account. Reloading, signing in again or opening another tab resumes the same attempt with the original deadline. Submission, timeout or a third recorded tab switch ends the attempt permanently. **View result** replaces the start button.

Earlier scores also count. If an older database has several results for the same exam, all remain in the history. The dashboard links to the most recent result. Keep the original database when updating.

### What happens when time runs out?

An attempt stores a deadline, question IDs and saved selections. Refreshing the page resumes that attempt. When time expires, the server grades the last saved choices and ignores late edits. If the browser closes, the next visit to the attempt, dashboard, results list or administrator analytics finalizes expired attempts. A repeated submission returns the existing result.

Each correct answer earns one point. Skipped and incorrect answers earn zero. Analytics average individual attempt percentages so exams with different question counts remain comparable.

### Existing installations

Stop the old app and back up `database.db` before upgrading. Keep the file beside `app.py`. Startup creates missing tables, including `attempt`, and preserves existing rows. It does not retrofit constraints onto older tables. Complete any in-progress exams before upgrading, since session-only timers from the old version cannot be resumed. Review existing administrator accounts before sharing access.

### Deployment notes

- Set a persistent random `SECRET_KEY` across workers. The local fallback changes when the server restarts, requiring a fresh sign-in. Use `HTTPS_ONLY=1` behind HTTPS.
- `DATABASE_URL` overrides the local SQLite location. `PORT` overrides port 8000 when starting with `python3 app.py`.
- For a local Gunicorn smoke test, use `gunicorn --bind 127.0.0.1:8000 'app:create_app()'`. Use persistent database storage and a migration plan before publishing.
- The browser reports page visibility changes and restricts clipboard actions. Three recorded switches end an attempt. These controls cannot verify identity or guarantee exam integrity. This project is intended for practice and classroom demonstrations.

## Testing

```bash
python3 -m unittest discover -s tests -v
```

Tests run against isolated in-memory databases. They cover role restrictions, result privacy, refresh recovery, late submissions, duplicate requests, warning limits, validation, grading and analytics. The GitHub Actions workflow runs the suite on pushes and pull requests.

---

Built by [Krishna Verma](https://github.com/krishnavermac) · Electronics and Communication Engineering, IIIT Allahabad

[DM Sans license](static/fonts/LICENSE.txt) · [Lucide icon license](static/img/lucide-license.txt)
