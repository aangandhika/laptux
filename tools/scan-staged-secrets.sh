#!/bin/sh
# The secret scan before each commit, run by Lefthook from lefthook.yml (CONTRIBUTING.md,
# "Secret scan before each commit"). gitleaks reads the staged changes only, with its default
# rules, the same as the CI job "Secret scan", so it takes well under a second. It prints what it
# finds redacted, never the value itself, and refuses the commit when it finds a secret or when
# gitleaks is missing.
#
# gitleaks is looked up on PATH first, then where the setup steps put it: ~/.local/bin on Linux
# and macOS, Homebrew, and winget's package folder on Windows (Git for Windows runs this hook). A
# terminal or app started before gitleaks was installed does not see the new PATH yet.

set -eu

find_gitleaks() {
	if command -v gitleaks >/dev/null 2>&1; then
		command -v gitleaks
		return 0
	fi
	if [ -n "${LOCALAPPDATA:-}" ] && command -v cygpath >/dev/null 2>&1; then
		for candidate in "$(cygpath -u "$LOCALAPPDATA")"/Microsoft/WinGet/Packages/Gitleaks.Gitleaks_*/gitleaks.exe; do
			if [ -x "$candidate" ]; then
				echo "$candidate"
				return 0
			fi
		done
	fi
	for candidate in "$HOME/.local/bin/gitleaks" /opt/homebrew/bin/gitleaks /usr/local/bin/gitleaks; do
		if [ -x "$candidate" ]; then
			echo "$candidate"
			return 0
		fi
	done
	return 1
}

if ! gitleaks=$(find_gitleaks); then
	echo "gitleaks is not installed, so the commit is refused. Install it as CONTRIBUTING.md" >&2
	echo "says (\"Secret scan before each commit\"), then commit again." >&2
	exit 1
fi

exec "$gitleaks" git --pre-commit --staged --redact --no-banner --verbose .
