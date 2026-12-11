# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Decide when failed polls in a row should make the entities unavailable.

The cloud relay sometimes misses a single poll (a timeout, a dropped socket),
and the next poll succeeds. Marking every entity unavailable for a whole poll
interval for that is noise, so the coordinator keeps the last panel state
through a few failed polls and reports the failure only after that.
"""

from __future__ import annotations

from typing import Final

TOLERATED_MISSES: Final = 1
"""Failed polls in a row that keep the last panel state; the next one fails."""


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

    @property
    def missed(self) -> int:
        """Failed polls since the last success."""
        return self._missed

    def succeeded(self) -> None:
        """Record fresh panel state; the count starts again."""
        self._missed = 0
        self._ever_succeeded = True

    def failed(self) -> bool:
        """Record a failed poll.

        Returns:
            Whether the last panel state may still be shown: there is one, and
            no more than the tolerated number of polls in a row have failed.
        """
        self._missed += 1
        return self._ever_succeeded and self._missed <= self._tolerated
