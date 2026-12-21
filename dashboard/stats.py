"""Builds everything the dashboard shows for one student."""
from collections import Counter
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from coding.models import CodingProblem, Submission
from interviews.models import MockInterview
from questions.models import Category
from quiz.models import TestAttempt

XP_PER_CORRECT_ANSWER = 10
XP_PER_PROBLEM = {"E": 30, "M": 50, "H": 100}
XP_PER_INTERVIEW = 40
DAILY_GOAL = 3
LEVEL_TITLES = ["Rookie", "Learner", "Coder", "Pro", "Expert", "Master", "Legend"]


def _day(dt):
    return timezone.localtime(dt).date()


def _level(xp):
    level = 1 + int((xp / 100) ** 0.5)
    floor, ceiling = (level - 1) ** 2 * 100, level ** 2 * 100
    return {
        "number": level, "title": LEVEL_TITLES[min(level - 1, len(LEVEL_TITLES) - 1)],
        "progress": round((xp - floor) * 100 / (ceiling - floor)), "next_xp": ceiling, "to_next": ceiling - xp,
    }


def _streaks(days):
    """Return (current streak, best streak) from a set of dates with activity."""
    if not days:
        return 0, 0
    today = timezone.localdate()
    cur, d = 0, today if today in days else today - timedelta(days=1)
    while d in days:
        cur, d = cur + 1, d - timedelta(days=1)
    best = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and d - prev == timedelta(days=1) else 1
        best, prev = max(best, run), d
    return cur, best


def build_stats(user):
    attempts = list(TestAttempt.objects.filter(user=user, finished_at__isnull=False)
                    .select_related("category").order_by("finished_at"))
    subs = list(Submission.objects.filter(user=user).select_related("problem").order_by("created_at"))
    interviews = list(MockInterview.objects.filter(user=user, status=MockInterview.DONE)
                      .select_related("category").order_by("finished_at"))

    # ---- coding progress
    solved = {}
    for s in subs:
        if s.is_correct and s.problem_id not in solved:
            solved[s.problem_id] = s
    all_problems = list(CodingProblem.objects.filter(is_active=True).values_list("difficulty", flat=True))
    totals = Counter(all_problems)
    solved_by_level = Counter(s.problem.difficulty for s in solved.values())

    # ---- XP and level
    xp = (sum(a.score for a in attempts) * XP_PER_CORRECT_ANSWER
          + sum(XP_PER_PROBLEM[s.problem.difficulty] for s in solved.values())
          + len(interviews) * XP_PER_INTERVIEW)
    level = _level(xp)

    # ---- activity calendar, streaks, daily goal
    activity = Counter()
    for a in attempts:
        activity[_day(a.finished_at)] += 1
    for s in subs:
        activity[_day(s.created_at)] += 1
    for i in interviews:
        activity[_day(i.finished_at)] += 1
    today = timezone.localdate()
    streak, best_streak = _streaks(set(activity))
    today_count = activity.get(today, 0)

    start = today - timedelta(days=83)
    start -= timedelta(days=(start.weekday() + 1) % 7)  # align first column to Sunday
    heat, d = [], start
    while d <= today:
        c = activity.get(d, 0)
        heat.append({"date": d.strftime("%d %b %Y"), "count": c, "level": 0 if c == 0 else 1 if c == 1 else 2 if c <= 3 else 3 if c <= 6 else 4})
        d += timedelta(days=1)

    # ---- topic skills
    by_cat = {}
    for a in attempts:
        by_cat.setdefault(a.category, []).append(a.percent)
    skills = sorted(({"name": c.name, "icon": c.icon, "avg": round(sum(v) / len(v)), "n": len(v), "best": max(v)}
                     for c, v in by_cat.items()), key=lambda x: -x["avg"])
    overall = round(sum(a.percent for a in attempts) / len(attempts)) if attempts else None

    trend = [{"label": timezone.localtime(a.finished_at).strftime("%d %b"), "value": a.percent, "topic": a.category.name}
             for a in attempts[-40:]]

    # ---- recommendation
    if not attempts:
        reco = {"icon": "🚀", "title": "Take your first test", "text": "Pick a language and answer 10 questions to unlock your skill chart.",
                "url": reverse("quiz:topics"), "cta": "Start a test"}
    else:
        weak = min(skills, key=lambda s: s["avg"])
        if weak["avg"] < 70:
            cat = Category.objects.filter(name=weak["name"]).first()
            reco = {"icon": "🎯", "title": f"Strengthen {weak['name']}", "text": f"Your average is {weak['avg']}%. A focused test will lift it.",
                    "url": reverse("quiz:topics"), "cta": f"Practise {weak['name']}"}
        elif not solved:
            reco = {"icon": "💻", "title": "Try a coding problem", "text": "Your test scores look strong. Time to apply them in code.",
                    "url": reverse("coding:list"), "cta": "Open coding practice"}
        elif not interviews:
            reco = {"icon": "🎤", "title": "Run a mock interview", "text": "Practise explaining answers out loud.",
                    "url": reverse("interviews:home"), "cta": "Start an interview"}
        else:
            attempted = {s["name"] for s in skills}
            fresh = Category.objects.exclude(name__in=attempted).filter(questions__isnull=False).distinct().first()
            reco = {"icon": "🌍", "title": f"Explore {fresh.name}" if fresh else "Raise your best score",
                    "text": "Broaden your skills with a topic you have not tried yet." if fresh else "Retake a test and beat your best score.",
                    "url": reverse("quiz:topics"), "cta": "Choose a topic"}

    # ---- badges
    best_pct = max((a.percent for a in attempts), default=0)
    badge_defs = [
        ("👣", "First Steps", "Finish your first test", len(attempts) >= 1),
        ("📚", "Test Taker", "Finish 5 tests", len(attempts) >= 5),
        ("💯", "Perfectionist", "Score 100% on a test", best_pct == 100),
        ("🌈", "Polyglot", "Take tests in 4 topics", len(by_cat) >= 4),
        ("🧩", "Problem Solver", "Solve a coding problem", len(solved) >= 1),
        ("⚔️", "Code Warrior", "Solve 10 problems", len(solved) >= 10),
        ("🧗", "Hard Mode", "Solve a hard problem", solved_by_level.get("H", 0) >= 1),
        ("🎤", "Interview Ready", "Complete a mock interview", len(interviews) >= 1),
        ("🏅", "Mock Master", "Complete 5 mock interviews", len(interviews) >= 5),
        ("🔥", "On a Roll", "3-day streak", best_streak >= 3),
        ("🗓️", "Week Warrior", "7-day streak", best_streak >= 7),
        ("⭐", "Level 5", "Reach level 5", level["number"] >= 5),
    ]
    badges = [{"icon": i, "title": t, "desc": d, "earned": e} for i, t, d, e in badge_defs]

    # ---- recent activity feed
    feed = []
    for a in attempts[-6:]:
        feed.append((a.finished_at, "📝", f"Scored {a.percent}% in {a.category.name}", reverse("quiz:result", args=[a.pk])))
    for s in list(solved.values())[-6:]:
        feed.append((s.created_at, "💻", f"Solved “{s.problem.title}”", reverse("coding:detail", args=[s.problem.slug])))
    for i in interviews[-6:]:
        feed.append((i.finished_at, "🎤", f"Completed a {i.category.name} interview", reverse("interviews:review", args=[i.pk])))
    feed.sort(key=lambda x: x[0], reverse=True)
    feed = [{"icon": ic, "text": t, "url": u, "when": w} for w, ic, t, u in feed[:8]]

    hour = timezone.localtime().hour
    return {
        "greeting": "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening",
        "xp": xp, "level": level, "streak": streak, "best_streak": best_streak,
        "goal": {"done": min(today_count, DAILY_GOAL), "target": DAILY_GOAL, "pct": round(min(today_count, DAILY_GOAL) * 100 / DAILY_GOAL)},
        "tests_taken": len(attempts), "overall": overall,
        "problems_solved": len(solved), "problems_total": len(all_problems),
        "interviews_done": len(interviews),
        "skills": skills, "heat": heat, "reco": reco, "badges": badges, "badges_earned": sum(b["earned"] for b in badges),
        "feed": feed, "has_data": bool(attempts or subs or interviews),
        "charts": {
            "radar": {"labels": [s["name"] for s in skills], "values": [s["avg"] for s in skills]},
            "trend": trend,
            "topics": sorted({t["topic"] for t in trend}),
            "levels": {"labels": ["Easy", "Medium", "Hard"],
                       "solved": [solved_by_level.get(k, 0) for k in "EMH"],
                       "remaining": [max(totals.get(k, 0) - solved_by_level.get(k, 0), 0) for k in "EMH"]},
        },
    }
