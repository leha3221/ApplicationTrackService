from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Group
from django.db import transaction
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from .forms import ProfileForm, RegistrationForm


SUBMITTERS_GROUP = "Авторы заявлений"


class RegisterView(CreateView):
    form_class = RegistrationForm
    template_name = "users/form.html"
    success_url = reverse_lazy("users:registration-done")
    extra_context = {"page_title": "Регистрация", "submit_label": "Создать аккаунт"}

    @transaction.atomic
    def form_valid(self, form):
        response = super().form_valid(form)
        self.object.groups.add(Group.objects.get(name=SUBMITTERS_GROUP))
        return response


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = "users/profile.html"


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "users/form.html"
    success_url = reverse_lazy("users:profile")
    extra_context = {"page_title": "Редактирование профиля"}

    def get_object(self, queryset=None):
        return self.request.user
