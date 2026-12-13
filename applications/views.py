from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Avg, Count, F, Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from employees_web.models import Employee
from hr_service.view_mixins import DataMixin

from .forms import RequestFilterForm, RequestForm
from .models import Category, Request, Status


class OwnedRequestsMixin:
    def get_queryset(self):
        return super().get_queryset().filter(owner=self.request.user)


class RequestListView(LoginRequiredMixin, OwnedRequestsMixin, DataMixin, ListView):
    model = Request
    template_name = "applications/request_list.html"
    context_object_name = "requests"
    page_title = "Заявления"

    def get_queryset(self):
        self.filter_form = RequestFilterForm(self.request.GET or None)
        requests = super().get_queryset().select_related(
            "employee", "category", "status"
        )
        sort_fields = {
            "date": "date",
            "-date": "-date",
            "employee": "employee__fio",
            "-employee": "-employee__fio",
            "category": "category__name",
            "-category": "-category__name",
        }
        cleaned = (
            self.filter_form.cleaned_data if self.filter_form.is_valid() else {}
        )
        query = cleaned.get("q", "")
        category = cleaned.get("category")
        status = cleaned.get("status")
        employee = cleaned.get("employee")
        selected_date = cleaned.get("date")
        exclude_rejected = cleaned.get("exclude_rejected", False)
        sort = cleaned.get("sort") or "-date"

        if query:
            requests = requests.filter(
                Q(employee__fio__icontains=query)
                | Q(category__name__icontains=query)
                | Q(status__name__icontains=query)
            )
        if category:
            requests = requests.filter(category=category)
        if status:
            requests = requests.filter(status=status)
        if employee:
            requests = requests.filter(employee=employee)
        if selected_date:
            requests = requests.filter(date=selected_date)
        if exclude_rejected:
            requests = requests.exclude(status__name__icontains="отклонено")
        return requests.order_by(sort_fields.get(sort, "-date"), "-pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.filter_form
        context["filter_values"] = self.request.GET
        return context


class RequestFormMixin(DataMixin):
    model = Request
    form_class = RequestForm
    template_name = "applications/request_form.html"
    submit_label = "Сохранить"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["submit_label"] = self.submit_label
        return context


class RequestCreateView(
    LoginRequiredMixin, PermissionRequiredMixin, RequestFormMixin, CreateView
):
    permission_required = "applications.submit_request"
    page_title = "Новое заявление"
    submit_label = "Создать"

    def form_valid(self, form):
        item = form.instance
        item.owner = self.request.user
        if item.employee.age < 18:
            initial_status_code = "5"
        elif item.employee.age > 70:
            initial_status_code = "6"
        else:
            initial_status_code = item.category_id
        initial_status = Status.objects.filter(pk=initial_status_code).first()
        if initial_status is None:
            form.add_error(
                None,
                "Не найден начальный статус заявления. "
                "Проверьте справочник статусов.",
            )
            return self.form_invalid(form)
        item.status = initial_status
        return super().form_valid(form)


class RequestUpdateView(
    LoginRequiredMixin, OwnedRequestsMixin, RequestFormMixin, UpdateView
):
    pk_url_kwarg = "request_id"
    context_object_name = "item"

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.status_id == Status.WITHDRAWN_CODE:
            return redirect(self.object)
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.status_id == Status.WITHDRAWN_CODE:
            return redirect(self.object)
        return super().post(request, *args, **kwargs)

    def get_object(self, queryset=None):
        if getattr(self, "object", None) is not None:
            return self.object
        return super().get_object(queryset)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Редактирование заявления № {self.object.pk}"
        return context


@login_required
@require_POST
def request_withdraw(request: HttpRequest, request_id: int) -> HttpResponse:
    item = get_object_or_404(Request, pk=request_id, owner=request.user)
    withdrawn = get_object_or_404(Status, pk=Status.WITHDRAWN_CODE)
    item.status = withdrawn
    item.save(update_fields=("status",))
    return redirect(item)


class RequestDetailView(
    LoginRequiredMixin, OwnedRequestsMixin, DataMixin, DetailView
):
    model = Request
    template_name = "applications/request_detail.html"
    context_object_name = "item"
    pk_url_kwarg = "request_id"
    page_title = "Карточка заявления"

    def get_queryset(self):
        return super().get_queryset().select_related(
            "employee", "category", "status"
        )


def statistics(request: HttpRequest) -> HttpResponse:
    """Display grouped reports using Django ORM aggregation."""
    threshold = request.GET.get("min_requests", "0")
    try:
        minimum = max(0, int(threshold))
    except ValueError:
        minimum = 0

    categories = Category.objects.annotate(
        request_count=Count("requests"), type=F("name")
    ).values("code", "type", "request_count").order_by(
        "-request_count", "type"
    )
    statuses = Status.objects.annotate(
        request_count=Count("requests"), status=F("name")
    ).values("code", "status", "request_count").order_by(
        "-request_count", "status"
    )
    departments = Employee.objects.values("department").annotate(
        employee_count=Count("pk"), average_age=Avg("age")
    ).order_by("-employee_count", "department")
    request_departments = Employee.objects.values("department").annotate(
        request_count=Count("requests")
    ).order_by("-request_count", "department")

    context = {
        "categories": categories,
        "statuses": statuses,
        "departments": departments,
        "request_departments": request_departments,
        "busy_departments": request_departments.filter(
            request_count__gt=minimum
        ),
        "active_request_count": Request.objects.active().count(),
        "withdrawn_request_count": Request.objects.withdrawn().count(),
        "minimum": minimum,
    }
    return render(request, "applications/statistics.html", context)
