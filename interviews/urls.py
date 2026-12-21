from django.urls import path
from . import views

app_name = "interviews"
urlpatterns = [
    path("", views.home, name="home"),
    path("start/<slug:slug>/", views.start, name="start"),
    path("<int:pk>/answer/", views.answer, name="answer"),
    path("<int:pk>/review/", views.review, name="review"),
]
