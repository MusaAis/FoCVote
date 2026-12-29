"""Result URLs."""
from django.urls import path

from . import views

app_name = "results"
urlpatterns = [
    path("turnout/", views.turnout, name="turnout"),
    path("audit/", views.audit, name="audit"),
    path("<int:pk>/", views.results, name="results"),
    path("<int:pk>/csv/", views.export, name="export"),
    path("<int:pk>/publish/", views.publish, name="publish"),
]
