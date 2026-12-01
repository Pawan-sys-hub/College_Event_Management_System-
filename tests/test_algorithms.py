"""Tests for the hand-written algorithms in app/services/algorithms.py."""
from datetime import datetime, timedelta
from types import SimpleNamespace as Obj

import pytest

from app.services.algorithms import (attendance_percentage, cosine_similarity, event_status,
                                     has_time_clash, next_from_waitlist, recommend_events)

T = datetime(2026, 12, 12, 10, 0)     # a fixed time, so the tests never depend on "today"


# ----- 1. cosine similarity + recommendations -----
def test_cosine_same_direction_is_1():
    assert cosine_similarity([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0)

def test_cosine_nothing_in_common_is_0():
    assert cosine_similarity([1, 0], [0, 1]) == 0

def test_cosine_empty_vector_is_0():
    assert cosine_similarity([0, 0], [1, 1]) == 0

def test_cosine_known_value():
    # [1,1] and [1,0]: 1 / (sqrt(2) * 1) = 0.7071
    assert cosine_similarity([1, 1], [1, 0]) == pytest.approx(0.7071, abs=1e-4)

def test_cosine_different_lengths_raise():
    with pytest.raises(ValueError):
        cosine_similarity([1], [1, 2])

def test_recommend_prefers_interests_and_department():
    cats = ["Technology", "Sports", "Culture"]
    user = Obj(interest_list=["Technology"], department="BCA")
    tech_bca = Obj(category_name="Technology", department="BCA")
    tech_bba = Obj(category_name="Technology", department="BBA")
    sports_all = Obj(category_name="Sports", department="All")
    result = recommend_events(user, [sports_all, tech_bba, tech_bca], cats, how_many=3)
    assert [e for e, _ in result] == [tech_bca, tech_bba, sports_all]
    assert result[0][1] == 100                      # same category AND same department

def test_recommend_attended_events_count():
    cats = ["Technology", "Sports"]
    user = Obj(interest_list=[], department="BCA")
    tech = Obj(category_name="Technology", department="BBA")
    sports = Obj(category_name="Sports", department="BBA")
    result = recommend_events(user, [tech, sports], cats, attended_categories=["Sports", "Sports"])
    assert result[0][0] is sports

def test_recommend_how_many():
    cats = ["Technology"]
    user = Obj(interest_list=["Technology"], department="BCA")
    events = [Obj(category_name="Technology", department="All") for _ in range(5)]
    assert len(recommend_events(user, events, cats, how_many=2)) == 2


# ----- 2. FIFO waitlist -----
def test_waitlist_oldest_first():
    a = Obj(status="waitlisted", created_at=T + timedelta(minutes=5))
    b = Obj(status="waitlisted", created_at=T)                  # joined first
    c = Obj(status="registered", created_at=T - timedelta(days=1))
    assert next_from_waitlist([a, b, c]) is b

def test_waitlist_empty():
    assert next_from_waitlist([Obj(status="registered", created_at=T)]) is None
    assert next_from_waitlist([]) is None


# ----- 3. time clash -----
def ev(id, start_h, end_h):
    return Obj(id=id, start_at=T.replace(hour=start_h), end_at=T.replace(hour=end_h))

def test_clash_when_overlapping():
    assert has_time_clash(ev(1, 10, 12), [ev(2, 11, 13)]).id == 2

def test_no_clash_when_touching():
    assert has_time_clash(ev(1, 10, 12), [ev(2, 12, 14)]) is None    # 12:00 end = 12:00 start

def test_clash_when_inside():
    assert has_time_clash(ev(1, 9, 17), [ev(2, 11, 12)]) is not None

def test_same_event_is_not_a_clash():
    assert has_time_clash(ev(1, 10, 12), [ev(1, 10, 12)]) is None


# ----- 4. event status -----
def make_event(cancelled=False):
    return Obj(is_cancelled=cancelled, start_at=T, end_at=T + timedelta(hours=2))

@pytest.mark.parametrize("now, expected", [
    (T - timedelta(minutes=1), "upcoming"),
    (T, "ongoing"),                                   # starts exactly now
    (T + timedelta(hours=1), "ongoing"),
    (T + timedelta(hours=2), "completed"),            # ends exactly now
])
def test_event_status(now, expected):
    assert event_status(make_event(), now) == expected

def test_cancelled_beats_everything():
    assert event_status(make_event(cancelled=True), T - timedelta(days=1)) == "cancelled"


# ----- 5. attendance percentage -----
@pytest.mark.parametrize("attended, registered, expected", [
    (41, 58, 71), (0, 10, 0), (10, 10, 100), (0, 0, 0), (1, 3, 33),
])
def test_attendance_percentage(attended, registered, expected):
    assert attendance_percentage(attended, registered) == expected
