from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

# Namespace: every URL name of this app is used as "workshops:<name>", e.g. {% url 'workshops:home' %}.
# The project's urls.py mounts this file under /workshops/.
app_name = "workshops"

urlpatterns = [
    path("", views.home, name="home"),
    # workshops (CRUD)
    path("browse/", views.workshop_list, name="workshop_list"),
    path("new/", views.workshop_create, name="workshop_create"),
    path("<int:pk>/", views.workshop_detail, name="workshop_detail"),
    path("<int:pk>/edit/", views.workshop_update, name="workshop_update"),
    path("<int:pk>/delete/", views.workshop_delete, name="workshop_delete"),
    # proposals
    path("proposals/new/", views.proposal_create, name="proposal_create"),
    path("proposals/", views.proposal_list, name="proposal_list"),
    # authentication & profile (login/logout send the user back to THIS app's home)
    path("signup/", views.signup, name="signup"),
    path("login/", auth_views.LoginView.as_view(template_name="workshops/registration/login.html",
                                                next_page="workshops:home",
                                                redirect_authenticated_user=True), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="workshops:home"), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.profile_edit, name="profile_edit"),
]
