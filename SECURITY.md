# Security policy

## Reporting a vulnerability

Please report security problems privately through GitHub's
**Security → Report a vulnerability** form on this repository, not in a public issue.
Include what you found, how to reproduce it, and the version (`CHANGELOG.md`) you tested.
We aim to acknowledge reports within 7 days.

## Scope

In scope: the command center (`backend/`, `frontend/`), packaging, the live-build
configuration and scripts, the SDDM and Plymouth themes.
Out of scope: vulnerabilities in Debian packages themselves (report those to Debian),
and anything that requires physical access to an unlocked live session.

## Responsible use

OBLIVION OS includes network and web assessment tools. Use them only on systems you own
or are explicitly authorized in writing to test. The application enforces an authorization
step before any active scan, but legal responsibility stays with the operator.

The security model is described in [docs/SECURITY.md](docs/SECURITY.md).
