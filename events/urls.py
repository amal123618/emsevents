
from django.urls import path
from . import views

app_name = 'events'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('admin-login/', views.admin_login_view, name='admin_login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/student/', views.register_student, name='register_student'),
    path('register/teacher/', views.register_teacher, name='register_teacher'),
    path('register/parent/', views.register_parent, name='register_parent'),

    path('', views.event_list, name='event_list'),
    path('<int:pk>/', views.event_detail, name='event_detail'),
    path('<int:pk>/register/', views.register_for_event, name='register'),
    path('<int:pk>/unregister/', views.unregister_from_event, name='unregister'),
    path('create/', views.create_event, name='create_event'),
    path('my-events/', views.my_events, name='my_events'),
    path('dashboard/teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('teacher/events/<int:pk>/participants/', views.teacher_event_participants, name='teacher_event_participants'),
    path('teacher/events/<int:event_pk>/participants/<int:user_pk>/remove/', views.teacher_remove_participant, name='teacher_remove_participant'),
    path('teacher/events/<int:pk>/materials/', views.upload_event_material, name='upload_event_material'),
    path('dashboard/student/', views.student_dashboard, name='student_dashboard'),
    path('dashboard/parent/', views.parent_dashboard, name='parent_dashboard'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/<int:pk>/delete/', views.delete_notification, name='notification_delete'),
    path('notifications/mark-all-read/', views.mark_all_notifications_read, name='notifications_mark_all_read'),

    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/events/create/', views.admin_create_event, name='admin_create_event'),
    path('admin/events/<int:pk>/edit/', views.admin_edit_event, name='admin_edit_event'),
    path('admin/events/<int:pk>/delete/', views.admin_delete_event, name='admin_delete_event'),
    path('dashboard/admin/calendar/<str:view_type>/', views.admin_event_calendar, name='admin_event_calendar'),
    path('admin/approvals/', views.admin_event_approval_list, name='admin_approval_list'),
    path('admin/approve/<int:pk>/', views.approve_event, name='approve_event'),
    path('admin/reject/<int:pk>/', views.reject_event, name='reject_event'),

    path('<int:pk>/feedback/', views.submit_feedback, name='submit_feedback'),
]
