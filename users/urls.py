from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy
from django.views.generic import TemplateView

from . import views


app_name = "users"


def notice(title, message):
    return TemplateView.as_view(
        template_name="users/notice.html",
        extra_context={"page_title": title, "message": message},
    )


urlpatterns = [
    path("register/", views.RegisterView.as_view(), name="register"),
    path(
        "register/done/",
        notice("Аккаунт создан", "Войдите под своим логином и паролем."),
        name="registration-done",
    ),
    path(
        "login/",
        auth.LoginView.as_view(
            template_name="users/form.html",
            extra_context={"page_title": "Вход", "submit_label": "Войти"},
        ),
        name="login",
    ),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("profile/edit/", views.ProfileUpdateView.as_view(), name="profile-edit"),
    path(
        "password/change/",
        auth.PasswordChangeView.as_view(
            template_name="users/form.html",
            success_url=reverse_lazy("users:password-change-done"),
            extra_context={"page_title": "Смена пароля"},
        ),
        name="password-change",
    ),
    path(
        "password/change/done/",
        auth.PasswordChangeDoneView.as_view(
            template_name="users/notice.html",
            extra_context={"page_title": "Пароль изменён"},
        ),
        name="password-change-done",
    ),
    path(
        "password/reset/",
        auth.PasswordResetView.as_view(
            template_name="users/form.html",
            email_template_name="users/password_reset_email.txt",
            subject_template_name="users/password_reset_subject.txt",
            success_url=reverse_lazy("users:password-reset-done"),
            extra_context={"page_title": "Восстановление пароля"},
        ),
        name="password-reset",
    ),
    path(
        "password/reset/done/",
        notice(
            "Запрос получен",
            "Если аккаунт с такой почтой существует, на неё придёт письмо.",
        ),
        name="password-reset-done",
    ),
    path(
        "password/reset/<uidb64>/<token>/",
        auth.PasswordResetConfirmView.as_view(
            template_name="users/reset_confirm.html",
            success_url=reverse_lazy("users:password-reset-complete"),
            extra_context={"page_title": "Новый пароль"},
        ),
        name="password-reset-confirm",
    ),
    path(
        "password/reset/complete/",
        notice("Пароль восстановлен", "Войдите, используя новый пароль."),
        name="password-reset-complete",
    ),
]
