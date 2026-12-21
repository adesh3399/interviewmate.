from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("accounts/", include("django.contrib.auth.urls")),
    path("quiz/", include("quiz.urls")),
    path("coding/", include("coding.urls")),
    path("interview/", include("interviews.urls")),
    path("", include("dashboard.urls")),
]
