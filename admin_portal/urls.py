from django.urls import path
from admin_portal.operations.security import RateLimitedLoginView, AuditedLogoutView

from admin_portal.operations.views import (
    captures_page, changes_page, compare_page, dashboard, definition_page, explore_page,
    request_action, run_page, runs_page, schedule_page, telegram_page, telegram_test,
)


urlpatterns = [
    path("admin/", dashboard, name="portal_dashboard"),
    path("admin/schedule/", schedule_page, name="portal_schedule"),
    path("admin/captures/", captures_page, name="portal_captures"),
    path("admin/explore/", explore_page, name="portal_explore"),
    path("admin/definition/", definition_page, name="portal_definition"),
    path("admin/compare/", compare_page, name="portal_compare"),
    path("admin/changes/", changes_page, name="portal_changes"),
    path("admin/telegram/", telegram_page, name="portal_telegram"),
    path("admin/telegram/test/", telegram_test, name="portal_telegram_test"),
    path("admin/runs/", runs_page, name="portal_runs"),
    path("admin/runs/<uuid:run_id>/", run_page, name="portal_run"),
    path("admin/actions/<str:kind>/", request_action, name="portal_action"),
    path("admin/login/", RateLimitedLoginView.as_view(), name="portal_login"),
    path("admin/logout/", AuditedLogoutView.as_view(), name="portal_logout"),
]
