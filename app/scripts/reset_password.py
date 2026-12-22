"""Set a new password for an account: uv run python scripts/reset_password.py <username>"""

from __future__ import annotations

import getpass
import sys

from auto_form.accounts import set_password
from auto_form.db import init_db


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    init_db()
    password = getpass.getpass("New password (at least 8 characters): ")
    if not 8 <= len(password) <= 128:
        print("Passwords must be 8 to 128 characters.")
        return 1
    if password != getpass.getpass("Repeat it: "):
        print("The passwords do not match.")
        return 1
    if not set_password(sys.argv[1], password):
        print("No account has that username.")
        return 1
    print("Password changed. That account has been logged out everywhere.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
