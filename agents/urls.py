"""Agent URLs."""
from django.urls import path

from . import views

app_name = "agents"
urlpatterns = [
    path("agent/", views.desk, name="desk"),
    path("agent/<int:pk>/report/", views.report, name="report"),
    path("agent/<int:pk>/sign/", views.sign, name="sign"),
    path("manage/agents/", views.manage_list, name="list"),
    path("manage/agents/<int:pk>/", views.manage, name="manage"),
    path("manage/agents/candidate/<int:pk>/assign/", views.assign, name="assign"),
    path("manage/agents/<int:pk>/remove/", views.remove, name="remove"),
    path("manage/agents/report/<int:pk>/reply/", views.reply, name="reply"),
]
