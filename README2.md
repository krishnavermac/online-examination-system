<div align="center">
  <img src="static/img/mark.svg" width="60" alt="">
  <h1>Examdesk</h1>
  <strong>Online Examination Management System</strong>
  <p>Create timed multiple-choice exams, save answers as students work and review results by exam.</p>
  <a href="#quick-start">Quick start</a> ·
  <a href="#admin-guide">Admin guide</a> ·
  <a href="#student-guide">Student guide</a> ·
  <a href="#tech-stack">Tech stack</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#testing">Tests</a>
</div>

<br>

![Student dashboard with search, exam durations and completion counts](docs/dashboard.png)

## Quick start

Use Python 3.11–3.13. If you already have the project, open the folder containing `app.py` and skip the clone step.

```bash
git clone https://github.com/krishnavermac/online-examination-system.git
cd online-examination-system
```

### macOS and Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 app.py
```

<details>
<summary>Windows PowerShell</summary>

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

For the remaining commands, replace `python3` with `.\.venv\Scripts\python.exe`.

</details>

Open [localhost:8000](http://localhost:8000). The app creates the database on first launch. Keep the server running. For additional commands, open a second terminal in the project folder and activate the same virtual environment.

**Want to try a sample exam?** Run `python3 create_exams.py` and refresh the dashboard. This adds six exams with 31 questions to an empty database and skips existing titles. It creates no users or scores.

<details>
<summary>Preview the sign-in screen</summary>

![Examdesk sign-in page with a link to student registration](docs/login.png)

</details>

## Admin guide

### 1. Create an administrator account

An administrator with terminal access creates the account once. Use an unused email address and enter a password of 8–128 characters twice when prompted.

```bash
python3 -m flask --app app create-admin admin@example.com
```

When you see `Admin created.`, open [Examdesk](http://localhost:8000) and sign in with those credentials. Public registration always creates a student account.

### 2. Create an exam

1. Open **Exam library** and select **Create exam**.
2. Enter the exam title, an optional description and a duration from 1 to 360 minutes.
3. Select **Create and add questions**. The exam stays in **Draft** until you save a question.

### 3. Add questions and publish

Enter the question, fill in all four options, select the radio button beside the correct answer and click **Add question**. Repeat for each question. To return later, select **Questions** beside the exam in **Exam library**.

> [!IMPORTANT]
> Saving the first question automatically makes the exam **Available** to students. Finish adding questions before inviting students to begin. Each attempt keeps the question list it had at the start.

**Example question for a Data Structures exam**

Which data structure is typically used for breadth-first search?

| A | B | C | D |
| --- | --- | --- | --- |
| Stack | Queue | Heap | Binary search tree |

Mark **B — Queue** as correct.

### 4. Review performance

Open **Analytics** to see total attempts, the number of distinct students tested and the overall average. The exam table shows the attempt count and the average, lowest and highest percentage scores for each exam.

![Administrator analytics with illustrative scores for six exams](docs/analytics.png)

## Student guide

1. **Sign in or register.** Open [Examdesk](http://localhost:8000), choose **Create student account**, enter your email and password, then select **Create account**. Returning students can sign in directly.
2. **Find your exam.** In **My exams**, search by title and check the number of questions and time limit.
3. **Confirm your start.** Select **Start exam** to read the rules. Choose **Cancel** to go back or **Begin exam** to start the timer and use your single attempt.
4. **Answer the questions.** Select one option per question. Use **Previous**, **Next** or the numbered buttons in **Question overview** to navigate. Check for **All answers saved**. If a save fails, reconnect and select **Retry save**.
5. **Submit once.** Select **Submit exam** and review the unanswered count. Choose **Keep working** to return or **Submit now** to finish.
6. **Review your score.** Open **View result** on the exam card or go to **Results**. Each question shows your answer and whether it was correct, incorrect or skipped.

![Timed exam showing a selected answer, countdown and question navigation](docs/exam.png)

### One attempt per student per exam

| Event | What happens |
| --- | --- |
| Refresh, close the browser or sign in again | **Resume exam** reopens the same attempt. The original deadline stays in effect. |
| Hide the exam tab three times | The third recorded switch ends the attempt and grades saved answers. |
| Run out of time | The server grades the last saved answers and ignores late changes. |
| Submit or reopen a completed exam | **View result** opens the existing score. A second attempt is unavailable. |

Each correct answer earns **1 point**. Wrong and skipped answers earn **0 points**. A score of 4 out of 5 is 80%. Analytics average individual percentage scores so exams with different question counts remain comparable.

## Tech stack

| Layer | Technology | Role |
| --- | --- | --- |
| Frontend | HTML5, CSS, JavaScript, Jinja2 | Responsive pages, countdown, question navigation and autosave |
| Backend | Python, Flask | Request handling, role-specific routes and server-side grading |
| Authentication | Flask-Login, Werkzeug | Login sessions and password hashing |
| Form protection | Flask-WTF | CSRF validation for forms and answer saves |
| Data storage | SQLite, SQLAlchemy, Flask-SQLAlchemy | Persistent accounts, exams, attempts, results and aggregate queries |
| Testing and CI | Python unittest, GitHub Actions | Automated workflow tests on Python 3.11, 3.12 and 3.13 |
| Deployment | Gunicorn | Optional WSGI server for running the Flask app |

## Architecture

Examdesk runs as one Flask application. Flask serves Jinja-rendered HTML for full pages and returns JSON for autosaves. The browser displays the countdown. The server controls the deadline, records answers and calculates the final score.

```mermaid
flowchart TD
    Browser["Browser · HTML, CSS and JavaScript"]
    App["Flask application · app.py"]
    Auth["Authentication · auth.py"]
    Admin["Exam management · admin.py"]
    Student["Attempts and grading · student.py"]
    Models["SQLAlchemy models · models.py"]
    DB[("SQLite · database.db")]

    Browser <-->|"HTTP requests, HTML and JSON"| App
    App --> Auth
    App --> Admin
    App --> Student
    Auth --> Models
    Admin --> Models
    Student --> Models
    Models <--> DB
```

### How an attempt becomes a result

1. **Start.** The server checks the student and exam for an existing result or unfinished attempt. A new `Attempt` stores the question IDs and deadline.
2. **Save.** JavaScript sends selections to the student route. The server checks ownership and time before updating the stored choices.
3. **Grade.** The server compares saved choices with the answer key. It writes one `Result` and an `Answer` for every question in the same transaction. Repeated submissions return the existing result.
4. **Report.** Students can review their own results. Administrators see aggregate scores grouped by exam.

If the browser closes, the next visit to that attempt, the student's dashboard or results list, or the admin analytics page finalizes expired attempts.

<details>
<summary>Project files and database models</summary>

| Path | Responsibility |
| --- | --- |
| `app.py`, `config.py` | Application factory, configuration, error pages and CLI |
| `auth.py`, `admin_required.py` | Account creation, sign-in and role checks |
| `admin.py` | Exam creation, question entry and analytics |
| `student.py` | Attempts, autosave, grading and result history |
| `models.py` | Six models named User, Exam, Question, Attempt, Result and Answer |
| `templates/`, `static/` | Jinja views, styles, scripts, icons and fonts |
| `tests/test_workflows.py` | Automated tests for admin and student workflows |

</details>

## Testing

Run the suite from the project directory with the virtual environment active.

```bash
python3 -m unittest discover -s tests -v
```

The tests use isolated in-memory databases. They cover access controls, answer recovery, duplicate submissions, deadlines, the one-attempt rule and analytics. GitHub Actions runs the suite on pushes and pull requests.

## Configuration and upgrades

- **Existing installations.** Stop the old app and back up `database.db`. Keep it beside `app.py` to preserve accounts, exams and scores. Earlier results count toward the attempt limit. If several results exist for one exam, the dashboard links to the latest and history retains all of them.
- **Schema changes.** Startup creates missing tables but does not add constraints to existing tables. Finish exams that use the original session-only timer before upgrading. Review older administrator accounts before sharing access.
- **Environment.** Set a persistent random `SECRET_KEY` across workers. The local fallback changes on restart. Set `HTTPS_ONLY=1` behind HTTPS. Use `DATABASE_URL` to override SQLite storage and `PORT` to change the default port of 8000.
- **Serving the app.** To try Gunicorn locally, run `gunicorn --bind 127.0.0.1:8000 'app:create_app()'`. Use persistent database storage and a migration plan before publishing.
- **Exam integrity.** Visibility tracking and clipboard restrictions run in the browser. They cannot verify a student's identity or guarantee exam integrity.

---

Built by [Krishna Verma](https://github.com/krishnavermac) · Electronics and Communication Engineering, IIIT Allahabad

[DM Sans license](static/fonts/LICENSE.txt) · [Lucide icon license](static/img/lucide-license.txt)
