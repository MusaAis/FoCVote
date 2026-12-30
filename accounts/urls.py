"""URLs for sign-up, login, profile and the committee's voter and account pages."""
from django.urls import path

from . import views

app_name = "accounts"
urlpatterns = [
    path("signup/", views.signup, name="signup"),
    path("verify/", views.verify, name="verify"),
    path("resend/", views.resend, name="resend"),
    path("set-password/", views.set_password, name="set_password"),
    path("forgot/", views.forgot, name="forgot"),
    path("login/", views.log_in, name="login"),
    path("logout/", views.log_out, name="logout"),
    path("profile/", views.profile, name="profile"),
    path("profile/email/", views.change_email, name="change_email"),
    path("profile/email/confirm/", views.confirm_email, name="confirm_email"),
    path("committee/voters/", views.voters, name="voters"),
    path("committee/voters/upload/", views.upload, name="upload"),
    path("committee/voters/add/", views.voter_edit, name="voter_add"),
    path("committee/voters/<int:pk>/", views.voter_edit, name="voter_edit"),
    path("committee/voters/<int:pk>/delete/", views.voter_delete, name="voter_delete"),
    path("committee/users/", views.users, name="users"),
    path("committee/users/<int:pk>/toggle/", views.toggle_user, name="toggle_user"),
]
