"""Top-level URL map."""
from django.urls import include, path, re_path
from django.views.generic import RedirectView, TemplateView

urlpatterns = [path("", TemplateView.as_view(template_name="home.html"), name="home"),
               path("", include("accounts.urls")),
               path("", include("agents.urls")),
               path("", include("committee.urls")),
               # Old admin addresses, kept for one release.
               re_path(r"^manage/(?P<rest>(voters|users|elections|agents)/.*)$",
                       RedirectView.as_view(url="/committee/%(rest)s", query_string=True)),
               path("results/turnout/", RedirectView.as_view(url="/committee/turnout/")),
               path("results/audit/", RedirectView.as_view(url="/committee/audit/")),
               path("committee/elections/", include("elections.urls")),
               path("vote/", include("voting.urls")),
               path("results/", include("results.urls"))]
