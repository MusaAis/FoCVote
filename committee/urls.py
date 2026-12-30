"""Committee and system administrator URLs."""
from django.urls import path

from results import views as results

from . import views

app_name = "committee"
urlpatterns = [
    path("committee/", views.dashboard, name="dashboard"),
    path("committee/turnout/", results.turnout, name="turnout"),
    path("committee/audit/", results.audit, name="audit"),
    path("system/", views.system, name="system"),
    path("system/committee/", views.members, name="members"),
    path("system/committee/history/", views.history, name="history"),
    path("system/committee/appoint/", views.appoint, name="appoint"),
    path("system/committee/appoint/<int:pk>/", views.appoint_confirm, name="appoint_confirm"),
    path("system/committee/<int:pk>/remove/", views.remove, name="remove"),
    path("system/committee/<int:pk>/chair/", views.chair, name="chair"),
    path("system/audit/", results.system_audit, name="system_audit"),
]
