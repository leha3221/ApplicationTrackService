from datetime import timedelta

from django.utils import timezone

from applications.forms import RequestForm
from applications.models import Status


def valid_data(item):
    return {
        "employee": item.employee_id,
        "category": item.category_id,
        "date": item.date,
    }


def test_future_date_has_field_error(request_item):
    data = valid_data(request_item)
    data["date"] = timezone.localdate() + timedelta(days=1)
    form = RequestForm(data)
    assert not form.is_valid()
    assert "date" in form.errors


def test_filtering_duplicate_ignores_withdrawn_request(request_item):
    data = valid_data(request_item)
    duplicate = RequestForm(data)
    assert not duplicate.is_valid()
    assert duplicate.non_field_errors()
    assert RequestForm(data, instance=request_item).is_valid()

    request_item.status_id = Status.WITHDRAWN_CODE
    request_item.save(update_fields=["status"])
    assert RequestForm(data).is_valid()
