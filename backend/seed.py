"""
Script Name : seed.py
Description : Seed the database with fake users and URLs
Author      : @tonybnya
"""

import argparse
import secrets
from datetime import UTC, datetime, timedelta

from faker import Faker
from sqlmodel import Session, select

from database import create_db_and_tables, engine
from models import DeletedUrl, DeletedUser, ExpiredUrl, Url, User
from routers.urls import generate_short_code, hash_long_url
from security import hash_password

SEED_PASSWORD = "password123"
MAX_USERNAME_LENGTH = 20
USERNAME_SUFFIX_LENGTH = 4


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def unique_username(fake: Faker, used: set[str]) -> str:
    while True:
        base = fake.user_name()[: MAX_USERNAME_LENGTH - USERNAME_SUFFIX_LENGTH]
        suffix = secrets.randbelow(10**USERNAME_SUFFIX_LENGTH)
        candidate = f"{base}{suffix:0{USERNAME_SUFFIX_LENGTH}d}"
        if candidate not in used:
            used.add(candidate)
            return candidate


def unique_short_code(used: set[str]) -> str:
    while True:
        short_code = generate_short_code()
        if short_code not in used:
            used.add(short_code)
            return short_code


def seed(
    num_users: int = 0,
    urls_per_user: int = 0,
    num_deleted: int = 0,
    num_expired: int = 0,
    num_deleted_users: int = 0,
) -> None:
    create_db_and_tables()
    fake = Faker()

    with Session(engine) as session:
        existing_usernames = list(session.scalars(select(User.username)).all())
        usernames = set(existing_usernames)
        short_codes = set(session.scalars(select(Url.short_code)).all())

        # Backdate users over roughly the last 170 days so account ages,
        # list ordering, and last-7-days stats look realistic. updated_at
        # is at or after created_at, capped at now.
        now = datetime.now(UTC)
        users = []
        while len(users) < num_users:
            user_index = len(users)
            created_at = now - timedelta(
                days=1 + (user_index * 53) % 170,
                hours=(user_index * 7) % 24,
                minutes=(user_index * 13) % 60,
            )
            users.append(
                User(
                    username=unique_username(fake, usernames),
                    password_hash=hash_password(SEED_PASSWORD),
                    created_at=created_at,
                    updated_at=min(
                        created_at
                        + timedelta(days=(user_index * 11) % 30, hours=user_index),
                        now,
                    ),
                )
            )
        session.add_all(users)
        session.flush()

        for user_position, user in enumerate(users):
            user_age_days = max((now - user.created_at).days, 1)
            for index in range(urls_per_user):
                # fake.url() repeats often; the trailing index keeps each
                # (user_id, url_hash) unique for the partial unique index.
                long_url = f"{fake.url().rstrip('/')}/{index}"

                # Deterministic variation by position, so every user gets a
                # mix: every 3rd URL has no title, every 4th uses a custom
                # alias, every 5th expires. The cycles overlap, so the
                # combinations vary too. created_at is spread between the
                # user's own creation and now, never before either bound.
                created_at = min(
                    user.created_at
                    + timedelta(
                        days=(index * 17 + user_position * 29) % user_age_days,
                        hours=(index * 5) % 24,
                        minutes=(index * 11) % 60,
                    ),
                    now,
                )
                session.add(
                    Url(
                        short_code=unique_short_code(short_codes),
                        is_custom_alias=index % 4 == 3,
                        long_url=long_url,
                        url_hash=hash_long_url(long_url),
                        title=fake.catch_phrase() if index % 3 != 2 else None,
                        user_id=user.user_id,
                        created_at=created_at,
                        expires_at=(
                            now + timedelta(days=index + 1, hours=index)
                            if index % 5 == 4
                            else None
                        ),
                    )
                )

        # Deleted-url snapshots, attributed round-robin to existing and
        # newly seeded users. Same variation cycles as live URLs, with
        # url_created_at backdated up to ~150 days and deleted_at between
        # creation and now (capped), so admin deleted stats look realistic.
        username_pool = existing_usernames + [user.username for user in users]
        if (num_deleted or num_expired) and not username_pool:
            username_pool = [unique_username(fake, usernames)]
        for index in range(num_deleted):
            url_created_at = now - timedelta(
                days=(index * 37) % 150 + index % 3,
                hours=(index * 5) % 24,
            )
            deleted_at = min(
                url_created_at + timedelta(days=(index * 19) % 90, hours=index % 24),
                now,
            )
            session.add(
                DeletedUrl(
                    short_code=unique_short_code(short_codes),
                    long_url=f"{fake.url().rstrip('/')}/deleted-{index}",
                    title=fake.catch_phrase() if index % 3 != 2 else None,
                    username=username_pool[index % len(username_pool)],
                    was_custom_alias=index % 4 == 3,
                    expires_at=(
                        deleted_at + timedelta(days=7 + index)
                        if index % 5 == 4
                        else None
                    ),
                    url_created_at=url_created_at,
                    deleted_at=deleted_at,
                )
            )

        # Expired-url snapshots: created 30-119 days ago, expired 1-20 days
        # after creation, purged shortly after expiry. All timestamps are
        # in the past, and the same title/alias variation cycles apply.
        for index in range(num_expired):
            url_created_at = now - timedelta(
                days=30 + (index * 37) % 90,
                hours=(index * 5) % 24,
            )
            expires_at = url_created_at + timedelta(
                days=1 + (index * 7) % 20,
                hours=index % 24,
            )
            session.add(
                ExpiredUrl(
                    short_code=unique_short_code(short_codes),
                    long_url=f"{fake.url().rstrip('/')}/expired-{index}",
                    title=fake.catch_phrase() if index % 3 != 2 else None,
                    username=username_pool[index % len(username_pool)],
                    was_custom_alias=index % 4 == 3,
                    expires_at=expires_at,
                    url_created_at=url_created_at,
                    purged_at=min(
                        expires_at + timedelta(hours=(index * 3) % 48),
                        now,
                    ),
                )
            )

        # Deleted-user snapshots: accounts created over roughly the last
        # 170 days and deleted 1-90 days later, so totals, recent lists,
        # and the 14-day chart all have believable variation.
        for index in range(num_deleted_users):
            user_created_at = now - timedelta(
                days=1 + (index * 53) % 170,
                hours=(index * 7) % 24,
                minutes=(index * 13) % 60,
            )
            session.add(
                DeletedUser(
                    username=unique_username(fake, usernames),
                    user_created_at=user_created_at,
                    user_updated_at=min(
                        user_created_at
                        + timedelta(days=(index * 11) % 30, hours=index),
                        now,
                    ),
                    deleted_at=min(
                        user_created_at
                        + timedelta(days=1 + (index * 19) % 90, hours=index % 24),
                        now,
                    ),
                )
            )

        session.commit()

    parts = []
    if num_users:
        parts.append(f"{num_users} users and {num_users * urls_per_user} URLs")
    if num_deleted:
        parts.append(f"{num_deleted} deleted URLs")
    if num_expired:
        parts.append(f"{num_expired} expired URLs")
    if num_deleted_users:
        parts.append(f"{num_deleted_users} deleted users")
    print("Seeded " + " and ".join(parts) + ".")


def list_credentials() -> None:
    with Session(engine) as session:
        users = session.scalars(select(User).order_by(User.username)).all()

    if not users:
        print("No users found.")
        return

    print(f"{'USERNAME':<20} PASSWORD")
    for user in users:
        print(f"{user.username:<20} {SEED_PASSWORD}")


def show_credentials(username: str) -> None:
    with Session(engine) as session:
        user = session.scalars(select(User).where(User.username == username)).first()

    if user is None:
        raise SystemExit(f"User not found: {username}")

    print(f"username: {user.username}")
    print(f"password: {SEED_PASSWORD}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the database with fake data.")
    parser.add_argument("--users", type=positive_int, help="number of users to create")
    parser.add_argument("--urls", type=positive_int, help="number of URLs per user")
    parser.add_argument(
        "--del",
        dest="num_deleted",
        type=positive_int,
        help="number of deleted URLs to seed",
    )
    parser.add_argument(
        "--expired",
        dest="num_expired",
        type=positive_int,
        help="number of expired URLs to seed",
    )
    parser.add_argument(
        "--deleted-users",
        dest="num_deleted_users",
        type=positive_int,
        help="number of deleted users to seed",
    )
    parser.add_argument(
        "--list", action="store_true", help="list all users and their credentials"
    )
    parser.add_argument(
        "--show", metavar="USERNAME", help="show one user's credentials"
    )
    args = parser.parse_args()

    if args.users is not None or args.urls is not None:
        if args.users is None or args.urls is None:
            parser.error("--users and --urls must be provided together")
        seed(
            args.users,
            args.urls,
            args.num_deleted or 0,
            args.num_expired or 0,
            args.num_deleted_users or 0,
        )
        list_credentials()
    elif args.num_deleted or args.num_expired or args.num_deleted_users:
        seed(
            num_deleted=args.num_deleted or 0,
            num_expired=args.num_expired or 0,
            num_deleted_users=args.num_deleted_users or 0,
        )
    elif args.show:
        show_credentials(args.show)
    elif args.list:
        list_credentials()
    else:
        parser.error(
            "provide --users and --urls, --del <num>, --expired <num>, "
            "--deleted-users <num>, --list, or --show USERNAME"
        )


if __name__ == "__main__":
    main()
