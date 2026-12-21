from django.conf import settings
from django.db import models

from questions.models import Category


class InterviewQuestion(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="interview_questions")
    text = models.TextField()
    model_answer = models.TextField(help_text="Ideal answer shown during self-review.")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.text[:80]


class MockInterview(models.Model):
    IN_PROGRESS, REVIEW, DONE = "P", "R", "D"
    STATUS = [(IN_PROGRESS, "Answering"), (REVIEW, "Self-review"), (DONE, "Completed")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="interviews")
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    status = models.CharField(max_length=1, choices=STATUS, default=IN_PROGRESS)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    @property
    def average_rating(self):
        rated = [r.self_rating for r in self.responses.all() if r.self_rating]
        return round(sum(rated) / len(rated), 1) if rated else None


class InterviewResponse(models.Model):
    interview = models.ForeignKey(MockInterview, on_delete=models.CASCADE, related_name="responses")
    question = models.ForeignKey(InterviewQuestion, on_delete=models.CASCADE)
    answer = models.TextField(blank=True)
    self_rating = models.PositiveSmallIntegerField(null=True, blank=True)  # 1-5
