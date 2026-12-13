"""Daily digest job. Implemented in GH-3; until then it refuses to run."""

import sys


def main() -> int:
    message = (
        "The digest job is not implemented yet (see docs/specs/sprint-1/GH-3-digest-to-owner.md)."
    )
    print(message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
