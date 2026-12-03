"""The privileged helper, run as root through pkexec or the restore service (SPEC.md §10)."""

from .main import main

__all__ = ["main"]
