"""The .com / .ca switch: one saved address moves the website, the sender moves the mail."""
import notifications
import public_api
import site_domain


def _saved(monkeypatch, url="", sender="Tires4Today <no-reply@tires4today.com>"):
    monkeypatch.setattr(notifications, "public_app_url", lambda: url)
    monkeypatch.setattr(notifications, "email_from", lambda: sender)


def test_auto_redirect_follows_the_saved_address(monkeypatch):
    _saved(monkeypatch, "https://tires4today.com")
    assert site_domain.redirect_target("auto", "tires4today.ca") == "https://tires4today.com"
    assert site_domain.redirect_target("auto", "www.tires4today.com") == "https://tires4today.com"
    assert site_domain.redirect_target("auto", "tires4today.com") == ""
    _saved(monkeypatch, "https://tires4today.ca")
    assert site_domain.redirect_target("auto", "tires4today.com") == "https://tires4today.ca"


def test_auto_redirect_leaves_other_hosts_and_bad_settings_alone(monkeypatch):
    _saved(monkeypatch, "https://tires4today.com")
    assert site_domain.redirect_target("auto", "q11q.up.railway.app") == ""
    _saved(monkeypatch, "https://q11q.up.railway.app")
    assert site_domain.redirect_target("auto", "tires4today.ca") == ""
    assert site_domain.redirect_target("", "tires4today.ca") == ""


def test_moving_the_website_does_not_move_the_mail(monkeypatch):
    _saved(monkeypatch, "https://tires4today.ca")
    assert site_domain.contact_email() == "sam@tires4today.com"
    _saved(monkeypatch, "https://tires4today.ca", "no-reply@tires4today.ca")
    assert site_domain.contact_email() == "sam@tires4today.ca"


def test_public_config_names_the_contact_address(monkeypatch):
    _saved(monkeypatch, "https://tires4today.ca")
    assert public_api.public_config()["contact_email"] == "sam@tires4today.com"
