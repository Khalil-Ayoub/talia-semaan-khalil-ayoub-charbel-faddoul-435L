# Sprint II work and ownership

Continue the existing nine services on branch `sprint2`. The immutable
`sprint1-final` tag identifies commit 86e738dd47f42a5b0e93a580fbb47b93c753617d.
The original report remains `docs/Common Sprint 1 Report.docx`; verify it with
`python scripts/check_sprint1_baseline.py`. Do not create a duplicate service tree.

## Required work for every service

- PyBuilder metadata/dependencies/tasks and a Makefile, executed from the service directory.
- Meaningful Pytest cases with fixtures, success/failure paths, boundaries and exception assertions.
- A service Dockerfile and real image/container execution, networking, persistent data, logs and restart evidence.
- CPU, line, memory and coverage profiles using actual service code and a repeatable workload.
- Three justified optimization opportunities and measured before/after improvements for each assigned service.
- Actual Postman evidence for applicable 400, 401, 403, 404, 500 and 503 responses, with safe messages.
- Three distinct additional enhancements per student, clearly mapped to owned services.

## Owners and selected enhancements

The selections below extend the existing implementation. Implementation and
automated integration checks have been completed locally; final report evidence
and the teammates' own pushes remain separate completion steps. Existing Sprint I
functionality does not count as a new enhancement.

| Student | Existing services | Three selected enhancements |
|---|---|---|
| Khalil Ayoub | assets, threats, vulnerabilities | Database indexing with query plans/measurements; configurable rate limiting; analyst-owned saved investigations/favorites |
| Talia Semaan | users, logs, notifications | Secure configuration with a demonstrated credential rotation procedure beyond the existing environment variable; health/readiness checks with healthy/unhealthy states; API versioning with compatible earlier routes |
| Charbel Faddoul | incidents, reports, playbooks | Circuit breakers with closed/open/half-open recovery; security data analytics beyond Sprint I report counts; rule-based response recommendations |

Khalil's three build directories are `part1/assets`, `part1/threats` and
`part1/vulnerabilities`. They contain build/deployment configurations, not copies
of the service code. All still use the existing `part1/app.py` implementation.
Part 2 and Part 3 now also have service-specific configuration directories, using
their original modules. Their owned changes must be pushed from their accounts
before the final shared Compose configuration and report are published.

## Evidence and report

Retain actual command logs, generated files, workload definitions, measurements
and edge/failure results. Capture real execution screenshots and generated-file
contents. Embed each beside its explanation in the Sprint II report, captioned
with full name, service, requirement and operation. Source-code screenshots alone
are not proof. Record limitations and do not claim gains unsupported by data.

Use the required 13-part report structure: title page, automatic contents,
student scope, builds, Pytest, Docker, profiling/optimization, error handling,
three enhancement sections, limitations/lessons and references. Include both
sprints' genuine Git history screenshots inside the report.

Report filename: `Khalil Ayoub-Talia Semaan-Charbel Faddoul-Sprint2.docx`.
One member submits once to Moodle by December 4, 2026 at 23:59 Beirut time:
the separate Sprint II report, unchanged Sprint I report, history images for
both sprints, and a text file with full names/repository link. No combined ZIP.
Course TA collaborator accounts: NourSN2004, HusseinMoukalled and RanimTahmoush. Invitation acceptance must be verified before submission.
CREATES is required for anyone who did not attend during Sprint I.

Colleagues will receive their final changed files and push-only instructions
after integration. Their own GitHub accounts must push their owned Sprint II
changes before final review/merge into `sprint2` and final history capture.
