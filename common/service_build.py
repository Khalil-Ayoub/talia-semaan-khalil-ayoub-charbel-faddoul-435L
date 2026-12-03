"""Reusable build steps operating on existing service source, never copied trees."""
import compileall
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]


def target_for(service, service_directory):
    configured = os.environ.get('BUILD_OUTPUT_ROOT')
    target = (Path(configured).resolve() / service if configured
              else Path(service_directory).resolve() / 'target')
    # PyBuilder's clean task may delete this directory; never permit a source root.
    if configured and target.is_relative_to(ROOT):
        raise ValueError('BUILD_OUTPUT_ROOT must be outside the source checkout')
    if target == ROOT or ROOT.is_relative_to(target) or target.name not in (service, 'target'):
        raise ValueError('Build output must be a dedicated service directory')
    target.mkdir(parents=True, exist_ok=True)
    return target


def compile_service(part):
    for directory in ('common', part):
        if not compileall.compile_dir(ROOT / directory, quiet=1):
            raise RuntimeError('Python compilation failed')


def test_service(part, service, target):
    # Select this service's cases while reusing its error and enhancement suites.
    extra = ROOT / 'tests' / part / 'test_enhancements.py'
    subprocess.run([sys.executable, '-m', 'pytest',
                    str(ROOT / 'tests' / part / ('test_' + service + '.py')),
                    str(ROOT / 'tests' / part / 'test_service_errors.py'),
                    *([str(extra)] if extra.exists() else []),
                    '-k', service, '-q', '--junitxml=' + str(target / 'reports' / 'pytest.xml')],
                   cwd=ROOT, check=True)


def package_service(part, service, owner, target):
    # Package the existing part and shared runtime, excluding generated build files.
    archive = target / (service + '-sprint2.tar.gz')
    metadata = json.dumps({'service': service, 'owner': owner, 'part': part,
                           'run': 'python -m common.serve ' + service}, indent=2).encode()
    with tarfile.open(archive, 'w:gz') as output:
        for relative in ('common', part, 'requirements.txt', 'team_config.json'):
            source = ROOT / relative
            files = source.rglob('*') if source.is_dir() else [source]
            for file in files:
                if (file.is_file() and '__pycache__' not in file.parts
                        and 'target' not in file.relative_to(ROOT).parts
                        and file.suffix not in ('.pyc', '.gz')
                        and file.name not in ('build.py', 'Makefile', 'Dockerfile')):
                    output.add(file, arcname=file.relative_to(ROOT).as_posix())
        info = tarfile.TarInfo('service.json');info.size = len(metadata)
        output.addfile(info, io.BytesIO(metadata))
    print('Packaged:', archive)
