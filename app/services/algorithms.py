"""
Hand-written algorithms used by CEMS (no machine-learning libraries).

  1. cosine_similarity + recommend_events   ("For you" suggestions)
  2. next_from_waitlist                     (FIFO waitlist)
  3. has_time_clash                         (no two events at the same time)
  4. event_status                           (upcoming / ongoing / completed / cancelled)
  5. attendance_percentage                  (reports)

The functions only use plain Python values, so they are easy to test (tests/test_algorithms.py).
Events are any objects with the attributes the function reads (start_at, end_at, ...).
"""
import math


# ---------------------------------------------------------------------------
# 1. Recommendations with cosine similarity
# ---------------------------------------------------------------------------

def cosine_similarity(a, b):
    """How similar two vectors are, from 0 (nothing in common) to 1 (same direction).

    Pseudocode:
        dot    <- sum of a[i] * b[i] for every i
        size_a <- square root of (sum of a[i] * a[i])
        size_b <- square root of (sum of b[i] * b[i])
        if size_a = 0 or size_b = 0: return 0        (an empty vector is similar to nothing)
        return dot / (size_a * size_b)
    """
    if len(a) != len(b):
        raise ValueError("vectors must have the same length")
    dot = sum(x * y for x, y in zip(a, b))
    size_a = math.sqrt(sum(x * x for x in a))
    size_b = math.sqrt(sum(y * y for y in b))
    if size_a == 0 or size_b == 0:
        return 0.0
    return dot / (size_a * size_b)


def user_vector(interests, attended_categories, categories):
    """The user's taste as a list of numbers, one per category.

    Pseudocode:
        for each category c:
            value <- 1 if c is in the user's interests else 0
            value <- value + (number of attended events in category c)
    So every attended event makes that category count a bit more.
    """
    return [(1 if c in interests else 0) + attended_categories.count(c) for c in categories]


def event_vector(event_category, event_department, user_department, categories):
    """The event as a list of numbers: 1 for its own category, 0 for the others,
    plus one extra position for "the event is for the user's department".

    Pseudocode:
        vector <- [1 if c = event category else 0, for each category c]
        append 1 if event department = user department or event is for "All" else 0
    """
    vector = [1 if c == event_category else 0 for c in categories]
    vector.append(1 if event_department in (user_department, "All") else 0)
    return vector


def recommend_events(user, events, categories, attended_categories=(), how_many=2):
    """Best events for a user, highest similarity first.

    user:   object with .interest_list (list of category names) and .department
    events: objects with .category_name and .department
    Returns a list of (event, match_percent) pairs.

    Pseudocode:
        u <- user_vector(interests, attended categories) + [1]   (the department position)
        for each event e:
            score <- cosine_similarity(u, event_vector(e))
        sort events by score, highest first
        return the first how_many events with score > 0, and score as a percent
    """
    attended = list(attended_categories)
    u = user_vector(user.interest_list, attended, categories) + [1]
    scored = []
    for e in events:
        v = event_vector(e.category_name, e.department, user.department, categories)
        score = cosine_similarity(u, v)
        if score > 0:
            scored.append((e, round(score * 100)))
    scored.sort(key=lambda pair: pair[1], reverse=True)   # Python's sort keeps ties in order
    return scored[:how_many]


# ---------------------------------------------------------------------------
# 2. FIFO waitlist
# ---------------------------------------------------------------------------

def next_from_waitlist(registrations):
    """Which waitlisted registration gets the free seat: the OLDEST one (first in, first out).

    registrations: objects with .status and .created_at
    Returns that registration, or None if nobody is waiting.

    Pseudocode:
        waiting <- registrations whose status is "waitlisted"
        if waiting is empty: return nothing
        return the one in waiting with the smallest created_at   (it joined first)
    """
    oldest = None
    for r in registrations:
        if r.status != "waitlisted":
            continue
        if oldest is None or r.created_at < oldest.created_at:
            oldest = r
    return oldest


# ---------------------------------------------------------------------------
# 3. Time clash
# ---------------------------------------------------------------------------

def intervals_overlap(start1, end1, start2, end2):
    """Two time intervals overlap when each one starts before the other ends.
    Touching ends (one ends at 12:00, the next starts at 12:00) is NOT a clash."""
    return start1 < end2 and start2 < end1


def has_time_clash(new_event, user_events):
    """Return the first event in user_events that overlaps new_event in time, or None.

    Pseudocode:
        for each event e the user is already registered for:
            if e is the same event as new_event: skip it
            if new.start < e.end and e.start < new.end: return e     (they overlap)
        return nothing
    """
    for e in user_events:
        if getattr(e, "id", None) is not None and e.id == getattr(new_event, "id", None):
            continue
        if intervals_overlap(new_event.start_at, new_event.end_at, e.start_at, e.end_at):
            return e
    return None


# ---------------------------------------------------------------------------
# 4. Event status
# ---------------------------------------------------------------------------

def event_status(event, now):
    """The status of an event at time `now`.

    Pseudocode:
        if the event is cancelled:   return "cancelled"
        if now < start:              return "upcoming"
        if start <= now < end:       return "ongoing"
        otherwise (now >= end):      return "completed"
    """
    if event.is_cancelled:
        return "cancelled"
    if now < event.start_at:
        return "upcoming"
    if now < event.end_at:
        return "ongoing"
    return "completed"


# ---------------------------------------------------------------------------
# 5. Attendance percentage
# ---------------------------------------------------------------------------

def attendance_percentage(attended, registered):
    """attended out of registered, as a whole-number percent.

    Pseudocode:
        if registered = 0: return 0          (avoid dividing by zero)
        return round(attended * 100 / registered)
    """
    if registered <= 0:
        return 0
    return round(attended * 100 / registered)
