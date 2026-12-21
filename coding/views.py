from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from .models import CodingProblem, Submission
from .runner import run_tests


@login_required
def problem_list(request):
    subs = Submission.objects.filter(user=request.user).select_related("problem")
    solved_ids = {s.problem_id for s in subs if s.is_correct}
    attempted_ids = {s.problem_id for s in subs}
    problems = list(CodingProblem.objects.filter(is_active=True).order_by("id"))
    for p in problems:
        p.status = "solved" if p.pk in solved_ids else "attempted" if p.pk in attempted_ids else "todo"
    topics = sorted({p.topic for p in problems})
    levels = {"E": [0, 0], "M": [0, 0], "H": [0, 0]}
    for p in problems:
        levels[p.difficulty][1] += 1
        levels[p.difficulty][0] += p.pk in solved_ids
    return render(request, "coding/list.html", {
        "problems": problems, "topics": topics, "solved": len(solved_ids), "total": len(problems),
        "levels": [("Easy", "E", *levels["E"]), ("Medium", "M", *levels["M"]), ("Hard", "H", *levels["H"])],
    })


@login_required
def problem_detail(request, slug):
    problem = get_object_or_404(CodingProblem, slug=slug, is_active=True)
    code = problem.starter_code
    results, submission = [], None

    if request.method == "POST":
        code = request.POST.get("code", "")[:10000]
        passed, total, error, results = run_tests(code, problem.function_name, problem.test_cases.all())
        submission = Submission.objects.create(
            user=request.user, problem=problem, code=code, passed=passed, total=total, error=error)
    else:
        last = problem.submissions.filter(user=request.user).first()
        if last:
            code = last.code  # resume where the student left off

    is_solved = any(s.is_correct for s in problem.submissions.filter(user=request.user))
    visible = problem.test_cases.filter(is_hidden=False)[:2]
    return render(request, "coding/detail.html", {
        "problem": problem, "code": code, "results": results, "submission": submission,
        "history": problem.submissions.filter(user=request.user)[:5], "is_solved": is_solved,
        "examples": visible,
        "next_problem": CodingProblem.objects.filter(is_active=True, pk__gt=problem.pk).order_by("id").first(),
        "prev_problem": CodingProblem.objects.filter(is_active=True, pk__lt=problem.pk).order_by("-id").first(),
    })
