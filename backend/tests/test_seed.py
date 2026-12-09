"""
Script Name : test_seed.py
Description : Seed script tests
Author      : @tonybnya
"""

import pytest
from sqlmodel import Session, select

from database import engine
from models import DeletedUrl, ExpiredUrl, Url, User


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


def test_seed_creates_urls_with_and_without_titles(client):
    from seed import seed

    seed(num_users=2, urls_per_user=3)

    with Session(engine) as session:
        urls = session.scalars(select(Url)).all()

    assert len(urls) == 6
    assert any(url.title is None for url in urls)
    assert any(url.title for url in urls)
    assert all(
        url.title is None or (url.title == url.title.strip() and len(url.title) <= 100)
        for url in urls
    )


def test_seed_creates_varied_urls(client):
    from datetime import UTC, datetime

    from seed import seed

    seed(num_users=2, urls_per_user=10)

    with Session(engine) as session:
        urls = session.scalars(select(Url)).all()

    assert len(urls) == 20
    assert any(url.is_custom_alias for url in urls)
    assert any(not url.is_custom_alias for url in urls)

    expiring = [url for url in urls if url.expires_at is not None]
    assert expiring
    assert len(expiring) < len(urls)
    now = datetime.now(UTC)
    assert all(
        (
            url.expires_at
            if url.expires_at.tzinfo
            else url.expires_at.replace(tzinfo=UTC)
        )
        > now
        for url in expiring
    )

    # Every user gets the mix, not just the pool as a whole.
    for user_id in {url.user_id for url in urls}:
        own = [url for url in urls if url.user_id == user_id]
        assert any(url.is_custom_alias for url in own)
        assert any(url.title is None for url in own)
        assert any(url.expires_at is not None for url in own)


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


def _aware(value):
    from datetime import UTC

    return value if value.tzinfo else value.replace(tzinfo=UTC)


def test_seed_varies_user_and_url_timestamps(client):
    from datetime import UTC, datetime, timedelta

    from seed import seed

    seed(num_users=3, urls_per_user=10)

    with Session(engine) as session:
        users = session.scalars(select(User)).all()
        urls = session.scalars(select(Url)).all()

    now = datetime.now(UTC)
    week_ago = now - timedelta(days=7)

    user_created = [_aware(user.created_at) for user in users]
    assert max(user_created) - min(user_created) >= timedelta(days=30)
    assert any(created > week_ago for created in user_created)
    assert any(created < week_ago for created in user_created)
    assert all(_aware(user.updated_at) >= _aware(user.created_at) for user in users)
    assert any(user.updated_at == user.created_at for user in users)
    assert any(user.updated_at > user.created_at for user in users)

    owners = {user.user_id: _aware(user.created_at) for user in users}
    url_created = [_aware(url.created_at) for url in urls]
    assert max(url_created) - min(url_created) >= timedelta(days=30)
    assert any(created > week_ago for created in url_created)
    assert any(created < week_ago for created in url_created)
    assert all(created <= now for created in url_created)
    assert all(_aware(url.created_at) >= owners[url.user_id] for url in urls)


def test_seed_del_creates_only_deleted_urls(client):
    from seed import seed

    seed(num_deleted=4)

    with Session(engine) as session:
        assert session.scalars(select(User)).all() == []
        assert session.scalars(select(Url)).all() == []
        deleted = session.scalars(select(DeletedUrl)).all()
    assert len(deleted) == 4
    assert all(d.username for d in deleted)


def test_seed_del_creates_varied_deleted_urls(client):
    from datetime import UTC, datetime, timedelta

    from seed import seed

    seed(num_users=2, urls_per_user=3, num_deleted=10)

    with Session(engine) as session:
        users = session.scalars(select(User)).all()
        urls = session.scalars(select(Url)).all()
        deleted = session.scalars(select(DeletedUrl)).all()

    assert len(users) == 2
    assert len(urls) == 6
    assert len(deleted) == 10

    seeded_usernames = {user.username for user in users}
    assert {d.username for d in deleted} == seeded_usernames
    assert any(d.was_custom_alias for d in deleted)
    assert any(not d.was_custom_alias for d in deleted)
    assert any(d.title is None for d in deleted)
    assert any(d.title for d in deleted)
    assert any(d.expires_at is not None for d in deleted)
    assert any(d.expires_at is None for d in deleted)
    assert len({d.short_code for d in deleted}) == 10

    now = datetime.now(UTC)
    created = [_aware(d.url_created_at) for d in deleted]
    deleted_at = [_aware(d.deleted_at) for d in deleted]
    assert max(deleted_at) - min(deleted_at) >= timedelta(days=30)
    assert any(d > now - timedelta(days=7) for d in deleted_at)
    assert any(d < now - timedelta(days=7) for d in deleted_at)
    assert all(d >= c for d, c in zip(deleted_at, created, strict=True))
    assert all(d <= now for d in deleted_at)


def test_seed_del_flag_via_cli(client, monkeypatch):
    import sys

    import seed as seed_module

    monkeypatch.setattr(sys, "argv", ["seed.py", "--del", "3"])
    seed_module.main()

    with Session(engine) as session:
        assert len(session.scalars(select(DeletedUrl)).all()) == 3


def test_reset_database_clears_all_tables(client):
    from seed import reset_database, seed

    seed(num_users=2, urls_per_user=3, num_deleted=2)

    reset_database()

    with Session(engine) as session:
        assert session.scalars(select(User)).all() == []
        assert session.scalars(select(Url)).all() == []
        assert session.scalars(select(DeletedUrl)).all() == []


def test_reset_refuses_non_sqlite_database(client, monkeypatch):
    import seed as seed_module

    seed_module.seed(num_users=1, urls_per_user=1)
    monkeypatch.setattr(seed_module, "is_sqlite", False)

    with pytest.raises(SystemExit):
        seed_module.reset_database()

    with Session(engine) as session:
        assert len(session.scalars(select(User)).all()) == 1


def test_cli_reset_alone_clears_database(client, monkeypatch):
    import sys

    import seed as seed_module

    seed_module.seed(num_users=2, urls_per_user=2, num_deleted=2)
    monkeypatch.setattr(sys, "argv", ["seed.py", "--reset"])
    seed_module.main()

    with Session(engine) as session:
        assert session.scalars(select(User)).all() == []
        assert session.scalars(select(DeletedUrl)).all() == []


def test_cli_reset_then_seed_replaces_everything(client, monkeypatch):
    import sys

    import seed as seed_module

    seed_module.seed(num_users=3, urls_per_user=3, num_deleted=3)
    monkeypatch.setattr(
        sys,
        "argv",
        ["seed.py", "--reset", "--users", "1", "--urls", "2", "--del", "2"],
    )
    seed_module.main()

    with Session(engine) as session:
        assert len(session.scalars(select(User)).all()) == 1
        assert len(session.scalars(select(Url)).all()) == 2
        assert len(session.scalars(select(DeletedUrl)).all()) == 2


def test_seed_expired_creates_varied_snapshots(client):
    from datetime import UTC, datetime

    from seed import seed

    seed(num_users=2, urls_per_user=2, num_expired=6)

    with Session(engine) as session:
        expired = session.scalars(select(ExpiredUrl)).all()

    assert len(expired) == 6
    assert any(e.was_custom_alias for e in expired)
    assert any(not e.was_custom_alias for e in expired)
    assert any(e.title is None for e in expired)
    assert any(e.title for e in expired)
    now = datetime.now(UTC)
    assert all(_aware(e.url_created_at) < _aware(e.expires_at) for e in expired)
    assert all(_aware(e.expires_at) <= _aware(e.purged_at) for e in expired)
    assert all(_aware(e.purged_at) <= now for e in expired)
    assert all(e.username for e in expired)


def test_seed_expired_flag_via_cli(client, monkeypatch):
    import sys

    import seed as seed_module

    monkeypatch.setattr(sys, "argv", ["seed.py", "--expired", "3"])
    seed_module.main()

    with Session(engine) as session:
        assert len(session.scalars(select(ExpiredUrl)).all()) == 3
