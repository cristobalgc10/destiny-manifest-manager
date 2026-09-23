from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from admin_portal.operations.views import captures_page, dashboard, request_action, run_page, runs_page, schedule_page


urlpatterns = [
    path("admin/", dashboard, name="portal_dashboard"),
    path("admin/schedule/", schedule_page, name="portal_schedule"),
    path("admin/captures/", captures_page, name="portal_captures"),
    path("admin/runs/", runs_page, name="portal_runs"),
    path("admin/runs/<uuid:run_id>/", run_page, name="portal_run"),
    path("admin/actions/<str:kind>/", request_action, name="portal_action"),
    path("admin/login/", LoginView.as_view(template_name="operations/login.html"), name="portal_login"),
    path("admin/logout/", LogoutView.as_view(), name="portal_logout"),
]
