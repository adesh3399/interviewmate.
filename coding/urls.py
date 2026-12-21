from django.urls import path
from . import views

app_name = "coding"
urlpatterns = [
    path("", views.problem_list, name="list"),
    path("<slug:slug>/", views.problem_detail, name="detail"),
]
