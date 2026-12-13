"""No test may carry an unmarked calendar literal.

AG-0133 found the same `2026-12-11T09:30` stamp in seven places across five test files; two of them
turned `main` permanently red on the day the appointment arrived, because the product correctly refuses
to book a time in the past and the assertion was pinned to that stamp (AG-0134). The dates were the
disease and the red suite was the symptom.

A rule that banned date literals outright would be wrong: this suite deliberately uses fixed instants in
three legitimate ways - a past appointment that must be refused, pure-function clock inputs in
`test_checkpoint10_notice.py` and `test_checkpoint9_shop_reply.py`, and offer validity windows in
`test_offers.py`. What is not acceptable is a date literal whose date matters to the outcome and which
nothing explains, because that is the shape that rots silently.

So the rule is about the marker, not the literal: an ISO-8601 date-time string in a test must carry a
`# fixed date: <why>` comment on the same line. A test that writes one has to say why it is safe to
pin, and a reviewer can see the claim. `backend/tests/appointments.py` exists so that a test which
needs an ordinary future appointment does not need a literal at all.
"""
import re
from pathlib import Path

# A quoted ISO-8601 date-time, which is the shape an appointment takes through the admin routes.
DATE_TIME_LITERAL = re.compile(r"""["']20\d\d-\d\d-\d\dT""")

# The escape hatch, deliberately verbose so it cannot be typed by accident.
MARKER = "# fixed date:"


def test_no_csv_or_iso_datetime_literal_is_unexplained():
    here = Path(__file__).resolve().parent
    offenders = []
    for path in sorted(here.glob("test_*.py")):
        if path.name == Path(__file__).name:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if DATE_TIME_LITERAL.search(line) and MARKER not in line:
                offenders.append(f"{path.name}:{number}: {line.strip()}")
    assert not offenders, (
        "Date-time literals in tests must say why the date is safe to pin, with a "
        f"`{MARKER} <reason>` comment on the same line. Use backend/tests/appointments.py for an "
        "ordinary future appointment. Unmarked:\n" + "\n".join(offenders)
    )


def test_the_datetime_rule_can_actually_catch_something():
    # A guard that cannot fail is decoration. This proves the pattern matches the shape AG-0133 found,
    # and that a marked line passes, without needing a fixture file to go stale.
    sample = '    ask_and_confirm(client, lead, appointment="2026-12-11T09:30:00")'
    assert DATE_TIME_LITERAL.search(sample)
    assert MARKER not in sample
    marked = '    appointment="2020-01-01T09:00:00")  # fixed date: a past appointment must be refused'
    assert MARKER in marked
