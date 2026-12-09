"""
Script Name : test_seed.py
Description : Seed script tests
Author      : @tonybnya
"""

import pytest
from sqlmodel import Session, select

from database import engine
from models import Url, User


def test_seed_creates_users_and_urls(client):
    from seed import seed

    seed(num_users=2, urls_per_user=3)

    with Session(engine) as session:
        users = session.scalars(select(User)).all()
        urls = session.scalars(select(Url)).all()

    assert len(users) == 2
    assert len(urls) == 6
    assert {url.user_id for url in urls} == {user.user_id for user in users}
    assert all(len(url.short_code) == 6 for url in urls)


def test_seed_creates_urls_with_titles(client):
    from seed import seed

    seed(num_users=2, urls_per_user=3)

    with Session(engine) as session:
        urls = session.scalars(select(Url)).all()

    assert len(urls) == 6
    assert all(url.title and url.title == url.title.strip() for url in urls)
    assert all(len(url.title) <= 100 for url in urls)


def test_seed_can_run_twice(client):
    from seed import seed

    seed(num_users=1, urls_per_user=2)
    seed(num_users=1, urls_per_user=2)

    with Session(engine) as session:
        users = session.scalars(select(User)).all()
        urls = session.scalars(select(Url)).all()

    assert len(users) == 2
    assert len(urls) == 4


def test_list_credentials_prints_every_user(client, capsys):
    from seed import SEED_PASSWORD, list_credentials, seed

    seed(num_users=2, urls_per_user=1)
    list_credentials()

    output = capsys.readouterr().out
    with Session(engine) as session:
        usernames = session.scalars(select(User.username)).all()

    for username in usernames:
        assert username in output
    assert SEED_PASSWORD in output


def test_show_credentials_prints_one_user(client, capsys):
    from seed import SEED_PASSWORD, seed, show_credentials

    seed(num_users=1, urls_per_user=1)
    with Session(engine) as session:
        username = session.scalars(select(User.username)).first()

    assert username is not None
    show_credentials(username)

    output = capsys.readouterr().out
    assert username in output
    assert SEED_PASSWORD in output


def test_show_credentials_rejects_unknown_user(client):
    from seed import show_credentials

    with pytest.raises(SystemExit):
        show_credentials("nobody")


class _RepeatingUrlFaker:
    """Faker stand-in that returns the same url for every draw."""

    def __init__(self) -> None:
        self._user_number = 0

    def user_name(self) -> str:
        self._user_number += 1
        return f"seeduser{self._user_number}"

    def catch_phrase(self) -> str:
        return "Seed title"

    def url(self, schemes: list[str] | None = None) -> str:
        return "https://example.com/"


def test_seed_survives_repeated_long_urls(client, monkeypatch):
    import seed as seed_module

    monkeypatch.setattr(seed_module, "Faker", _RepeatingUrlFaker)
    seed_module.seed(num_users=2, urls_per_user=5)

    with Session(engine) as session:
        urls = session.scalars(select(Url)).all()

    assert len(urls) == 10
    assert len({(url.user_id, url.url_hash) for url in urls}) == 10
