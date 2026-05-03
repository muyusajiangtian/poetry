from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from poetry.core.version.markers import parse_marker

from poetry.factory import Factory
from poetry.mixology.version_solver import VersionSolver
from poetry.puzzle.exceptions import SolverTimeoutError
from tests.mixology.helpers import add_to_repo
from tests.mixology.helpers import check_solver_result


if TYPE_CHECKING:
    from poetry.core.packages.project_package import ProjectPackage

    from poetry.repositories import Repository
    from tests.mixology.version_solver.conftest import Provider


def test_solver_timeout_raises_exception(
    root: ProjectPackage, provider: Provider, repo: Repository
) -> None:
    root.add_dependency(Factory.create_dependency("a", "*"))
    root.add_dependency(Factory.create_dependency("b", "*"))

    for i in range(1, 20):
        add_to_repo(repo, "a", f"{i}.0.0", deps={"c": f"=={i}.0.0"})
        add_to_repo(repo, "b", f"{i}.0.0", deps={"c": f"!={i}.0.0"})
        add_to_repo(repo, "c", f"{i}.0.0")

    solver = VersionSolver(root, provider, timeout=0.001)

    with pytest.raises(SolverTimeoutError) as exc_info:
        with provider.use_latest_for([]):
            solver.solve()

    assert exc_info.value.timeout == 0.001
    assert exc_info.value.attempted_solutions >= 0
    assert "timed out" in str(exc_info.value)


def test_solver_without_timeout_still_works(
    root: ProjectPackage, provider: Provider, repo: Repository
) -> None:
    root.add_dependency(Factory.create_dependency("a", "*"))
    root.add_dependency(Factory.create_dependency("b", "*"))

    add_to_repo(repo, "a", "1.0.0", deps={"c": "^1.0.0"})
    add_to_repo(repo, "a", "2.0.0", deps={"c": "^2.0.0"})
    add_to_repo(repo, "b", "1.0.0", deps={"c": "^1.0.0"})
    add_to_repo(repo, "c", "1.0.0")
    add_to_repo(repo, "c", "2.0.0")

    check_solver_result(
        root, provider, {"a": "2.0.0", "b": "1.0.0", "c": "1.0.0"}
    )


def test_complex_dependency_chain_with_markers(
    root: ProjectPackage, provider: Provider, repo: Repository
) -> None:
    tensorflow_dep = Factory.create_dependency(
        "tensorflow", ">=2.16.2",
    )
    tensorflow_dep.marker = parse_marker(
        "sys_platform != 'darwin' or platform_machine != 'arm64'"
    )
    root.add_dependency(tensorflow_dep)
    root.add_dependency(Factory.create_dependency("statsmodels", ">=0.13.5"))

    add_to_repo(repo, "tensorflow", "2.16.2", deps={
        "numpy": ">=1.23.0",
        "scipy": ">=1.10.0",
    })
    add_to_repo(repo, "tensorflow", "2.17.0", deps={
        "numpy": ">=1.23.5",
        "scipy": ">=1.11.0",
    })

    add_to_repo(repo, "statsmodels", "0.13.5", deps={
        "numpy": ">=1.17.0",
        "scipy": ">=1.3.0",
        "pandas": ">=0.25.0",
    })
    add_to_repo(repo, "statsmodels", "0.14.0", deps={
        "numpy": ">=1.18.0",
        "scipy": ">=1.4.0",
        "pandas": ">=1.0.0",
    })

    add_to_repo(repo, "numpy", "1.23.5")
    add_to_repo(repo, "numpy", "1.24.0")
    add_to_repo(repo, "scipy", "1.11.0")
    add_to_repo(repo, "scipy", "1.10.0")
    add_to_repo(repo, "pandas", "1.5.3", deps={"numpy": ">=1.20.0"})
    add_to_repo(repo, "pandas", "2.0.0", deps={"numpy": ">=1.21.0"})

    check_solver_result(
        root,
        provider,
        {
            "tensorflow": "2.17.0",
            "statsmodels": "0.14.0",
            "numpy": "1.24.0",
            "scipy": "1.11.0",
            "pandas": "2.0.0",
        },
    )


def test_solver_timeout_with_long_backtracking(
    root: ProjectPackage, provider: Provider, repo: Repository
) -> None:
    root.add_dependency(Factory.create_dependency("foo", "*"))
    root.add_dependency(Factory.create_dependency("bar", "*"))

    for i in range(1, 50):
        add_to_repo(repo, "foo", f"{i}.0.0", deps={"shared": f"<{i}.0.0"})
        add_to_repo(repo, "bar", f"{i}.0.0", deps={"shared": f">={i}.0.0"})
        add_to_repo(repo, "shared", f"{i}.0.0")

    solver = VersionSolver(root, provider, timeout=0.1)

    with pytest.raises(SolverTimeoutError):
        with provider.use_latest_for([]):
            solver.solve()
