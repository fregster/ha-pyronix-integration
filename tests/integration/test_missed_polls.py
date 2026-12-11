# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from custom_components.pyronix_cloud.missed_polls import TOLERATED_MISSES, MissedPolls


def test_no_state_to_keep_before_the_first_success() -> None:
    polls = MissedPolls()
    assert not polls.failed()
    assert polls.missed == 1


def test_one_miss_is_tolerated_by_default() -> None:
    assert TOLERATED_MISSES == 1
    polls = MissedPolls()
    polls.succeeded()
    assert polls.failed()
    assert not polls.failed()
    assert not polls.failed()
    assert polls.missed == 3


def test_success_starts_the_count_again() -> None:
    polls = MissedPolls(tolerated=2)
    polls.succeeded()
    assert polls.failed()
    assert polls.failed()
    polls.succeeded()
    assert polls.missed == 0
    assert polls.failed()
