# Security Policy

Publisher: **Rootlooper** · Author: **Owen Archaea**  
Product: **Orae Aevara**

## Supported versions


| Version | Supported                                 |
| ------- | ----------------------------------------- |
| 1.0.1   | Yes                                       |
| < 1.0.1 | No (pre-publication / engineering tracks) |


## Reporting a vulnerability

Please **do not** open a public GitHub issue with exploit details.

1. Contact the publisher / author through the channel listed on the GitHub organization or repository “Security” tab (when enabled).
2. Include: affected version, package type (installer / portable / AppImage / …), and steps to reproduce.
3. Allow reasonable time for assessment before public disclosure.



## Release integrity

Users should verify release artifacts: 

- [docs/publication/VERIFYING_ORAE_RELEASES.md](docs/publication/VERIFYING_ORAE_RELEASES.md)

Unsigned rehearsal candidates (PUB-1) provide SHA-256 checksums only. Official PUB-2 releases add cryptographic signatures.

## Scope notes

Orae Aevara production packages are intended to run **offline**. Network-facing components in the development stack (e.g. FastAPI) are not part of the sealed end-user runtime.

***Currently there are no signed installer artifacts***