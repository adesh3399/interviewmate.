from django.contrib import admin
from .models import InterviewQuestion, MockInterview


@admin.register(InterviewQuestion)
class InterviewQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "category", "is_active")
    list_filter = ("category", "is_active")


@admin.register(MockInterview)
class MockInterviewAdmin(admin.ModelAdmin):
    list_display = ("user", "category", "status", "started_at")
