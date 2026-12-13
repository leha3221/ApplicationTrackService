import pytest
from django.urls import resolve

from applications.models import Request, Status


def test_request_relations_and_slug(request_item, accounts):
    assert request_item.owner == accounts[0]
    assert request_item.employee.requests.get() == request_item
    assert str(request_item).startswith(f"Заявление №{request_item.pk}")
    match = resolve(request_item.get_absolute_url())
    assert match.kwargs == {"slug": request_item.slug}


def test_request_leaves_active_queryset_after_withdrawal(request_item):
    assert Request.objects.active().filter(pk=request_item.pk).exists()

    request_item.status_id = Status.WITHDRAWN_CODE
    request_item.save(update_fields=["status"])

    assert Request.objects.withdrawn().filter(pk=request_item.pk).exists()
    assert not Request.objects.active().filter(pk=request_item.pk).exists()


@pytest.mark.parametrize(("age", "experience"), [(17, 0), (20, 0), (35, 15)])
def test_generated_experience(employee, age, experience):
    employee.age = age
    employee.save(update_fields=["age"])
    employee.refresh_from_db()
    assert employee.experience == experience
