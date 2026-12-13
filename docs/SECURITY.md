# Security model

OBLIVION OS is a defensive and authorized-assessment environment. The command center is
designed so that nothing risky happens without a clear, deliberate action by the user.

## Principles

1. **Read-only by default.** Monitoring, network information, security checks and forensics
   only read. Forensic files are opened `O_RDONLY | O_NOFOLLOW | O_NOATIME`, so originals and
   their access times are preserved.
2. **No shell strings.** Every external program runs from an argument list
   (`backend/utils/proc.py`, `QProcess`). User input is validated
   (`backend/utils/validation.py`) and is never concatenated into a command line.
3. **No silent privilege.** The backend refuses to run `sudo`, `pkexec`, `doas` or `su`.
   Commands that need root are shown to the user and, after confirmation, *typed* into the
   terminal; the user presses Enter and authenticates themselves.
4. **Real authentication.** SDDM logs in through PAM. The in-app lock screen also uses PAM
   (`backend/auth/pam_auth.py`) and only unlocks on a PAM success. Passwords are never stored or logged.
5. **No fake data.** Values that cannot be read are shown as N/A. Simulation mode is opt-in
   and carries a permanent SIMULATION badge.
6. **Secrets stay out of source and config.** AI API keys come from an environment variable
   or a `0600` file under `~/.config/oblivion-os/secrets/`; the file is refused if its permissions are looser.
7. **Local first.** The AI assistant is offline by default. A remote provider is only used if
   you select one and turn off "offline only"; it then receives your question plus a short
   read-only system summary, never files or credentials.

## Penetration testing gate

Active testing (Pentest screen, or the assistant routing a "scan" request there) requires:

- a validated target (IP, CIDR up to 4,096 addresses, or hostname; option-like input rejected);
- a fixed profile (`nmap-ping`, `nmap-top100`, `nmap-service`, `nmap-ports`, `nikto-basic`);
- operator name and engagement reference;
- the typed phrase `I AM AUTHORIZED`, and the authorization target must equal the scan target.

Scans never start automatically, have a hard timeout (`pentest.max_scan_seconds`, default 900 s),
are logged with operator and reference, and the authorization is cleared after each scan.
There is no exploitation, persistence, stealth, credential-theft or destructive module.

Network discovery on the Network screen is limited to private subnets (≤1,024 hosts),
uses `nmap -sn` only, and starts only when you click it.

## AI assistant categories

| Category | Behaviour |
|---|---|
| information | Answered directly |
| read_only | Answered with read-only system tools |
| system_change | Proposed command + confirmation; inserted into terminal, not executed |
| privileged | Same, with a warning that root is required |
| security_testing | Sent to the Pentest screen with the target pre-filled; the gate still applies |
| disallowed | Refused (malware, credential theft, attacks on systems you don't own, etc.) |

## Live system defaults

- `ufw` enabled with deny-incoming; no SSH server installed.
- Live user `user` with sudo (Debian live default). Change the password (`passwd`) on untrusted networks.
- Wireshark capture allowed for the live user via the `wireshark` group.

## Known gaps

See `docs/KNOWN_LIMITATIONS.md`. Notably: the ISO is not built or boot-tested yet, Secure Boot
is untested, and the classifier for AI requests is keyword-based, so it is a safety net and not
a guarantee. The pentest gate is a workflow control, not a legal one: you are responsible for
having permission.
