from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from clinics import views as clinic_views
from accounts import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("summary/", views.summary, name="summary"),
    path("patients/", clinic_views.patient_list, name="patient_list"),
    path("patients/<int:pk>/", clinic_views.patient_edit, name="patient_edit"),
    path("queue/add/", clinic_views.queue_add, name="queue_add"),
    path("queue/next/", clinic_views.queue_next, name="queue_next"),
    path("queue/<int:pk>/absent/", clinic_views.queue_status,
         {"status": "absent"}, name="queue_absent"),
    path("queue/<int:pk>/cancel/", clinic_views.queue_status,
         {"status": "cancelled"}, name="queue_cancel"),
]