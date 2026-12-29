"""Voter URLs."""
from django.urls import path

from . import views

app_name = "voting"
urlpatterns = [path("", views.dashboard, name="dashboard"),
               path("<int:pk>/", views.ballot, name="ballot")]
