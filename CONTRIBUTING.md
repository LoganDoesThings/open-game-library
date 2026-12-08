# Contributing

Thank you for helping improve Savepoint. Check existing issues and the
[roadmap](ROADMAP.md) before starting larger changes.

For a bug, describe the expected and actual behavior, steps to reproduce, the
Savepoint build, OS, CPU/GPU and driver where relevant, core and version, and
whether the issue occurs in a packaged build or source. Review logs for private
paths and personal data before sharing; do not upload games, firmware, keys,
or unreviewed saves. Report security issues using [SECURITY.md](SECURITY.md).

For code changes, keep unrelated work separate, describe the effect and limits,
and run `python3 -m unittest discover -s tests`. Documentation pages are
generated with `python3 tools/build-docs-site.py`; commit generated changes.
Pull requests to main require Linux and Windows checks. Follow the repository
license and review separate licenses before incorporating third-party code.
