from django.contrib import admin
from .models import CodingProblem, Submission, TestCase


class TestCaseInline(admin.TabularInline):
    model = TestCase
    extra = 3


@admin.register(CodingProblem)
class CodingProblemAdmin(admin.ModelAdmin):
    list_display = ("title", "difficulty", "is_active")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [TestCaseInline]


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ("user", "problem", "passed", "total", "created_at")
    list_filter = ("problem",)
