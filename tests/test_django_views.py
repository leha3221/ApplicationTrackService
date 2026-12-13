from urllib.parse import parse_qs, urlsplit

import pytest
from django.urls import resolve, reverse

from applications.models import Request, Status
from applications.views import RequestListView
from homepage.views import HomeView


def test_named_routes_point_to_class_views():
    assert resolve(reverse("homepage:index")).func.view_class == HomeView
    assert resolve(reverse("applications:list")).func.view_class == RequestListView


@pytest.mark.django_db
@pytest.mark.parametrize(
    "route", ["homepage:index", "employees:list", "applications:statistics"]
)
def test_public_pages(client, route):
    assert client.get(reverse(route)).status_code == 200


@pytest.mark.parametrize(
    "route", ["applications:list", "applications:create", "users:profile"]
)
def test_anonymous_redirected_to_login(client, route):
    target = reverse(route)
    response = client.get(target)
    assert response.status_code == 302
    assert urlsplit(response.url).path == reverse("users:login")
    assert parse_qs(urlsplit(response.url).query)["next"] == [target]


def test_owner_is_assigned_by_server(
    client, accounts, employee, category, active_status
):
    client.force_login(accounts[0])
    response = client.post(reverse("applications:create"), {
        "employee": employee.pk,
        "category": category.pk,
        "date": "2025-01-01",
        "owner": accounts[1].pk,
    })
    item = Request.objects.get()
    assert item.owner == accounts[0]
    assert response.url == item.get_absolute_url()


def test_owner_list_detail_and_employee_card(client, accounts, request_item):
    client.force_login(accounts[0])
    listing = client.get(reverse("applications:list"))
    assert list(listing.context["requests"]) == [request_item]
    assert client.get(request_item.get_absolute_url()).context["item"] == request_item

    client.force_login(accounts[1])
    assert not list(client.get(reverse("applications:list")).context["requests"])
    employee_url = reverse("employees:detail", args=[request_item.employee_id])
    assert not list(client.get(employee_url).context["requests"])


@pytest.mark.parametrize(("route", "method"), [
    ("applications:detail", "get"),
    ("applications:detail-by-slug", "get"),
    ("applications:update", "get"),
    ("applications:update", "post"),
    ("applications:withdraw", "post"),
])
def test_other_account_cannot_access_request(
    client, accounts, request_item, route, method
):
    client.force_login(accounts[1])
    arg = request_item.slug if route.endswith("by-slug") else request_item.pk
    response = getattr(client, method)(reverse(route, args=[arg]))
    assert response.status_code == 404
    request_item.refresh_from_db()
    assert request_item.status_id != Status.WITHDRAWN_CODE


def test_unknown_slug_returns_404(client, accounts):
    client.force_login(accounts[0])
    response = client.get(reverse("applications:detail-by-slug", args=["unknown"]))
    assert response.status_code == 404


def test_pagination_keeps_filter(client, request_item):
    Request.objects.bulk_create([
        Request(
            owner=request_item.owner,
            employee=request_item.employee,
            category=request_item.category,
            status=request_item.status,
            date=request_item.date,
        )
        for _ in range(10)
    ])
    client.force_login(request_item.owner)
    url = reverse("applications:list")
    response = client.get(url, {"category": request_item.category_id})
    assert response.context["paginator"].count == 11
    assert b"category=1&amp;page=2" in response.content
    assert len(client.get(url, {"category": "1", "page": 2}).context["requests"]) == 1


def test_can_resubmit_after_withdrawal(client, request_item):
    client.force_login(request_item.owner)
    create_url = reverse("applications:create")
    data = {
        "employee": request_item.employee_id,
        "category": request_item.category_id,
        "date": request_item.date,
    }
    response = client.post(create_url, data)
    assert response.status_code == 200
    assert response.context["form"].non_field_errors()
    assert Request.objects.count() == 1

    withdraw_url = reverse("applications:withdraw", args=[request_item.pk])
    assert client.post(withdraw_url).status_code == 302
    assert client.post(create_url, data).status_code == 302
    assert Request.objects.count() == 2
