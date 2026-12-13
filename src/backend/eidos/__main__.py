"""`python -m eidos`."""

from eidos.cli.main import main

# the guard matters: worker processes import this module again
if __name__ == "__main__":
    raise SystemExit(main())
