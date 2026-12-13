from django.db.models import Count
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.generic import TemplateView

from applications.models import Request, Status
from employees_web.models import Employee
from hr_service.view_mixins import DataMixin


class HomeView(DataMixin, TemplateView):
    template_name = "homepage/index.html"
    page_title = "Кадровый сервис"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            employees_count=Employee.objects.count(),
            requests_count=Request.objects.count(),
            status_stats=Status.objects.annotate(request_count=Count("requests")),
        )
        return context


def page_not_found(
    request: HttpRequest,
    exception: Exception,
) -> HttpResponse:
    return render(request, "homepage/404.html", status=404)


def permission_denied(request: HttpRequest, exception: Exception) -> HttpResponse:
    return render(request, "homepage/403.html", status=403)
