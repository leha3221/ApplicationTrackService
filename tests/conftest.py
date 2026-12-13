import pytest
from django.contrib.auth.models import Group
from django.utils import timezone

from applications.models import Category, Request, Status
from employees_web.models import Employee


@pytest.fixture
def accounts(db, django_user_model):
    group = Group.objects.get(name="Авторы заявлений")
    users = [
        django_user_model.objects.create_user(username=username)
        for username in ("author", "reader")
    ]
    for user in users:
        user.groups.add(group)
    return users


@pytest.fixture
def employee(db):
    return Employee.objects.create(fio="Тестовый сотрудник", department="Кадры", age=35)


@pytest.fixture
def category(db):
    return Category.objects.create(code="1", name="Отпуск")


@pytest.fixture
def active_status(db):
    return Status.objects.create(code="1", name="На согласовании")


@pytest.fixture
def request_item(accounts, employee, category, active_status):
    return Request.objects.create(
        owner=accounts[0],
        employee=employee,
        category=category,
        status=active_status,
        date=timezone.localdate(),
    )
