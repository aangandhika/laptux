"""The `laptux` command line (SPEC.md §11.4). Standard library only: it never loads GTK."""

from .main import SHORTCUTS, build_parser, help_text, main

__all__ = ["SHORTCUTS", "build_parser", "help_text", "main"]
