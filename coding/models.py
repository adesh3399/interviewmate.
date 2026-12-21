from django.conf import settings
from django.db import models


class CodingProblem(models.Model):
    title = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    difficulty = models.CharField(max_length=1, choices=[("E", "Easy"), ("M", "Medium"), ("H", "Hard")], default="E")
    topic = models.CharField(max_length=40, default="General")
    description = models.TextField()
    function_name = models.CharField(max_length=60, help_text="Function the student must define.")
    starter_code = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class TestCase(models.Model):
    __test__ = False

    problem = models.ForeignKey(CodingProblem, on_delete=models.CASCADE, related_name="test_cases")
    args_json = models.TextField(help_text='JSON list of arguments, e.g. [5, 3] or ["abc"]')
    expected_json = models.TextField(help_text="JSON of the expected return value, e.g. 8 or true")
    is_hidden = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.problem}: {self.args_json}"


class Submission(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="submissions")
    problem = models.ForeignKey(CodingProblem, on_delete=models.CASCADE, related_name="submissions")
    code = models.TextField()
    passed = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_correct(self):
        return self.total > 0 and self.passed == self.total
