import pytest

from app.limits import LimitExceeded, give_back, take


def _count(db, key):
    row = db.execute(
        "select count from usage_counters where key = %s and day = current_date", (key,)
    ).fetchone()
    return row[0] if row else 0


def test_allows_up_to_limit(db):
    for _ in range(3):
        take(db, "k", 3)
    with pytest.raises(LimitExceeded):
        take(db, "k", 3)


def test_amount_counts(db):
    take(db, "e", 10, amount=8)
    with pytest.raises(LimitExceeded):
        take(db, "e", 10, amount=3)
    assert _count(db, "e") == 8


def test_give_back(db):
    take(db, "g", 1)
    give_back(db, "g")
    take(db, "g", 1)


def test_new_day_resets(db):
    db.execute("insert into usage_counters (key, day, count) values ('d', current_date - 1, 5)")
    take(db, "d", 5)
    assert _count(db, "d") == 1


def test_amount_above_limit_on_fresh_key(db):
    with pytest.raises(LimitExceeded):
        take(db, "big", 10, amount=11)
    assert _count(db, "big") == 0
