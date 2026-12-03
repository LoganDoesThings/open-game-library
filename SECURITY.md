# Security policy

## Supported versions

Savepoint is an early-stage project. Security fixes are considered for the
current `main` branch; older commits and locally built packages may not receive
backports.

## Reporting a vulnerability

Please report suspected vulnerabilities privately through this repository's
**Security** tab using **Report a vulnerability**. Do not open a public issue
or discussion for an unpatched vulnerability.

Include the affected commit or version, operating system, impact, and concise
steps to help us reproduce the issue. Sanitize logs and remove passwords,
tokens, personal data, game files, firmware, and saves. Do not attach
copyrighted content.

We will review reports and coordinate any public disclosure with the reporter.
Triage and fixes depend on severity, scope, and maintainer availability; no
response or remediation deadline is guaranteed.

## Scope and safety

This policy covers Savepoint code and packaging maintained in this repository.
For vulnerabilities in third-party cores, libraries, or upstream projects,
please report directly to the relevant maintainers and let us know privately
if Savepoint is affected.

Savepoint and its experimental integrations are not security sandboxes.
Emulator cores and game/title content may execute code. Do not run untrusted
content to investigate or demonstrate a report. A separate process or an
offline-network setting does not make it safe.

Savepoint writes configuration and save RAM using uniquely named temporary
files and replaces the destination only after the write succeeds. Save RAM
loads are bounded and mismatched sizes are rejected. These safeguards help
protect local data; they do not isolate native cores or make untrusted games
safe. Use trusted cores and keep independent backups of saves and console data.
