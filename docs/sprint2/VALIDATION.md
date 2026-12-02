# Sprint II validation status — December 2, 2026

PR #5 (Charbel-Faddoul) and PR #6 (taliasemaan) were verified against all 78
files in each prepared handoff and merged into `sprint2`, retaining both
students' original commits. No content differences, missing files or unexpected
files were found; text line-ending normalization was the only byte difference.
The merged version again passed 162 tests and 5 subtests, and all nine actual
Docker HTTP smoke checks. The shared Compose update now points each service
to its owned Dockerfile and supplies the separate token signing configuration.
Post-merge evidence is under `evidence/integration/merged-check/`.

The current combined working tree passed **162 tests and 5 subtests**, with no
failures or skips, using `python -m pytest tests -q`. The original real-HTTP
nine-service integration test remains included. Its isolated database does not
modify demonstration data. The final JUnit artifact is in
`evidence/integration/pytest-all-students-final.xml`.

All nine actual Makefile/PyBuilder package workflows passed from their service
directories. Safe build logs and generated coverage/JUnit outputs are retained
under each student's evidence directory. Per-service coverage totals include
the named service plus its shared helpers; they are not claims of complete
coverage of every shared module. `evidence/coverage-summary.json` records the
actual covered/missing line counts. Coverage tests are isolated Flask/SQLite
tests with explicitly documented dependency doubles; the separate integration
and Docker checks exercise genuine HTTP dependencies.

The nine rebuilt containers reached healthy TCP-probe status. Real Docker HTTP
checks exercised the original business flow and Khalil's 400/401/403/404/500/503
responses, followed by all students' selected enhancements. These checks
verified analyst favorites and duplicate protection, a real 429 create quota,
version coexistence, readiness after a real dependency outage and recovery,
recommendation access, new analytics, and token-key rotation with a grace
period followed by previous-key retirement. The circuit test verified actual
open, half-open and recovered closed states. Its logs were captured before
subsequent container recreation could replace them. The dedicated demo
database retained its saved asset through restarts; earlier evidence also
verified persistence through container recreation.

Supporting Docker evidence is in `evidence/integration/`. Requests were made
through Python's HTTP client: **these outputs are not Postman screenshots**.
Authentication secrets, passwords, bearer tokens and fixture databases are
excluded from the exported evidence and student handoffs.

## Final evidence and submission

All 54 genuine Postman screenshots (six required HTTP codes for each of nine
services) are saved under `screenshots/sprint2/postman/`. Unexpected 500s were
demonstrated through temporary uncaught exceptions in disposable containers;
the modified response helpers were restored and checked against merged Git
source. Real dependency stops demonstrated 503s, followed by recovery.
`evidence/faults/` retains actual safe server diagnostics.

`evidence/docker-final/` records all nine image/container inspections, real
stop/restart commands, final successful HTTP checks and persistence through
container recreation. `evidence/enhancements/` contains fresh actual HTTP
demonstrations of favorites ownership, configurable throttling, readiness,
circuit recovery, analytics, version coexistence and recommendation rules.
The normal rate-limit configuration was restored after its short demonstration.

The named Sprint II Word report embeds 134 captioned figures beside explanations,
including both sprints' genuine Git history and real generated-file contents.
The table of contents is a populated automatic Word field. Full-size originals
remain in Git; Postman crops in the report preserve the method/URL and actual
response status/body without changing the screenshot content.

External actions remain: TA invitations for NourSN2004, HusseinMoukalled and
ranimtahmoush were still pending acceptance on December 2; complete CREATES for
anyone who missed it in Sprint I. Only one team member uploads the five separate
requested files to Moodle once, before December 4 at 23:59 Beirut time.

The original Sprint I report remains byte-for-byte unchanged and recoverable
alongside the tagged `sprint1-final` baseline. Moodle submission is by one team
member, once, as separate requested files; the development handoff ZIPs are not
the Moodle deliverable.
