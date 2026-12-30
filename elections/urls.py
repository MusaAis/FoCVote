"""Committee URLs for elections."""
from django.urls import path

from . import views

app_name = "elections"
urlpatterns = [
    path("", views.election_list, name="list"),
    path("<int:pk>/", views.detail, name="detail"),
    path("add/", views.edit, {"kind": "election"}, name="election_add"),
    path("<int:parent>/positions/add/", views.edit, {"kind": "position"}, name="position_add"),
    path("positions/<int:parent>/candidates/add/", views.edit, {"kind": "candidate"}, name="candidate_add"),
    path("election/<int:pk>/edit/", views.edit, {"kind": "election"}, name="election_edit"),
    path("election/<int:pk>/delete/", views.delete, {"kind": "election"}, name="election_delete"),
    path("position/<int:pk>/edit/", views.edit, {"kind": "position"}, name="position_edit"),
    path("position/<int:pk>/delete/", views.delete, {"kind": "position"}, name="position_delete"),
    path("candidate/<int:pk>/edit/", views.edit, {"kind": "candidate"}, name="candidate_edit"),
    path("candidate/<int:pk>/delete/", views.delete, {"kind": "candidate"}, name="candidate_delete"),
    path("<int:pk>/open/", views.poll, {"action": "open"}, name="open"),
    path("<int:pk>/close/", views.poll, {"action": "close"}, name="close"),
]
