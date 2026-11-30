from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("", views.landing, name="landing"),
    path("admin/", admin.site.urls),                      # ONE admin site for both apps
    # include() with a prefix + each app's own app_name = namespaced, collision-free URLs
    path("workshops/", include("workshops.urls")),        # Question 1 -> /workshops/...
    path("books/", include("books.urls")),                # Question 2 -> /books/...
]

# In development Django serves uploaded media itself.
# In production PythonAnywhere serves /media/ from the Web tab mapping.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
