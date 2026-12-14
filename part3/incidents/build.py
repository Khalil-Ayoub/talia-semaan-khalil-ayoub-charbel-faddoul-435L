from pathlib import Path
import sys
from pybuilder.core import Author, init, task, use_plugin

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from common.service_build import target_for, compile_service, test_service, package_service

use_plugin("python.core")
name = "charbel-faddoul-incidents"
version = "2.0.0"
authors = [Author("Charbel Faddoul")]
description = "Sprint II build for the existing incidents service"
default_task = "package"

# Configure the PyBuilder target directory and the Flask/requests dependencies for the incidents service.
@init
def initialize(project):
    project.set_property("dir_target", target_for("incidents", Path(__file__).parent).as_posix())
    project.depends_on("Flask", ">=3.0,<4")
    project.depends_on("requests", ">=2.31,<3")
    project.build_depends_on("pytest", "==9.2.0")

# Compile-check the existing part3 source files before packaging.
@task("compile_sources")
def compile_existing_source():
    compile_service("part3")

# Run the incidents service pytest cases and write the results to the build target.
@task("run_unit_tests")
def run_pytest(project):
    test_service("part3", "incidents", Path(project.expand_path("$dir_target")))

# Package the incidents service together with the shared runtime into a build archive.
@task("package")
def archive_service(project):
    package_service("part3", "incidents", "Charbel Faddoul", Path(project.expand_path("$dir_target")))
