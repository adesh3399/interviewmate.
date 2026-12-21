from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from questions.models import Category, Question
from questions.utils import group_by_kind

from .models import AttemptAnswer, TestAttempt


@login_required
def topic_list(request):
    categories = Category.objects.annotate(
        n=Count("questions", filter=Q(questions__is_active=True))).filter(n__gt=0)
    best = {}
    for a in TestAttempt.objects.filter(user=request.user, finished_at__isnull=False):
        best[a.category_id] = max(best.get(a.category_id, 0), a.percent)
    for c in categories:
        c.best = best.get(c.pk)
    return render(request, "quiz/topics.html", {
        "groups": group_by_kind(categories), "sizes": settings.TEST_SIZE_CHOICES,
        "total_questions": sum(c.n for c in categories),
    })


@login_required
@require_POST
def start(request, slug):
    category = get_object_or_404(Category, slug=slug)
    try:
        count = int(request.POST.get("count", settings.QUESTIONS_PER_TEST))
    except (TypeError, ValueError):
        count = settings.QUESTIONS_PER_TEST
    if count not in settings.TEST_SIZE_CHOICES:
        count = settings.QUESTIONS_PER_TEST
    questions = list(
        Question.objects.filter(category=category, is_active=True).order_by("?")[:count]
    )
    if not questions:
        messages.error(request, f"No questions in {category.name} yet.")
        return redirect("quiz:topics")
    with transaction.atomic():
        attempt = TestAttempt.objects.create(user=request.user, category=category, total=len(questions))
        AttemptAnswer.objects.bulk_create([AttemptAnswer(attempt=attempt, question=q) for q in questions])
    return redirect("quiz:take", pk=attempt.pk)


@login_required
def take(request, pk):
    attempt = get_object_or_404(TestAttempt, pk=pk, user=request.user)
    if attempt.finished_at:
        return redirect("quiz:result", pk=pk)
    answers = list(attempt.answers.select_related("question"))

    if request.method == "POST":
        score = 0
        for ans in answers:
            raw = request.POST.get(f"q{ans.question_id}")
            option = ans.question.options.filter(pk=raw).first() if raw and raw.isdigit() else None
            ans.selected_option = option
            ans.is_correct = bool(option and option.is_correct)
            score += ans.is_correct
            ans.save()
        attempt.score = score
        attempt.finished_at = timezone.now()
        attempt.save()
        return redirect("quiz:result", pk=pk)

    limit = attempt.total * settings.SECONDS_PER_QUESTION
    elapsed = int((timezone.now() - attempt.started_at).total_seconds())
    return render(request, "quiz/take.html", {
        "attempt": attempt, "answers": answers, "seconds_left": max(limit - elapsed, 0), "limit_minutes": limit // 60,
    })


@login_required
def result(request, pk):
    attempt = get_object_or_404(TestAttempt, pk=pk, user=request.user)
    if not attempt.finished_at:
        return redirect("quiz:take", pk=pk)
    answers = attempt.answers.select_related("question", "selected_option")
    return render(request, "quiz/result.html", {"attempt": attempt, "answers": answers})
