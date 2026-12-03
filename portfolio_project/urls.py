from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path('admin-panel/', include('admin_app.urls', namespace='admin_app')),
    path('', include('user_app.urls', namespace='user_app')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler400 = 'user_app.views.custom_400_view'
handler403 = 'user_app.views.custom_403_view'
handler404 = 'user_app.views.custom_404_view'
handler500 = 'user_app.views.custom_500_view'
