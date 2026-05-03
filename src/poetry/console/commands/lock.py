from __future__ import annotations

from typing import TYPE_CHECKING
from typing import ClassVar

from cleo.helpers import option

from poetry.console.commands.installer_command import InstallerCommand


if TYPE_CHECKING:
    from cleo.io.inputs.option import Option


class LockCommand(InstallerCommand):
    name = "lock"
    description = "Locks the project dependencies."

    options: ClassVar[list[Option]] = [
        option(
            "regenerate",
            None,
            "Ignore existing lock file"
            " and overwrite it with a new lock file created from scratch.",
        ),
        option(
            "timeout",
            None,
            "Timeout for dependency resolution in seconds. "
            "If not specified, there is no timeout.",
            flag=False,
        ),
    ]

    help = """
The <info>lock</info> command reads the <comment>pyproject.toml</> file from the
current directory, processes it, and locks the dependencies in the\
 <comment>poetry.lock</>
file.
By default, packages that have already been added to the lock file before
will not be updated.

<info>poetry lock</info>

<info>poetry lock --timeout 30</info>
"""

    loggers: ClassVar[list[str]] = ["poetry.repositories.pypi_repository"]

    def handle(self) -> int:
        self.installer.lock(update=self.option("regenerate"))

        timeout_str: str | None = self.option("timeout")
        if timeout_str is not None:
            try:
                timeout = float(timeout_str)
                if timeout <= 0:
                    raise ValueError("Timeout must be a positive number")
                self.installer.timeout(timeout)
            except ValueError as e:
                self.line_error(f"<error>Invalid timeout value: {e}</error>")
                return 1

        return self.installer.run()
