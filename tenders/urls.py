from django.urls import path
from . import views 

urlpatterns = [
    path("", views.index, name='index'),
    path("tenders/", views.tender_list, name="tender_list"),
    path("tenders/<int:tender_id>/", views.tender_detail, name="tender_detail"),
    path("tenders/<int:tender_id>/apply/", views.apply_tender, name="apply_tender"),

    path("contact/", views.contact,  name="contact"),
    path("reports/", views.reports, name="reports"),
    path("suppliers/", views.suppliers, name="suppliers"),
    path("my-applications/", views.my_applications, name="my_applications"),
    path("profile/", views.profile, name="profile"),
    path('payments/', views.payments, name='payments'),

    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),

    path("management/dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("tenders/create/", views.create_tender, name="create_tender"),
    path("tenders/<int:tender_id>/edit/", views.edit_tender, name="edit_tender"),
    path("tenders/<int:tender_id>/action/", views.tender_action, name="tender_action"),

    path("applications/", views.applications_list, name="applications_list"),
    path("applications/<int:app_id>/action/", views.application_action, name="application_action"),
    
    path('application/<int:app_id>/score-details/', views.application_score_details, name='score_details'),

    path("tender/<int:tender_id>/run-phase-1/", views.run_phase_1_eligibility, name="run_phase_1"),
    path("tender/<int:tender_id>/run-phase-2/", views.run_phase_2_award, name="run_phase_2"),

    path('management/tenders/<int:tender_id>/archive/', views.archive_empty_tender, name='archive_tender'),
    path("project-portal/<int:project_id>/", views.project_portal, name="project_portal"),
    path('project/<int:project_id>/pay-advance/', views.pay_advance_10, name='pay_advance_10'),
    path("tasks/<int:task_id>/upload/", views.upload_evidence, name="upload_evidence"),
    path("tasks/<int:task_id>/approve/", views.approve_and_pay_task, name="approve_and_pay_task"),
    path('task/<int:task_id>/reject/', views.reject_task, name='reject_task'),
    path("project/<int:project_id>/final-payout/", views.process_final_90_payout, name="process_final_90_payout"),
    path('project-portal/<int:project_id>/close/', views.close_project_with_rating, name='close_project_with_rating'),
    path("project/<int:project_id>/abandon-payout/", views.abandon_project_payout, name="abandon_project_payout"),
    path("project/<int:project_id>/rate/", views.rate_university, name='rate_university'),
    path('archive/', views.tender_archive, name='tender_history'),
]
