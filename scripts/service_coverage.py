"""Run one service's controlled tests and save real coverage/JUnit artifacts."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from common.runtime import SERVICE_PARTS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('service', choices=SERVICE_PARTS)
    args = parser.parse_args()
    service = args.service
    part = SERVICE_PARTS[service]
    from common.service_build import target_for
    target = target_for(service, ROOT/part/service)/'coverage'
    target.mkdir(parents=True, exist_ok=True)
    files = [ROOT/'tests'/part/('test_'+service+'.py'), ROOT/'tests'/part/'test_service_errors.py']
    enhancements = ROOT/'tests'/part/'test_enhancements.py'
    if enhancements.exists():
        files.append(enhancements)
    modules = {'part1':['part1.app','part1.enhancements','common.runtime'],
               'part2':['part2.'+service,'part2.core','part2.app','part2.health','common.runtime'],
               'part3':['part3.'+service,'part3.support','part3.app','common.runtime']}[part]
    if service == 'reports':
        modules += ['part3.circuit','part3.analytics']
    environment = os.environ.copy()
    environment['COVERAGE_FILE'] = str(target/'.coverage')
    command = [sys.executable,'-m','pytest',*[str(p) for p in files],'-k',service,'-q',
               *['--cov='+module for module in modules], '--cov-report=term-missing',
               '--cov-report=json:'+str(target/'coverage.json'),
               '--cov-report=html:'+str(target/'html'), '--junitxml='+str(target/'pytest.xml')]
    result = subprocess.run(command, cwd=ROOT, env=environment)
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
