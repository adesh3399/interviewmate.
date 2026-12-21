from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .stats import build_stats


def landing(request):
    return render(request, "dashboard/landing.html")


@login_required
def home(request):
    return render(request, "dashboard/home.html", build_stats(request.user))
