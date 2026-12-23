from django.urls import path
from admin_portal.operations.security import RateLimitedLoginView, AuditedLogoutView
from admin_portal.operations.totp import otp_page
from admin_portal.operations.bungie_oauth import connect_page, callback_page, report_page, account_page
from admin_portal.operations.public_agenda_view import public_agenda_view
from admin_portal.operations.public_home_view import public_home_view
from admin_portal.operations.public_detail_view import public_detail_view, public_directory_view, public_vendor_history_view
from admin_portal.operations.public_search_view import public_search_view
from admin_portal.operations.public_item_catalog_view import public_item_catalog_view
from admin_portal.operations.public_item_view import (public_item_view, public_item_raw_view,
                                                       public_item_history_view, public_item_compare_view)
from admin_portal.operations.public_calendar_view import public_calendar_view
from admin_portal.operations.public_changes_view import public_changes_detail_view, public_changes_view
from admin_portal.operations.public_sitemap_view import public_sitemap_view
from admin_portal.operations.public_exports_view import public_export_file_view, public_export_index_view
from admin_portal.operations.public_openapi_view import public_openapi_view

from admin_portal.operations.views import (
    brand_image, captures_page, changes_page, compare_page, dashboard, definition_page, explore_page, jobs_page,
    live_activities_page, live_agenda_page, live_capture_request, live_history_page, live_original, live_overview_page, live_schedule_update, live_vendors_page,
    request_action, run_page, runs_page, schedule_page, telegram_page, telegram_test,
)


urlpatterns = [
    path("api/public/home/", public_home_view, name="public_home"),
    path("api/public/search/", public_search_view, name="public_search"),
    path("api/public/items/", public_item_catalog_view, name="public_item_catalog"),
    path("api/public/items/<str:hash>/", public_item_view, name="public_item"),
    path("api/public/items/<str:hash>/raw/", public_item_raw_view, name="public_item_raw"),
    path("api/public/items/<str:hash>/history/", public_item_history_view, name="public_item_history"),
    path("api/public/items/<str:hash>/compare/", public_item_compare_view, name="public_item_compare"),
    path("api/public/changes/", public_changes_view, name="public_changes"),
    path("api/public/changes/<str:capture_id>/", public_changes_detail_view, name="public_changes_detail"),
    path("api/public/sitemap/<str:section>/", public_sitemap_view, name="public_sitemap"),
    path("api/public/agenda/", public_agenda_view, name="public_agenda"),
    path("api/public/calendar/", public_calendar_view, name="public_calendar"),
    path("api/public/activities/", public_directory_view, {"kind": "activities"}, name="public_activities"),
    path("api/public/activities/<str:hash>/", public_detail_view, {"kind": "activities"}, name="public_activity"),
    path("api/public/vendors/", public_directory_view, {"kind": "vendors"}, name="public_vendors"),
    path("api/public/vendors/<str:hash>/history/", public_vendor_history_view, name="public_vendor_history"),
    path("api/public/vendors/<str:hash>/", public_detail_view, {"kind": "vendors"}, name="public_vendor"),
    path("api/public/openapi.json", public_openapi_view, name="public_openapi"),
    path("api/public/exports/", public_export_index_view, name="public_exports"),
    path("api/public/exports/<str:name>", public_export_file_view, name="public_export_file"),
    path("admin/brand/universo-destiny-ivory-gold.png", brand_image, name="portal_brand"),
    path("admin/", dashboard, name="portal_dashboard"),
    path("admin/jobs/", jobs_page, name="portal_jobs"),
    path("admin/bungie/connect/", connect_page, name="portal_bungie_connect"),
    path("admin/bungie/account/", account_page, name="portal_bungie_account"),
    path("admin/bungie/callback/", callback_page, name="portal_bungie_callback"),
    path("admin/bungie/report/<uuid:run_id>/", report_page, name="portal_bungie_report"),
    path("admin/live/", live_overview_page, name="portal_live"),
    path("admin/live/activities/", live_activities_page, name="portal_live_activities"),
    path("admin/live/vendors/", live_vendors_page, name="portal_live_vendors"),
    path("admin/live/agenda/", live_agenda_page, name="portal_live_agenda"),
    path("admin/live/history/", live_history_page, name="portal_live_history"),
    path("admin/live/capture/", live_capture_request, name="portal_live_capture"),
    path("admin/live/schedule/", live_schedule_update, name="portal_live_schedule"),
    path("admin/live/original/<int:observation_id>/", live_original, name="portal_live_original"),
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
    path("admin/login/otp/", otp_page, name="portal_login_otp"),
    path("admin/logout/", AuditedLogoutView.as_view(), name="portal_logout"),
]
