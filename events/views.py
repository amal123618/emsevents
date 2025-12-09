from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, permission_required, user_passes_test
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from django.core.mail import send_mail
from django.db.models import Q

from .models import Event, EventRegistration, UserProfile, NotificationLog, EventMaterial
from .forms import EventCreateForm, TeacherEventProposalForm, FeedbackForm, UserRegistrationForm, AdminRegistrationForm, EventMaterialForm


def _is_admin(user):
    return user.is_staff or user.is_superuser


def event_list(request):
    events = Event.objects.filter(
        status='APPROVED',
        start_datetime__gte=timezone.now()
    ).order_by('start_datetime')
    return render(request, 'events/event_list.html', {'events': events})


def event_detail(request, pk):
    event = get_object_or_404(Event, pk=pk)
    is_registered = False
    can_register = False
    if request.user.is_authenticated:
        is_registered = EventRegistration.objects.filter(
            event=event, user=request.user, cancelled=False
        ).exists()

        user_role = getattr(getattr(request.user, 'profile', None), 'role', None)
        group = event.participant_group
        if group == 'MIXED':
            can_register = user_role in ['STUDENT', 'TEACHER', 'PARENT']
        elif group == 'STUDENTS':
            can_register = user_role == 'STUDENT'
        elif group == 'TEACHERS':
            can_register = user_role == 'TEACHER'
        elif group == 'PARENTS':
            can_register = user_role == 'PARENT'

        
        if event.start_datetime <= timezone.now():
            can_register = False

    feedbacks = event.feedbacks.select_related('user').order_by('-submitted_at')
    materials = event.materials.all().order_by('-uploaded_at')

    return render(request, 'events/event_detail.html', {
        'event': event,
        'is_registered': is_registered,
        'can_register': can_register,
        'feedbacks': feedbacks,
        'materials': materials,
    })


@login_required
def register_for_event(request, pk):
    event = get_object_or_404(Event, pk=pk, status='APPROVED')

    if not event.registration_required:
        messages.error(request, "Registration not required for this event.")
        return redirect('events:event_detail', pk=pk)

    
    if event.start_datetime <= timezone.now():
        messages.error(request, "Registration closed – this event has already started.")
        return redirect('events:event_detail', pk=pk)

    
    user_role = getattr(getattr(request.user, 'profile', None), 'role', None)
    group = event.participant_group
    allowed = False
    if group == 'MIXED':
        allowed = user_role in ['STUDENT', 'TEACHER', 'PARENT']
    elif group == 'STUDENTS':
        allowed = user_role == 'STUDENT'
    elif group == 'TEACHERS':
        allowed = user_role == 'TEACHER'
    elif group == 'PARENTS':
        allowed = user_role == 'PARENT'

    if not allowed:
        messages.error(request, "You are not allowed to register for this event.")
        return redirect('events:event_detail', pk=pk)

    if event.max_participants and event.registrations.filter(cancelled=False).count() >= event.max_participants:
        messages.error(request, "Registration closed – capacity reached.")
        return redirect('events:event_detail', pk=pk)

    registration, created = EventRegistration.objects.get_or_create(
        event=event, user=request.user
    )
    if not created and registration.cancelled:
        registration.cancelled = False
        registration.save()

   
    if request.user.email:
        local_start = timezone.localtime(event.start_datetime)
        local_end = timezone.localtime(event.end_datetime)
        send_mail(
            subject=f"[EMS] You are registered for: {event.name}",
            message=(
                f"Dear {request.user.username},\n\n"
                f"You have successfully registered for the event '{event.name}'.\n"
                f"Date & Time: {local_start.strftime('%Y-%m-%d %H:%M')} - "
                f"{local_end.strftime('%Y-%m-%d %H:%M')}\n"
                f"Venue: {event.venue}\n\n"
                f"Thank you."
            ),
            from_email='no-reply@emsportal.com',
            recipient_list=[request.user.email],
            fail_silently=True,
        )

    messages.success(request, "You are registered for this event.")
    return redirect('events:event_detail', pk=pk)


@login_required
def unregister_from_event(request, pk):
    event = get_object_or_404(Event, pk=pk)
    try:
        registration = EventRegistration.objects.get(event=event, user=request.user)
        registration.cancelled = True
        registration.save()
        messages.success(request, "You have unregistered from this event.")
    except EventRegistration.DoesNotExist:
        messages.error(request, "You are not registered for this event.")
    return redirect('events:event_detail', pk=pk)


@login_required
def create_event(request):
    
    if not (_is_teacher(request.user) or _is_admin(request.user)):
        messages.error(request, "Only teacher or admin accounts can create events.")
        return redirect('events:event_list')

    if request.method == 'POST':
        form = TeacherEventProposalForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.status = 'PENDING'
            event.save()
            form.save_m2m()
            messages.success(request, "Event created and sent for approval.")
            return redirect('events:teacher_dashboard')
    else:
        form = TeacherEventProposalForm()

    return render(request, 'events/event_form.html', {'form': form})


@login_required
@user_passes_test(_is_admin)
def admin_create_event(request):
    if request.method == 'POST':
        form = EventCreateForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.status = 'APPROVED'
            event.save()
            form.save_m2m()
            parent_profiles = UserProfile.objects.filter(role='PARENT').select_related('user')
            for profile in parent_profiles:
                NotificationLog.objects.create(
                    event=event,
                    recipient=profile.user,
                    channel='SYSTEM',
                    subject=f"Event created: {event.name}",
                    message=f"The event '{event.name}' has been created and is now scheduled.",
                )

            student_profiles = UserProfile.objects.filter(role='STUDENT').select_related('user')
            for profile in student_profiles:
                NotificationLog.objects.create(
                    event=event,
                    recipient=profile.user,
                    channel='SYSTEM',
                    subject=f"Event approved: {event.name}",
                    message=f"The event '{event.name}' has been created.",
                )

            parent_emails = [
                p.user.email for p in parent_profiles
                if getattr(p.user, 'email', None)
            ]
            if parent_emails:
                send_mail(
                    subject=f"[EMS] Event created: {event.name}",
                    message=(
                        f"The event '{event.name}' has been created and is now scheduled for registration.\n"
                        f"Date & Time: {event.start_datetime.strftime('%Y-%m-%d %H:%M')} - "
                        f"{event.end_datetime.strftime('%Y-%m-%d %H:%M')}\n"
                        f"Venue: {event.venue}"
                    ),
                    from_email='no-reply@emsportal.com',
                    recipient_list=parent_emails,
                    fail_silently=True,
                )

            student_emails = [
                p.user.email for p in student_profiles
                if getattr(p.user, 'email', None)
            ]
            if student_emails:
                send_mail(
                    subject=f"[EMS] Event created: {event.name}",
                    message=(
                        f"The event '{event.name}' has been created and is now scheduled for registration.\n"
                        f"Date & Time: {event.start_datetime.strftime('%Y-%m-%d %H:%M')} - "
                        f"{event.end_datetime.strftime('%Y-%m-%d %H:%M')}\n"
                        f"Venue: {event.venue}"
                    ),
                    from_email='no-reply@emsportal.com',
                    recipient_list=student_emails,
                    fail_silently=True,
                )

            messages.success(request, "Event created and approved.")
            return redirect('events:admin_dashboard')
    else:
        form = EventCreateForm()

    return render(request, 'events/event_form.html', {'form': form, 'event': None})


@login_required
def my_events(request):
    now = timezone.now()
    events = Event.objects.filter(
        created_by=request.user,
        end_datetime__gte=now,
    ).order_by('-created_at')
    return render(request, 'events/my_events.html', {'events': events})


@login_required
@permission_required('events.change_event', raise_exception=True)
def admin_event_approval_list(request):
    events = Event.objects.filter(status='PENDING').order_by('start_datetime')
    return render(request, 'events/admin_approval_list.html', {'events': events})


@login_required
@permission_required('events.change_event', raise_exception=True)
def approve_event(request, pk):
    event = get_object_or_404(Event, pk=pk)

    if not event.venue or event.resources.count() == 0:
        return redirect('events:admin_edit_event', pk=pk)

    event.status = 'APPROVED'
    event.save()

    if event.created_by and event.created_by.email:
        send_mail(
            subject=f"Your event '{event.name}' has been approved",
            message="You can now invite participants.",
            from_email='no-reply@emsportal.com',
            recipient_list=[event.created_by.email],
            fail_silently=True,
        )

    parent_profiles = UserProfile.objects.filter(role='PARENT').select_related('user')
    for profile in parent_profiles:
        NotificationLog.objects.filter(
            event=event,
            recipient=profile.user,
            channel='SYSTEM',
            subject__startswith="New event created:",
        ).delete()

        NotificationLog.objects.create(
            event=event,
            recipient=profile.user,
            channel='SYSTEM',
            subject=f"Event approved: {event.name}",
            message=f"The event '{event.name}' has been created and is now scheduled.",
        )

    student_profiles = UserProfile.objects.filter(role='STUDENT').select_related('user')
    for profile in student_profiles:
        NotificationLog.objects.create(
            event=event,
            recipient=profile.user,
            channel='SYSTEM',
            subject=f"Event approved: {event.name}",
            message=f"The event '{event.name}' has been created.",
        )

    parent_emails = [
        p.user.email for p in parent_profiles
        if getattr(p.user, 'email', None)
    ]
    if parent_emails:
        send_mail(
            subject=f"[EMS] Event created: {event.name}",
            message=(
                f"The event '{event.name}' has been created and is now scheduled for registration.\n"
                f"Date & Time: {event.start_datetime.strftime('%Y-%m-%d %H:%M')} - "
                f"{event.end_datetime.strftime('%Y-%m-%d %H:%M')}\n"
                f"Venue: {event.venue}"
            ),
            from_email='no-reply@emsportal.com',
            recipient_list=parent_emails,
            fail_silently=True,
        )

    student_emails = [
        p.user.email for p in student_profiles
        if getattr(p.user, 'email', None)
    ]
    if student_emails:
        send_mail(
            subject=f"[EMS] Event created: {event.name}",
            message=(
                f"The event '{event.name}' has been created and is now scheduled for registration.\n"
                f"Date & Time: {event.start_datetime.strftime('%Y-%m-%d %H:%M')} - "
                f"{event.end_datetime.strftime('%Y-%m-%d %H:%M')}\n"
                f"Venue: {event.venue}"
            ),
            from_email='no-reply@emsportal.com',
            recipient_list=student_emails,
            fail_silently=True,
        )

    messages.success(request, "Event approved.")
    return redirect('events:admin_approval_list')


@login_required
@permission_required('events.change_event', raise_exception=True)
def reject_event(request, pk):
    event = get_object_or_404(Event, pk=pk)
    event.status = 'REJECTED'
    event.save()
    messages.warning(request, "Event rejected.")
    return redirect('events:admin_approval_list')


@login_required
def submit_feedback(request, pk):
    event = get_object_or_404(
        Event,
        pk=pk,
        end_datetime__lt=timezone.now(),
    )
    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        if form.is_valid():
            fb = form.save(commit=False)
            fb.event = event
            fb.user = request.user
            fb.save()
            messages.success(request, "Thank you for your feedback!")
            return redirect('events:event_detail', pk=pk)
    else:
        form = FeedbackForm()

    return render(request, 'events/feedback_form.html', {'form': form, 'event': event})


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if user.is_staff or user.is_superuser:
                messages.error(request, 'Admins must sign in via the Admin Login page.')
                return redirect('events:admin_login')
            login(request, user)
            return redirect('events:event_list')
        messages.error(request, 'Invalid username or password.')

    return render(request, 'events/login.html', {'heading': 'Login'})


def admin_login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None and (user.is_staff or user.is_superuser):
            login(request, user)
            return redirect('events:admin_dashboard')
        messages.error(request, 'Invalid admin credentials or not an admin user.')

    return render(request, 'events/login.html', {'heading': 'Admin Login'})


@login_required
def logout_view(request):
    logout(request)
    return redirect('events:event_list')


def _register_with_role(request, role_value):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.save()
            UserProfile.objects.create(user=user, role=role_value)
            messages.success(request, 'Registration successful. You can now log in.')
            return redirect('events:login')
    else:
        form = UserRegistrationForm(initial={'role': role_value})

    return render(request, 'events/register.html', {'form': form})


def register_student(request):
    return _register_with_role(request, 'STUDENT')


def register_teacher(request):
    return _register_with_role(request, 'TEACHER')


def register_parent(request):
    return _register_with_role(request, 'PARENT')


def _is_admin(user):
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(_is_admin)
def admin_dashboard(request):
    now = timezone.now()
    pending_events = Event.objects.filter(
        status='PENDING',
        end_datetime__gte=now,
    ).order_by('start_datetime')
    approved_events = Event.objects.filter(
        status='APPROVED',
        end_datetime__gte=now,
    ).order_by('start_datetime')[:10]

    context = {
        'pending_events': pending_events,
        'approved_events': approved_events,
    }
    return render(request, 'events/admin_dashboard.html', context)


def admin_register(request):
    if request.method == 'POST':
        form = AdminRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Admin account created. You can now log in.')
            return redirect('events:login')
    else:
        form = AdminRegistrationForm()

    return render(request, 'events/admin_register.html', {'form': form})


def admin_access(request):
    return render(request, 'events/admin_access.html')


def _is_student(user):
    try:
        return hasattr(user, 'profile') and user.profile.role == 'STUDENT'
    except Exception:
        return False


@login_required
def student_dashboard(request):
    if not _is_student(request.user):
        messages.error(request, "Student dashboard is only available for student accounts.")
        return redirect('events:event_list')

    now = timezone.now()

    
    upcoming_events = Event.objects.filter(
        status='APPROVED',
        start_datetime__gte=now
    ).order_by('start_datetime')

    my_registrations = EventRegistration.objects.filter(
        user=request.user,
        cancelled=False,
    ).select_related('event').order_by('event__start_datetime')

    # Separate current/upcoming vs completed based on event end time and status
    completed_registrations = my_registrations.filter(
        Q(event__status='COMPLETED') | Q(event__end_datetime__lt=now)
    )
    upcoming_registrations = my_registrations.filter(
        event__end_datetime__gte=now
    )

    notifications = NotificationLog.objects.filter(recipient=request.user).order_by('-sent_at')[:10]

    registered_event_ids = set(my_registrations.values_list('event_id', flat=True))

    context = {
        'upcoming_events': upcoming_events,
        'upcoming_registrations': upcoming_registrations,
        'completed_registrations': completed_registrations,
        'notifications': notifications,
        'registered_event_ids': registered_event_ids,
    }
    return render(request, 'events/student_dashboard.html', context)


def _is_parent(user):
    try:
        return hasattr(user, 'profile') and user.profile.role == 'PARENT'
    except Exception:
        return False


@login_required
def parent_dashboard(request):
    if not _is_parent(request.user):
        messages.error(request, "Parent dashboard is only available for parent accounts.")
        return redirect('events:event_list')

    now = timezone.now()

    parent_events = Event.objects.filter(
        status='APPROVED',
        end_datetime__gte=now,
        participant_group__in=['PARENTS', 'MIXED'],
    ).order_by('start_datetime')

    completed_parent_events = (
        Event.objects
        .filter(feedbacks__isnull=False)
        .prefetch_related('feedbacks')
        .order_by('-end_datetime')
        .distinct()[:10]
    )

    notifications = NotificationLog.objects.filter(
        recipient=request.user
    ).order_by('-sent_at')[:10]

    context = {
        'parent_events': parent_events,
        'completed_parent_events': completed_parent_events,
        'notifications': notifications,
    }
    return render(request, 'events/parent_dashboard.html', context)


@login_required
def notifications_view(request):
    notifications = NotificationLog.objects.filter(
        recipient=request.user,
    ).order_by('-sent_at')

    return render(request, 'events/notifications.html', {'notifications': notifications})


@login_required
def delete_notification(request, pk):
    note = get_object_or_404(NotificationLog, pk=pk, recipient=request.user)

    if request.method == 'POST':
        note.delete()
        messages.success(request, "Notification deleted.")

    return redirect('events:notifications')


@login_required
def mark_all_notifications_read(request):
    if request.method == 'POST':
        NotificationLog.objects.filter(
            recipient=request.user,
            is_read=False,
        ).update(is_read=True)
        messages.success(request, "All notifications marked as read.")

    return redirect('events:notifications')


def _is_teacher(user):
    try:
        return hasattr(user, 'profile') and user.profile.role == 'TEACHER'
    except Exception:
        return False


@login_required
def teacher_dashboard(request):
    if not _is_teacher(request.user):
        messages.error(request, "Teacher dashboard is only available for teacher accounts.")
        return redirect('events:event_list')

    now = timezone.now()
    events = Event.objects.filter(
        Q(created_by=request.user) | Q(coordinators=request.user),
        end_datetime__gte=now,
    ).distinct().order_by('start_datetime')
    return render(request, 'events/teacher_dashboard.html', {'events': events})


@login_required
def teacher_event_participants(request, pk):
    if not (_is_teacher(request.user) or _is_admin(request.user)):
        messages.error(request, "Only teacher or admin accounts can manage participants.")
        return redirect('events:event_list')

    event = get_object_or_404(Event, pk=pk)
    registrations = event.registrations.select_related('user').filter(cancelled=False)
    return render(request, 'events/teacher_participants.html', {
        'event': event,
        'registrations': registrations,
    })


@login_required
def teacher_remove_participant(request, event_pk, user_pk):
    if not (_is_teacher(request.user) or _is_admin(request.user)):
        messages.error(request, "Only teacher or admin accounts can manage participants.")
        return redirect('events:event_list')

    event = get_object_or_404(Event, pk=event_pk)
    registration = get_object_or_404(
        EventRegistration,
        event=event,
        user_id=user_pk,
        cancelled=False,
    )

    if request.method == 'POST':
        registration.cancelled = True
        registration.save()
        messages.success(request, f"Removed {registration.user.username} from this event.")
        return redirect('events:teacher_event_participants', pk=event_pk)

    return redirect('events:teacher_event_participants', pk=event_pk)


@login_required
def upload_event_material(request, pk):
    if not (_is_teacher(request.user) or _is_admin(request.user)):
        messages.error(request, "Only teacher or admin accounts can upload materials.")
        return redirect('events:event_list')

    event = get_object_or_404(Event, pk=pk)

    if request.method == 'POST':
        form = EventMaterialForm(request.POST, request.FILES)
        if form.is_valid():
            material = form.save(commit=False)
            material.event = event
            material.uploaded_by = request.user
            material.save()
            messages.success(request, "Material uploaded.")
            return redirect('events:teacher_dashboard')
    else:
        form = EventMaterialForm()

    materials = event.materials.all().order_by('-uploaded_at')
    return render(request, 'events/upload_material.html', {
        'event': event,
        'form': form,
        'materials': materials,
    })


@login_required
@user_passes_test(_is_admin)
def admin_edit_event(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if request.method == 'POST':
        form = EventCreateForm(request.POST, instance=event)
        if form.is_valid():
            event = form.save()

            if request.GET.get('approve_after_save') == '1':
                if not event.venue or event.resources.count() == 0:
                    messages.error(request, "Please assign a venue and at least one resource to approve this event.")
                    return redirect(request.path + '?approve_after_save=1')

                event.status = 'APPROVED'
                event.save()

                if event.created_by and event.created_by.email:
                    send_mail(
                        subject=f"Your event '{event.name}' has been approved",
                        message="You can now invite participants.",
                        from_email='no-reply@emsportal.com',
                        recipient_list=[event.created_by.email],
                        fail_silently=True,
                    )

                parent_profiles = UserProfile.objects.filter(role='PARENT').select_related('user')
                for profile in parent_profiles:
                    NotificationLog.objects.filter(
                        event=event,
                        recipient=profile.user,
                        channel='SYSTEM',
                        subject__startswith="New event created:",
                    ).delete()

                    NotificationLog.objects.create(
                        event=event,
                        recipient=profile.user,
                        channel='SYSTEM',
                        subject=f"Event approved: {event.name}",
                        message=f"The event '{event.name}' has been approved and is now scheduled.",
                    )

                student_profiles = UserProfile.objects.filter(role='STUDENT').select_related('user')
                for profile in student_profiles:
                    NotificationLog.objects.create(
                        event=event,
                        recipient=profile.user,
                        channel='SYSTEM',
                        subject=f"Event approved: {event.name}",
                        message=f"The event '{event.name}' has been approved and is now scheduled.",
                    )

                parent_emails = [
                    p.user.email for p in parent_profiles
                    if getattr(p.user, 'email', None)
                ]
                if parent_emails:
                    send_mail(
                        subject=f"[EMS] Event created: {event.name}",
                        message=(
                            f"The event '{event.name}' has been created and is now scheduled for registration.\n"
                            f"Date & Time: {event.start_datetime.strftime('%Y-%m-%d %H:%M')} - "
                            f"{event.end_datetime.strftime('%Y-%m-%d %H:%M')}\n"
                            f"Venue: {event.venue}"
                        ),
                        from_email='no-reply@emsportal.com',
                        recipient_list=parent_emails,
                        fail_silently=True,
                    )

                student_emails = [
                    p.user.email for p in student_profiles
                    if getattr(p.user, 'email', None)
                ]
                if student_emails:
                    send_mail(
                        subject=f"[EMS] Event created: {event.name}",
                        message=(
                            f"The event '{event.name}' has been created and is now scheduled for registration.\n"
                            f"Date & Time: {event.start_datetime.strftime('%Y-%m-%d %H:%M')} - "
                            f"{event.end_datetime.strftime('%Y-%m-%d %H:%M')}\n"
                            f"Venue: {event.venue}"
                        ),
                        from_email='no-reply@emsportal.com',
                        recipient_list=student_emails,
                        fail_silently=True,
                    )

                messages.success(request, "Event updated and approved.")
                return redirect('events:admin_dashboard')

            messages.success(request, "Event updated.")
            return redirect('events:admin_dashboard')
    else:
        form = EventCreateForm(instance=event)

    approve_after_save = request.GET.get('approve_after_save') == '1'
    return render(request, 'events/event_form.html', {
        'form': form,
        'event': event,
        'approve_after_save': approve_after_save,
    })


@login_required
@user_passes_test(_is_admin)
def admin_event_calendar(request, view_type='month'):
    now = timezone.now()
    base_qs = Event.objects.filter(
        end_datetime__gte=now,
    ).order_by('start_datetime')

    status_filter = request.GET.get('status', 'ALL')
    if status_filter and status_filter != 'ALL':
        base_qs = base_qs.filter(status=status_filter)

    if view_type == 'day':
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
    elif view_type == 'week':
        start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=7)
    else:  
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if start.month == 12:
            next_month = start.replace(year=start.year + 1, month=1)
        else:
            next_month = start.replace(month=start.month + 1)
        end = next_month

    events = base_qs.filter(start_datetime__gte=start, start_datetime__lt=end)

    context = {
        'events': events,
        'view_type': view_type,
        'start': start,
        'end': end,
        'status_filter': status_filter,
        'status_choices': Event.STATUS_CHOICES,
    }
    return render(request, 'events/admin_calendar.html', context)


@login_required
@user_passes_test(_is_admin)
def admin_delete_event(request, pk):
    """Admin-only hard delete of an event from the system."""
    event = get_object_or_404(Event, pk=pk)

    if request.method == 'POST':
        event.delete()
        messages.success(request, "Event deleted.")
        return redirect('events:admin_event_calendar', view_type='month')

    return redirect('events:admin_event_calendar', view_type='month')
