# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Decide when failed polls in a row should make the entities unavailable.

The cloud relay sometimes misses a single poll (a timeout, a dropped socket),
and the next poll succeeds. Marking every entity unavailable for a whole poll
interval for that is noise, so the coordinator keeps the last panel state
through a few failed polls and reports the failure only after that.

A busy panel is not a failure: somebody else (usually the phone app) holds its
one remote session, so the last state is kept for much longer.
"""

from __future__ import annotations

from time import monotonic
from typing import Final

TOLERATED_MISSES: Final = 1
"""Failed polls in a row that keep the last panel state; the next one fails."""

BUSY_LIMIT_SECONDS: Final = 3600.0
"""How long a busy panel keeps the last state before it counts as a failure."""


class MissedPolls:
    """Counts failed polls since the last successful one."""

    def __init__(self, tolerated: int = TOLERATED_MISSES) -> None:
        """Start with no failures.

        Args:
            tolerated: Failed polls in a row that may keep the last state.
        """
        self._tolerated = tolerated
        self._missed = 0
        self._ever_succeeded = False
        self._busy_since: float | None = None

    @property
    def missed(self) -> int:
        """Failed polls since the last success."""
        return self._missed

    def succeeded(self) -> None:
        """Record fresh panel state; the count starts again."""
        self._missed = 0
        self._ever_succeeded = True
        self._busy_since = None

    def busy(self) -> bool:
        """Record a poll refused because another client holds the panel.

        Returns:
            Whether the last panel state may still be shown: there is one, and
            the panel has been busy for no longer than the limit.
        """
        now = monotonic()
        if self._busy_since is None:
            self._busy_since = now
        return self._ever_succeeded and now - self._busy_since <= BUSY_LIMIT_SECONDS

    def failed(self) -> bool:
        """Record a failed poll.

        Returns:
            Whether the last panel state may still be shown: there is one, and
            no more than the tolerated number of polls in a row have failed.
        """
        self._missed += 1
        return self._ever_succeeded and self._missed <= self._tolerated
