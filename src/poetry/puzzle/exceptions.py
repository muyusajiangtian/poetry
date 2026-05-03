from __future__ import annotations

from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from poetry.core.packages.dependency import Dependency
    from poetry.core.packages.package import Package

    from poetry.mixology.failure import SolveFailureError


class SolverTimeoutError(Exception):
    def __init__(
        self, timeout: float, attempted_solutions: int, message: str | None = None
    ) -> None:
        self._timeout = timeout
        self._attempted_solutions = attempted_solutions
        self._message = message or (
            f"Dependency resolution timed out after {timeout:.1f} seconds. "
            f"Tried {attempted_solutions} solutions."
        )
        super().__init__(self._message)

    @property
    def timeout(self) -> float:
        return self._timeout

    @property
    def attempted_solutions(self) -> int:
        return self._attempted_solutions


class SolverProblemError(Exception):
    def __init__(self, error: SolveFailureError) -> None:
        self._error = error

        super().__init__(str(error))

    @property
    def error(self) -> SolveFailureError:
        return self._error


class OverrideNeededError(Exception):
    def __init__(self, *overrides: dict[Package, dict[str, Dependency]]) -> None:
        self._overrides = overrides

    @property
    def overrides(self) -> tuple[dict[Package, dict[str, Dependency]], ...]:
        return self._overrides
