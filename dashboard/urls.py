from django.urls import path
from . import views
app_name='dashboard'
urlpatterns=[path('',views.RoleDashboardRedirect.as_view(),name='home'),path('school-admin/',views.AdminDashboardView.as_view(),name='admin_dashboard'),path('teacher/',views.TeacherDashboardView.as_view(),name='teacher'),path('parent/',views.ParentDashboardView.as_view(),name='parent'),path('learner/',views.LearnerDashboardView.as_view(),name='learner'),path('classes/<int:class_id>/attendance/',views.attendance_register,name='attendance'),path('classes/<int:class_id>/marks/',views.marks_entry,name='marks'),path('learners/<int:learner_id>/report/',views.term_report,name='term_report'),path('learners/import/',views.import_learners,name='import_learners'),path('manage/',views.school_manage,name='manage')]
