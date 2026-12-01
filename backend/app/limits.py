"""Daily usage limits stored in Postgres.

One SQL statement both checks and adds, so two requests arriving at the same
moment can't both slip past the limit.
"""

import psycopg

LIMIT_REACHED = "Daily limit reached. Please try again tomorrow."


class LimitExceeded(Exception):
    pass


def take(conn: psycopg.Connection, key: str, limit: int, amount: int = 1) -> None:
    if amount > limit:
        raise LimitExceeded(key)
    row = conn.execute(
        "insert into usage_counters (key, day, count) values (%(key)s, current_date, %(n)s)"
        " on conflict (key, day) do update set count = usage_counters.count + excluded.count"
        " where usage_counters.count + excluded.count <= %(limit)s"
        " returning count",
        {"key": key, "n": amount, "limit": limit},
    ).fetchone()
    if row is None:  # the update was blocked by the WHERE: over the limit
        raise LimitExceeded(key)


def give_back(conn: psycopg.Connection, key: str, amount: int = 1) -> None:
    conn.execute(
        "update usage_counters set count = greatest(count - %s, 0)"
        " where key = %s and day = current_date",
        (amount, key),
    )
