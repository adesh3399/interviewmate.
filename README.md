# InterviewMate

Interview preparation platform for freshers: language-wise tests, coding practice, mock interviews and a gamified performance dashboard.
Built with Python, Django, MySQL, HTML, CSS and JavaScript.

## What is included
| Module | Details |
|---|---|
| Login / Sign up | Split-screen design, floating labels, show/hide password, live password-strength meter, match check |
| Tests (MCQ) | 8 topics x 100 questions (Python, Java, JavaScript, C, C++, HTML & CSS, SQL, Django). Choose 10/20/30/50 questions, countdown timer, question navigator, answer review with filters |
| Coding practice | 318 problems (9 topics, Easy/Medium/Hard), in-browser Python editor, hidden test cases, search/filter, resume last attempt |
| Mock interview | 303 questions in 20 areas: languages, Django, databases (SQL, MySQL, MongoDB, PostgreSQL), tools (Git, Docker, Linux) and domains (HR, DSA, Web, Data Science, Testing, DevOps) |
| Dashboard | XP and levels, daily goal, streaks, skill radar, score trend with topic filter, coding doughnut, 12-week activity heatmap, 12 badges, recommendations, activity feed |
| Admin panel | Add/edit categories, MCQs, interview questions, coding problems and test cases |
| Themes | Light and dark mode (remembered in the browser) |

## Setup
```bash
pip install -r requirements.txt
copy .env.example .env          # Windows  (use cp on Mac/Linux); set USE_SQLITE=1 to skip MySQL
python manage.py migrate
python manage.py seed_data      # loads all 800 MCQs, 303 interview questions, 318 coding problems
python manage.py createsuperuser
python manage.py runserver
```
Open http://127.0.0.1:8000/  (admin: /admin/).

MySQL: `CREATE DATABASE interviewmate CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;` then set the DB_* values in `.env`.

## Upgrading from the first version
`python manage.py migrate` (adds new fields without touching existing data), then `python manage.py seed_data`.
If you only have test data, the cleanest option is to delete `db.sqlite3` and run the setup commands again.

## Adding more content
* MCQs: edit `questions/data/mcq/<topic>.txt` (format: `question @@ correct answer @@ wrong1 @@ wrong2 @@ wrong3`) or use the admin panel, then run `seed_data`.
* Interview questions: edit `interviews/data/interview_bank.txt` (`## Category` headers, lines `question @@ model answer`).
* Coding problems: add a line to a `coding/data/problems_*.txt` file with a reference solution, then run `python coding/data/build_problems.py` (expected outputs are computed automatically) and `seed_data`.

## Tests
`python manage.py test`

## Security note
The coding runner executes code in a subprocess with a timeout. That is fine on your own computer but is NOT a secure sandbox.
Before deploying publicly, run code inside Docker/gVisor or use an execution service such as Judge0.
