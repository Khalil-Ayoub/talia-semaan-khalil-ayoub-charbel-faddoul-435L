from pathlib import Path
import sys
from pybuilder.core import Author, init, task, use_plugin

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from common.service_build import target_for, compile_service, test_service, package_service

use_plugin("python.core")
name = "talia-semaan-notifications"
version = "2.0.0"
authors = [Author("Talia Semaan")]
description = "Sprint II build for the existing notifications service"
default_task = "package"

@init
def initialize(project):
    project.set_property("dir_target", target_for("notifications", Path(__file__).parent).as_posix())
    project.depends_on("Flask", ">=3.0,<4")
    project.depends_on("requests", ">=2.31,<3")
    project.build_depends_on("pytest", "==9.2.0")

@task("compile_sources")
def compile_existing_source():
    compile_service("part2")

@task("run_unit_tests")
def run_pytest(project):
    test_service("part2", "notifications", Path(project.expand_path("$dir_target")))

@task("package")
def archive_service(project):
    package_service("part2", "notifications", "Talia Semaan", Path(project.expand_path("$dir_target")))
