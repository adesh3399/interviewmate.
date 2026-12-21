from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from questions.models import Category
from questions.utils import group_by_kind

from .models import InterviewQuestion, InterviewResponse, MockInterview


@login_required
def home(request):
    categories = Category.objects.annotate(
        n=Count("interview_questions", filter=Q(interview_questions__is_active=True))).filter(n__gt=0)
    return render(request, "interviews/home.html", {
        "groups": group_by_kind(categories), "total": sum(c.n for c in categories),
        "sizes": settings.INTERVIEW_SIZE_CHOICES,
        "past": MockInterview.objects.filter(user=request.user).select_related("category")[:8],
    })


@login_required
@require_POST
def start(request, slug):
    category = get_object_or_404(Category, slug=slug)
    try:
        count = int(request.POST.get("count", settings.QUESTIONS_PER_INTERVIEW))
    except (TypeError, ValueError):
        count = settings.QUESTIONS_PER_INTERVIEW
    if count not in settings.INTERVIEW_SIZE_CHOICES:
        count = settings.QUESTIONS_PER_INTERVIEW
    qs = list(InterviewQuestion.objects.filter(category=category, is_active=True).order_by("?")[:count])
    if not qs:
        messages.error(request, f"No interview questions for {category.name} yet.")
        return redirect("interviews:home")
    with transaction.atomic():
        iv = MockInterview.objects.create(user=request.user, category=category)
        InterviewResponse.objects.bulk_create([InterviewResponse(interview=iv, question=q) for q in qs])
    return redirect("interviews:answer", pk=iv.pk)


@login_required
def answer(request, pk):
    iv = get_object_or_404(MockInterview, pk=pk, user=request.user)
    if iv.status != MockInterview.IN_PROGRESS:
        return redirect("interviews:review", pk=pk)
    responses = list(iv.responses.select_related("question"))
    if request.method == "POST":
        for r in responses:
            r.answer = request.POST.get(f"a{r.pk}", "").strip()[:5000]
            r.save()
        iv.status = MockInterview.REVIEW
        iv.save()
        return redirect("interviews:review", pk=pk)
    return render(request, "interviews/answer.html", {"iv": iv, "responses": responses})


@login_required
def review(request, pk):
    iv = get_object_or_404(MockInterview, pk=pk, user=request.user)
    if iv.status == MockInterview.IN_PROGRESS:
        return redirect("interviews:answer", pk=pk)
    responses = list(iv.responses.select_related("question"))
    if request.method == "POST" and iv.status == MockInterview.REVIEW:
        for r in responses:
            raw = request.POST.get(f"r{r.pk}", "")
            r.self_rating = int(raw) if raw in {"1", "2", "3", "4", "5"} else None
            r.save()
        iv.status = MockInterview.DONE
        iv.finished_at = timezone.now()
        iv.save()
        messages.success(request, "Interview saved. Check your dashboard for progress.")
        return redirect("interviews:review", pk=pk)
    return render(request, "interviews/review.html", {"iv": iv, "responses": responses})
