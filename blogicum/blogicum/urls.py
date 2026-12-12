from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.shortcuts import render
from django.urls import include, path

from blog import views as blog_views


def page_not_found(request, exception):
    return render(
        request,
        'pages/404.html',
        status=404,
    )


def permission_denied(request, exception):
    return render(
        request,
        'pages/403csrf.html',
        status=403,
    )


def server_error(request):
    return render(
        request,
        'pages/500.html',
        status=500,
    )


handler404 = 'blogicum.urls.page_not_found'
handler403 = 'blogicum.urls.permission_denied'
handler500 = 'blogicum.urls.server_error'


urlpatterns = [
    path('admin/', admin.site.urls),
    path(
        'auth/registration/',
        blog_views.register,
        name='registration',
    ),
    path('auth/', include('django.contrib.auth.urls')),
    path('pages/', include('pages.urls')),
    path('', include('blog.urls')),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )