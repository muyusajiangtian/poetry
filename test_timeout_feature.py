from __future__ import annotations

import sys
from pathlib import Path

src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from poetry.core.packages.package import Package
from poetry.core.packages.project_package import ProjectPackage
from poetry.core.version.markers import parse_marker
from cleo.io.null_io import NullIO
from poetry.repositories import Repository
from poetry.repositories import RepositoryPool
from poetry.factory import Factory
from poetry.puzzle.provider import Provider
from poetry.mixology.version_solver import VersionSolver
from poetry.puzzle.exceptions import SolverTimeoutError


def add_to_repo(
    repository: Repository,
    name: str,
    version: str,
    deps: dict[str, str] | None = None,
) -> None:
    package = Package(name, version)
    if deps:
        for dep_name, dep_constraint in deps.items():
            package.add_dependency(Factory.create_dependency(dep_name, dep_constraint))
    repository.add_package(package)


def test_solver_timeout_raises_exception():
    print("Test 1: Testing timeout raises exception...")
    
    root = ProjectPackage("myapp", "0.0.0")
    repo = Repository("repo")
    pool = RepositoryPool()
    pool.add_repository(repo)
    
    root.add_dependency(Factory.create_dependency("a", "*"))
    root.add_dependency(Factory.create_dependency("b", "*"))

    for i in range(1, 10):
        add_to_repo(repo, "a", f"{i}.0.0", deps={"c": f"=={i}.0.0"})
        add_to_repo(repo, "b", f"{i}.0.0", deps={"c": f"!={i}.0.0"})
        add_to_repo(repo, "c", f"{i}.0.0")

    provider = Provider(root, pool, NullIO())
    solver = VersionSolver(root, provider, timeout=0.001)

    try:
        with provider.use_latest_for([]):
            solver.solve()
        print("  FAILED: Expected SolverTimeoutError but none was raised")
        return False
    except SolverTimeoutError as e:
        print(f"  PASSED: SolverTimeoutError raised as expected")
        print(f"    Timeout: {e.timeout}s")
        print(f"    Attempted solutions: {e.attempted_solutions}")
        return True


def test_solver_without_timeout_still_works():
    print("\nTest 2: Testing solver without timeout still works...")
    
    root = ProjectPackage("myapp", "0.0.0")
    repo = Repository("repo")
    pool = RepositoryPool()
    pool.add_repository(repo)

    root.add_dependency(Factory.create_dependency("a", "*"))
    root.add_dependency(Factory.create_dependency("b", "*"))

    add_to_repo(repo, "a", "1.0.0", deps={"c": "^1.0.0"})
    add_to_repo(repo, "a", "2.0.0", deps={"c": "^2.0.0"})
    add_to_repo(repo, "b", "1.0.0", deps={"c": "^1.0.0"})
    add_to_repo(repo, "c", "1.0.0")
    add_to_repo(repo, "c", "2.0.0")

    provider = Provider(root, pool, NullIO())
    solver = VersionSolver(root, provider, timeout=None)

    try:
        with provider.use_latest_for([]):
            solution = solver.solve()
        packages = {p.name: str(p.version) for p in solution.packages}
        print(f"  PASSED: Solved successfully")
        print(f"    Packages: {packages}")
        return True
    except Exception as e:
        print(f"  FAILED: Unexpected error: {e}")
        return False


def test_complex_dependency_with_markers():
    print("\nTest 3: Testing complex dependency with markers...")
    
    root = ProjectPackage("myapp", "0.0.0")
    repo = Repository("repo")
    pool = RepositoryPool()
    pool.add_repository(repo)

    tensorflow_dep = Factory.create_dependency("tensorflow", ">=2.16.2")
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

    provider = Provider(root, pool, NullIO())
    solver = VersionSolver(root, provider, timeout=None)

    try:
        with provider.use_latest_for([]):
            solution = solver.solve()
        packages = {p.name: str(p.version) for p in solution.packages}
        print(f"  PASSED: Solved successfully")
        print(f"    Packages: {packages}")
        return True
    except Exception as e:
        print(f"  FAILED: Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("=" * 60)
    print("Testing Poetry Dependency Resolution Timeout Feature")
    print("=" * 60)
    
    results = []
    results.append(test_solver_timeout_raises_exception())
    results.append(test_solver_without_timeout_still_works())
    results.append(test_complex_dependency_with_markers())
    
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Passed: {passed}/{total}")
    
    if passed == total:
        print("\nAll tests passed!")
        return 0
    else:
        print("\nSome tests failed!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
