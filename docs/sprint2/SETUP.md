# Sprint II setup

Install Python 3.11+, GNU Make and Docker Desktop with its Linux engine running.
The existing requirements and new build/test/profiling tools can share one
dedicated virtual environment:

```text
python -m venv .venv-sprint2
.venv-sprint2\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.venv-sprint2\Scripts\Activate.ps1
```

On Linux/macOS use the environment's `bin/python` and activation script instead.

Run build commands from each service directory, for example:

```text
cd part1/assets
make build
make test
make package
make coverage
make clean
```

On Windows the installed GNU Make executable may be named `mingw32-make`.
`PYTHON` and `PYB` can be overridden if the environment is not activated.
PyBuilder uses `--no-venvs` because it runs inside the already isolated virtual
environment. Coverage is measured explicitly by pytest-cov, not PyBuilder's
unittest coverage plugin.

Generated output normally goes to each service's `target/` directory. To use a
larger disk, set `BUILD_OUTPUT_ROOT` to a dedicated directory before building;
each service then gets its own child directory there. The tools and disk paths
are machine-local and are not required by the application itself.

## Containers

Generate a local secret once, then validate/build/start Compose:

```text
python scripts/create_local_env.py
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
```

The ignored `.env` must not be committed, included in an image or displayed in
screenshots. Run the generator only if `.env` does not already exist; it refuses
to overwrite an existing secret. Container services use Compose DNS addresses;
ordinary local Python runs keep their original localhost addresses.

All nine services share one persistent Docker volume. Host ports bind only to
127.0.0.1. TCP healthchecks establish startup order; dependency-aware readiness
is provided separately by Talia's application endpoints. These are local teaching/demo
containers, using the Flask development server with debug disabled.

Bootstrap an administrator interactively, without putting a password in Git:

```text
docker compose exec users python -m part2.bootstrap_admin --full-name "Demo Administrator" --username admin --email admin@example.test --department Security
```

Run the original and new tests together with `python -m pytest -q`. The original
integration test starts all nine real applications over local HTTP and therefore
needs permission to use local sockets in restricted execution environments.
Run `python scripts/check_sprint1_baseline.py` before commits and delivery.

## Repeatable profiling

```text
python scripts/profile_service.py assets --records 5000 --repeats 5 --trials 15 --output target/profiles/assets-before
```

Repeat with a new output directory after optimization and with each service name.
Never overwrite the before measurements. Run comparisons sequentially, with the
same record/request/trial counts and workload script. The tool seeds a disposable
database, starts real identity/logging dependencies in separate processes, obtains
a token through real password login, and profiles the target's actual Flask route.
It records cProfile, line_profiler and memory_profiler outputs plus source hashes.
The memory measurement covers the foreground target/harness process and excludes
dependency child processes. Dependency network time remains part of request time.
This is a controlled local workload, not a production load test.
