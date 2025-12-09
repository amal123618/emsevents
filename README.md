# 1. Create and activate a virtual environment (optional but recommended)
python -m venv venv
venv\Scripts\activate  # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations
python manage.py migrate

# 4. Create a superuser for admin access
python manage.py createsuperuser

# 5. Run the development server
python manage.py runserver



## System Overview

### Data Model

- **Department**: name, code.
- **Venue**: name, location, capacity.
- **Resource**: name, description.
- **UserProfile**: one-to-one with `User`, role = `STUDENT | TEACHER | PARENT`.
- **Event**:
  - Type: `WORKSHOP | SEMINAR | CULTURAL | SPORTS | CLUB | EXAM | OTHER`
  - Participant group: `STUDENTS | TEACHERS | PARENTS | MIXED`
  - Status: `DRAFT | PENDING | APPROVED | REJECTED | COMPLETED`
  - Fields: department, description, start/end, venue, coordinators, registration_required, max_participants, resources, created_by.
- **EventRegistration**: user ↔ event, unique per pair, with `cancelled` flag.
- **EventFeedback**: event, user, rating, comments.
- **NotificationLog**: event, recipient, `channel (EMAIL | SYSTEM)`, subject, message, `is_read`.
- **EventMaterial**: event, file upload, uploaded_by.

### Workflows

- **Auth & Roles**
  - Register as Student/Teacher/Parent.
  - Login/logout; separate admin login and admin registration.
- **Event Lifecycle**
  - Teacher creates proposals (`PENDING`).
  - Admin creates events directly (`APPROVED`) or edits + approves/rejects.
  - Approved events shown in public list and role dashboards.
- **Registration**
  - Users register/unregister for approved events.
  - Access controlled by role and event participant group.
  - Capacity and start time enforced; confirmation email sent on registration.
- **Dashboards**
  - Student: upcoming events, my registrations, notifications.
  - Teacher: own/coordinated events, participants management, material uploads.
  - Parent: parent/mixed events, completed events with feedback.
  - Admin: pending approvals, upcoming events, calendar view, full CRUD on events.
- **Feedback & Materials**
  - Feedback after event end.
  - Upload/download event materials.
  - In-app notifications + optional emails for key actions.

### User Roles

- **Student**: browse/register events, student dashboard, feedback, notifications.
- **Teacher**: all student abilities + create proposals, manage participants, upload materials, teacher dashboard.
- **Parent**: browse/register for parent/mixed events, parent dashboard, notifications.
- **Admin (staff/superuser)**: admin dashboard, calendar, event creation, approval, edit, delete; can use many teacher actions.

### Module Architecture

- **[event/](cci:7://file:///c:/Users/amalj/events%20testin/emsevents/event:0:0-0:0) (project)**
  - [settings.py](cci:7://file:///c:/Users/amalj/events%20testin/emsevents/event/settings.py:0:0-0:0): app registration, DB, templates, email, media/static.
  - [urls.py](cci:7://file:///c:/Users/amalj/events%20testin/emsevents/event/urls.py:0:0-0:0): custom admin UI, Django admin, include `events.urls`.
- **[events/](cci:7://file:///c:/Users/amalj/events%20testin/emsevents/events:0:0-0:0) (app)**
  - [models.py](cci:7://file:///c:/Users/amalj/events%20testin/emsevents/events/models.py:0:0-0:0): all domain entities (events, profiles, notifications, etc.).
  - [views.py](cci:7://file:///c:/Users/amalj/events%20testin/emsevents/events/views.py:0:0-0:0): auth, dashboards, event lifecycle, registration, feedback, materials, notifications.
  - [forms.py](cci:7://file:///c:/Users/amalj/events%20testin/emsevents/events/forms.py:0:0-0:0): forms for events, users, feedback, materials, admin.
  - [urls.py](cci:7://file:///c:/Users/amalj/events%20testin/emsevents/event/urls.py:0:0-0:0): all app routes with `app_name='events'`.
  - [context_processors.py](cci:7://file:///c:/Users/amalj/events%20testin/emsevents/events/context_processors.py:0:0-0:0): unread notification count.
  - [templates/events/](cci:7://file:///c:/Users/amalj/events%20testin/emsevents/templates/events:0:0-0:0): all HTML templates.
