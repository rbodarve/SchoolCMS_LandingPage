from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from content import views

urlpatterns = [
    path("", views.landingPage, name="landingPage"),
    path("news/", views.newsList, name="newsList"),
    path("news/<int:newsId>/", views.newsDetail, name="newsDetail"),
    path("staff/", include("content.staffUrls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
