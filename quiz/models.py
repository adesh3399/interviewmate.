from django.conf import settings
from django.db import models

from questions.models import Category, Option, Question


class TestAttempt(models.Model):
    __test__ = False  # stop pytest from treating this as a test class

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attempts")
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    total = models.PositiveIntegerField(default=0)
    score = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    @property
    def percent(self):
        return round(self.score * 100 / self.total) if self.total else 0

    def __str__(self):
        return f"{self.user} - {self.category} ({self.score}/{self.total})"


class AttemptAnswer(models.Model):
    attempt = models.ForeignKey(TestAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(Option, null=True, blank=True, on_delete=models.SET_NULL)
    is_correct = models.BooleanField(default=False)
