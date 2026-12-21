from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from coding.models import CodingProblem, Submission
from dashboard.stats import _streaks
from interviews.models import MockInterview
from questions.models import Category, Question
from quiz.models import TestAttempt


class FullFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)

    def setUp(self):
        r = self.client.post("/accounts/register/", {
            "username": "asha", "first_name": "Asha", "email": "asha@example.com",
            "password1": "Str0ng!pass99", "password2": "Str0ng!pass99"})
        self.assertRedirects(r, "/dashboard/")

    # ---- data volume promised to the student
    def test_question_bank_sizes(self):
        for slug in ["python", "java", "javascript", "c", "cpp", "html-css", "sql", "django"]:
            self.assertEqual(Question.objects.filter(category__slug=slug).count(), 100, slug)
        self.assertGreaterEqual(CodingProblem.objects.count(), 300)
        from interviews.models import InterviewQuestion
        self.assertGreaterEqual(InterviewQuestion.objects.count(), 300)
        for q in Question.objects.all()[:50]:
            self.assertEqual(q.options.count(), 4)
            self.assertEqual(q.options.filter(is_correct=True).count(), 1)

    def test_seed_is_idempotent(self):
        before = (Question.objects.count(), CodingProblem.objects.count())
        call_command("seed_data", verbosity=0)
        self.assertEqual(before, (Question.objects.count(), CodingProblem.objects.count()))

    # ---- every page renders
    def test_pages_render(self):
        for url in ["/", "/dashboard/", "/quiz/", "/coding/", "/interview/", "/coding/add-two-numbers/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.client.logout()
        for url in ["/", "/accounts/login/", "/accounts/register/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_login_logout_and_bad_login(self):
        self.client.post("/accounts/logout/")
        r = self.client.post("/accounts/login/", {"username": "asha", "password": "wrong"})
        self.assertContains(r, "form-error")
        r = self.client.post("/accounts/login/", {"username": "asha", "password": "Str0ng!pass99"})
        self.assertRedirects(r, "/dashboard/")

    def test_register_validation(self):
        self.client.logout()
        r = self.client.post("/accounts/register/", {
            "username": "x", "first_name": "X", "email": "asha@example.com",
            "password1": "abc", "password2": "abd"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="x").exists())

    def test_login_required(self):
        self.client.logout()
        for url in ["/dashboard/", "/quiz/", "/coding/", "/interview/"]:
            self.assertEqual(self.client.get(url).status_code, 302, url)

    # ---- tests (MCQ)
    def test_mcq_flow_and_scoring(self):
        r = self.client.post("/quiz/start/python/")
        attempt = TestAttempt.objects.get()
        self.assertRedirects(r, f"/quiz/attempt/{attempt.pk}/")
        self.assertContains(self.client.get(f"/quiz/attempt/{attempt.pk}/"), "Python test")
        data = {f"q{a.question_id}": a.question.correct_option.pk for a in attempt.answers.all()}
        self.client.post(f"/quiz/attempt/{attempt.pk}/", data)
        attempt.refresh_from_db()
        self.assertEqual((attempt.score, attempt.total), (10, 10))
        self.assertEqual(self.client.get(f"/quiz/attempt/{attempt.pk}/result/").status_code, 200)
        self.assertRedirects(self.client.get(f"/quiz/attempt/{attempt.pk}/"), f"/quiz/attempt/{attempt.pk}/result/")
        other = User.objects.create_user("bob", password="x")
        self.client.force_login(other)
        self.assertEqual(self.client.get(f"/quiz/attempt/{attempt.pk}/result/").status_code, 404)

    def test_test_size_choice(self):
        self.client.post("/quiz/start/java/", {"count": "30"})
        self.assertEqual(TestAttempt.objects.get().total, 30)
        self.client.post("/quiz/start/java/", {"count": "999"})  # invalid sizes fall back to the default
        self.assertEqual(TestAttempt.objects.order_by("-pk").first().total, 10)

    def test_partial_and_blank_answers(self):
        self.client.post("/quiz/start/sql/")
        attempt = TestAttempt.objects.get()
        self.client.post(f"/quiz/attempt/{attempt.pk}/", {})
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 0)
        self.assertIsNotNone(attempt.finished_at)

    # ---- dashboard
    def test_dashboard_with_activity(self):
        self.client.post("/quiz/start/sql/")
        attempt = TestAttempt.objects.get()
        data = {f"q{a.question_id}": a.question.correct_option.pk for a in attempt.answers.all()}
        self.client.post(f"/quiz/attempt/{attempt.pk}/", data)
        self.client.post("/coding/add-two-numbers/", {"code": "def add(a, b):\n    return a + b\n"})
        r = self.client.get("/dashboard/")
        self.assertContains(r, "First Steps")
        self.assertEqual(r.context["streak"], 1)
        self.assertEqual(r.context["tests_taken"], 1)
        self.assertEqual(r.context["problems_solved"], 1)
        self.assertEqual(r.context["xp"], 10 * 10 + 30)
        self.assertEqual(r.context["overall"], 100)

    def test_streak_math(self):
        today = timezone.localdate()
        days = {today, today - timedelta(1), today - timedelta(2), today - timedelta(5)}
        self.assertEqual(_streaks(days), (3, 3))
        self.assertEqual(_streaks({today - timedelta(1)}), (1, 1))  # yesterday still keeps the streak alive
        self.assertEqual(_streaks({today - timedelta(3)}), (0, 1))
        self.assertEqual(_streaks(set()), (0, 0))

    # ---- coding
    def test_coding_correct_wrong_and_timeout(self):
        url = "/coding/add-two-numbers/"
        self.client.post(url, {"code": "def add(a, b):\n    return a + b\n"})
        self.assertTrue(Submission.objects.first().is_correct)
        self.client.post(url, {"code": "def add(a, b):\n    return a - b\n"})
        self.assertFalse(Submission.objects.first().is_correct)
        self.client.post(url, {"code": "def add(a, b):\n    while True: pass\n"})
        self.assertIn("Time limit", Submission.objects.first().error)
        self.client.post(url, {"code": "def add(a, b)\n    return 1"})
        self.assertTrue(Submission.objects.first().error)

    def test_every_problem_has_valid_tests_and_starter(self):
        for p in CodingProblem.objects.all():
            self.assertIn(f"def {p.function_name}(", p.starter_code, p.slug)
            self.assertGreaterEqual(p.test_cases.count(), 4, p.slug)
            self.assertEqual(p.test_cases.filter(is_hidden=True).count(), 1, p.slug)

    def test_coding_list_filters_data(self):
        r = self.client.get("/coding/")
        self.assertEqual(r.context["total"], CodingProblem.objects.count())
        self.assertGreaterEqual(len(r.context["topics"]), 8)

    # ---- mock interview
    def test_mock_interview_flow(self):
        self.client.post("/interview/start/python/", {"count": "8"})
        iv = MockInterview.objects.get()
        self.assertEqual(iv.responses.count(), 8)
        self.client.post(f"/interview/{iv.pk}/answer/", {f"a{r.pk}": "my answer" for r in iv.responses.all()})
        iv.refresh_from_db()
        self.assertEqual(iv.status, "R")
        self.assertContains(self.client.get(f"/interview/{iv.pk}/review/"), "Model answer")
        self.client.post(f"/interview/{iv.pk}/review/", {f"r{r.pk}": "4" for r in iv.responses.all()})
        iv.refresh_from_db()
        self.assertEqual((iv.status, iv.average_rating), ("D", 4.0))

    def test_every_interview_category_can_start(self):
        for c in Category.objects.filter(interview_questions__isnull=False).distinct():
            r = self.client.post(f"/interview/start/{c.slug}/")
            self.assertEqual(r.status_code, 302, c.slug)
