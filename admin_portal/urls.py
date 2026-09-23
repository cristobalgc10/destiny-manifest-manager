from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from admin_portal.operations.views import dashboard, schedule_page


urlpatterns = [
    path("admin/", dashboard, name="portal_dashboard"),
    path("admin/schedule/", schedule_page, name="portal_schedule"),
    path("admin/login/", LoginView.as_view(template_name="operations/login.html"), name="portal_login"),
    path("admin/logout/", LogoutView.as_view(), name="portal_logout"),
]
