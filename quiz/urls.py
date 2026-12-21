from django.urls import path
from . import views

app_name = "quiz"
urlpatterns = [
    path("", views.topic_list, name="topics"),
    path("start/<slug:slug>/", views.start, name="start"),
    path("attempt/<int:pk>/", views.take, name="take"),
    path("attempt/<int:pk>/result/", views.result, name="result"),
]
