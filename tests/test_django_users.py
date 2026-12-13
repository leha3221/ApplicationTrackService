from urllib.parse import urlsplit

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse


TEST_PASSWORD = "Local-example-7s!vw"
NEW_PASSWORD = "Local-replacement-9X!v"


@pytest.mark.django_db
def test_registration_login_and_logout(client):
    response = client.post(reverse("users:register"), {
        "username": "demo",
        "display_name": "Демо",
        "email": "demo@example.test",
        "password1": TEST_PASSWORD,
        "password2": TEST_PASSWORD,
    })
    assert response.url == reverse("users:registration-done")
    user = get_user_model().objects.get(username="demo")
    assert user.password != TEST_PASSWORD
    assert user.check_password(TEST_PASSWORD)
    assert user.has_perm("applications.submit_request")

    response = client.post(reverse("users:login"), {
        "username": user.username, "password": TEST_PASSWORD,
    })
    assert response.url == reverse("applications:list")
    assert client.get(reverse("users:profile")).status_code == 200
    assert client.get(reverse("users:logout")).status_code == 405
    assert client.post(reverse("users:logout")).status_code == 302
    assert client.get(reverse("users:profile")).status_code == 302


def test_profile_updates_only_owner_and_ignored_username(client, accounts):
    first, second = accounts
    client.force_login(first)
    response = client.post(reverse("users:profile-edit"), {
        "username": second.username,
        "display_name": "Мой профиль",
        "email": "owner@example.test",
    })
    assert response.url == reverse("users:profile")
    first.refresh_from_db()
    second.refresh_from_db()
    assert first.username == "author"
    assert first.display_name == "Мой профиль"
    assert second.display_name == ""


@pytest.mark.django_db
def test_authenticated_account_without_group_cannot_submit(client, django_user_model):
    client.force_login(django_user_model.objects.create_user(username="no-group"))
    assert client.get(reverse("applications:create")).status_code == 403


def test_password_change_keeps_session(client, accounts):
    user = accounts[0]
    user.set_password(TEST_PASSWORD)
    user.save(update_fields=["password"])
    client.force_login(user)

    response = client.post(reverse("users:password-change"), {
        "old_password": TEST_PASSWORD,
        "new_password1": NEW_PASSWORD,
        "new_password2": NEW_PASSWORD,
    })
    assert response.url == reverse("users:password-change-done")
    user.refresh_from_db()
    assert user.check_password(NEW_PASSWORD)
    assert client.get(reverse("users:profile")).status_code == 200


def test_password_reset_mail_and_one_time_link(client, accounts, mailoutbox):
    user = accounts[0]
    user.email = "demo@example.test"
    user.set_password(TEST_PASSWORD)
    user.save(update_fields=["email", "password"])
    response = client.post(reverse("users:password-reset"), {"email": user.email})
    assert response.url == reverse("users:password-reset-done")
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == [user.email]

    link = next(
        line for line in mailoutbox[0].body.splitlines()
        if line.startswith(("https://", "http://"))
    )
    url = urlsplit(link).path
    form_url = client.get(url).url
    response = client.post(form_url, {
        "new_password1": NEW_PASSWORD,
        "new_password2": NEW_PASSWORD,
    })
    assert response.url == reverse("users:password-reset-complete")
    user.refresh_from_db()
    assert user.check_password(NEW_PASSWORD)
    assert client.get(url).context["validlink"] is False
