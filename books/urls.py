from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

# Namespace: every URL name of this app is used as "books:<name>", e.g. {% url 'books:home' %}.
# The project's urls.py mounts this file under /books/.
app_name = "books"

urlpatterns = [
    path("", views.home, name="home"),
    # books (CRUD)
    path("browse/", views.book_list, name="book_list"),
    path("add/", views.book_create, name="book_create"),
    path("<int:pk>/", views.book_detail, name="book_detail"),
    path("<int:pk>/edit/", views.book_update, name="book_update"),
    path("<int:pk>/delete/", views.book_delete, name="book_delete"),
    path("<int:pk>/inquire/", views.book_inquire, name="book_inquire"),
    path("my-shelf/", views.my_shelf, name="my_shelf"),
    # authentication & profile (login/logout send the user back to THIS app's home)
    path("signup/", views.signup, name="signup"),
    path("login/", auth_views.LoginView.as_view(template_name="books/registration/login.html",
                                                next_page="books:home",
                                                redirect_authenticated_user=True), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="books:home"), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.profile_edit, name="profile_edit"),
]
