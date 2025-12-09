"""
URL configuration for event project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from events import views as event_views

urlpatterns = [
    # Custom admin UI endpoints (landing, registration & login)
    path('admin/portal/', event_views.admin_access, name='admin_access_ui'),
    path('admin/register/', event_views.admin_register, name='admin_register_ui'),
    path('admin/login/', event_views.login_view, name='admin_login_ui'),

    # Django admin site (for internal management if needed)
    # Moved to /django-admin/ to avoid conflicting with custom /admin/... URLs in events app
    path('django-admin/', admin.site.urls),

    # Events application
    path('', include('events.urls', namespace='events')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
