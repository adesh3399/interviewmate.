"""Loads the question banks: categories, MCQs, interview questions and coding problems.

Safe to run many times: existing items are skipped (MCQs/interview questions are matched by
text, coding problems by slug and refreshed).
Options:  --reset-coding  delete all coding problems first
"""
import json
import random
from pathlib import Path

from django.apps import apps
from django.core.management.base import BaseCommand
from django.db import transaction

from coding.models import CodingProblem, TestCase
from interviews.models import InterviewQuestion
from questions.models import Category, Option, Question

# name -> (slug, kind, icon, description, mcq file or None)
CATEGORIES = [
    ("Python", "python", "language", "🐍", "Core Python, data structures and OOP", "python.txt"),
    ("Java", "java", "language", "☕", "OOP, collections, exceptions and multithreading", "java.txt"),
    ("JavaScript", "javascript", "language", "🟨", "ES6+, DOM, async and the browser", "javascript.txt"),
    ("C", "c", "language", "🔧", "Pointers, memory, arrays and structures", "c.txt"),
    ("C++", "cpp", "language", "⚙️", "OOP, STL, templates and smart pointers", "cpp.txt"),
    ("HTML & CSS", "html-css", "language", "🎨", "Markup, layout, Flexbox, Grid and responsive design", "html-css.txt"),
    ("Django", "django", "framework", "🌿", "Models, views, templates, ORM and forms", "django.txt"),
    ("SQL", "sql", "database", "🗄️", "Queries, joins, normalization and transactions", "sql.txt"),
    ("MySQL", "mysql", "database", "🐬", "MySQL engines, indexing and administration", None),
    ("MongoDB", "mongodb", "database", "🍃", "Documents, aggregation, sharding and replication", None),
    ("PostgreSQL", "postgresql", "database", "🐘", "MVCC, JSONB, indexes and extensions", None),
    ("Git & GitHub", "git-github", "tool", "🔀", "Branching, merging, rebasing and pull requests", None),
    ("Docker", "docker", "tool", "🐳", "Images, containers, volumes and Compose", None),
    ("Linux", "linux", "tool", "🐧", "Commands, permissions, processes and cron", None),
    ("HR & Behavioral", "hr-behavioral", "domain", "🤝", "Common HR and behavioral interview questions", None),
    ("Data Structures & Algorithms", "dsa", "domain", "🧩", "Complexity, sorting, trees, graphs and DP", None),
    ("Web Development", "web-development", "domain", "🌐", "HTTP, REST, security and rendering", None),
    ("Data Science", "data-science", "domain", "📊", "ML basics, evaluation metrics and Pandas", None),
    ("Software Testing", "software-testing", "domain", "🧪", "Test levels, techniques and automation", None),
    ("DevOps & Cloud", "devops-cloud", "domain", "☁️", "CI/CD, IaC, Kubernetes and cloud basics", None),
]


class Command(BaseCommand):
    help = "Load categories, MCQs, interview questions and coding problems."

    def add_arguments(self, parser):
        parser.add_argument("--reset-coding", action="store_true", help="Delete existing coding problems first.")

    @transaction.atomic
    def handle(self, *args, **opts):
        root = Path(apps.get_app_config("questions").path).parent
        cats = {}
        for name, slug, kind, icon, desc, _ in CATEGORIES:
            cat = Category.objects.filter(slug=slug).first() or Category.objects.filter(name=name).first()
            if cat is None:
                cat = Category(name=name, slug=slug)
            cat.kind, cat.icon, cat.description = kind, icon, desc
            cat.save()
            cats[name] = cat

        # ---- MCQs -------------------------------------------------------------------
        added = 0
        for name, slug, kind, icon, desc, fname in CATEGORIES:
            if not fname:
                continue
            existing = set(Question.objects.filter(category=cats[name]).values_list("text", flat=True))
            rng = random.Random(slug)
            for i, line in enumerate((root / "questions" / "data" / "mcq" / fname).read_text().splitlines()):
                parts = [p.strip() for p in line.split(" @@ ")]
                if len(parts) != 5:
                    continue
                text = parts[0].replace("\\n", "\n")
                if text in existing:
                    continue
                difficulty = "E" if i < 40 else "M" if i < 80 else "H"
                q = Question.objects.create(category=cats[name], text=text, difficulty=difficulty)
                options = [(parts[1], True)] + [(w, False) for w in parts[2:]]
                rng.shuffle(options)  # stored order is random, so the correct answer is not always first
                Option.objects.bulk_create([Option(question=q, text=t, is_correct=c) for t, c in options])
                added += 1
        self.stdout.write(f"MCQs added: {added}")

        # ---- Interview questions ------------------------------------------------------
        added, current = 0, None
        for line in (root / "interviews" / "data" / "interview_bank.txt").read_text().splitlines():
            if line.startswith("## "):
                current = cats[line[3:].strip()]
            elif " @@ " in line and current:
                q, a = line.split(" @@ ", 1)
                _, created = InterviewQuestion.objects.get_or_create(
                    category=current, text=q.strip(), defaults={"model_answer": a.strip()})
                added += created
        self.stdout.write(f"Interview questions added: {added}")

        # ---- Coding problems ------------------------------------------------------------
        if opts["reset_coding"]:
            CodingProblem.objects.all().delete()
        problems = json.loads((root / "coding" / "data" / "problems.json").read_text())
        for p in problems:
            prob, _ = CodingProblem.objects.update_or_create(slug=p["slug"], defaults=dict(
                title=p["title"], difficulty=p["difficulty"], topic=p["topic"], description=p["description"],
                function_name=p["function_name"], starter_code=p["starter"], is_active=True))
            prob.test_cases.all().delete()
            TestCase.objects.bulk_create([
                TestCase(problem=prob, args_json=c["args"], expected_json=c["expected"], is_hidden=c["hidden"])
                for c in p["cases"]])
        self.stdout.write(f"Coding problems loaded: {len(problems)}")
        self.stdout.write(self.style.SUCCESS("Sample data loaded."))
