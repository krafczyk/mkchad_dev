"""Focused schema-2 deployment contract and CLI tests."""

import copy
import fcntl
import hashlib
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import jsonschema


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_deployer():
    """Load the release-owned deployer directly from the parent checkout."""
    spec = importlib.util.spec_from_file_location("mkchad_deploy", ROOT / "deploy/mkchad_deploy.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class DeploymentContractTests(unittest.TestCase):
    """Prove schema-2 is the only accepted release authority."""

    def setUp(self):
        self.deploy = load_deployer()
        self.release = json.loads((ROOT / "deploy" / "release.json").read_text(encoding="utf-8"))
        self.enterContext(mock.patch.dict(os.environ, {"CONTAINER_TOOLS_C_COMPILER": ""}, clear=False))

    def test_checked_in_manifest_is_schema_2_and_explicit(self):
        self.assertEqual(self.deploy.validate_release_v2_document(self.release), self.release)
        self.assertEqual({component["name"] for component in self.release["components"]}, set(self.deploy.COMPONENTS))
        self.assertNotIn("config_files", {component["name"] for component in self.release["components"]})
        for component in self.release["components"]:
            self.assertIn("repository", component)
            self.assertIn("commit", component)

    def test_v2_overlay_is_configuration_owned_and_keeps_the_tested_base_image(self):
        """Represent the tested writable-prefix runtime without relabelling its SIF."""
        component = next(item for item in self.release["components"] if item["name"] == "opencode")
        self.assertEqual(component["disposition"], "configuration-owned")
        runtime = json.loads((ROOT / "deploy" / "opencode-runtime.json").read_text(encoding="utf-8"))
        self.assertEqual(component["commit"], runtime["opencode"]["source_commit"])
        controls = next(item for item in self.release["components"] if item["name"] == "opencode-project-reload")
        self.assertEqual(controls["commit"], runtime["controls"]["source_commit"])
        self.assertEqual(runtime["opencode"]["url"],
                         f"https://github.com/krafczyk/opencode/releases/download/v{runtime['version']}/opencode-ai-{runtime['version']}-linux-x64.tgz")
        self.assertEqual(self.release["artifacts"]["nvim-image"], [{
            "architecture": "x86_64", "sha256": "0443a4be2062ffaf281930edbc6c767a5d01c94094052ee4f3ea56a93407e4a3",
            "source_revision": "6fcffc71925143efc3875fea446b325d67c1426e",
            "source_filename_class": "raw-nvim-container",
        }])
        self.assertEqual(self.deploy.validate_release_v2_document(self.release), self.release)

    def test_embedded_v1_disposition_remains_accepted(self):
        """Keep the prior embedded-runtime contract usable for retained releases."""
        legacy = copy.deepcopy(self.release)
        component = next(item for item in legacy["components"] if item["name"] == "opencode")
        component["disposition"] = "embedded"
        legacy["artifacts"]["nvim-image"][0].pop("source_revision")
        self.assertEqual(self.deploy.validate_release_v2_document(legacy), legacy)

    def test_image_actions_keep_the_image_build_revision_independent_of_launchers(self):
        """Avoid renaming an existing SIF as though newer launcher source built it."""
        with tempfile.TemporaryDirectory(prefix="image-revision-", dir="/tmp/mkchad-v1") as directory:
            root = pathlib.Path(directory)
            script = root / "action.py"
            script.write_text("#!/usr/bin/env python3\nimport json,pathlib,sys\npathlib.Path(__file__).with_suffix('.json').write_text(json.dumps(sys.argv[1:]))\n")
            script.chmod(0o700)
            component = {"name": "msk_containers", "commit": "c" * 40}
            action = {"id": "image-install", "path": script.name, "args": [{"token": "component_revision"}]}
            self.deploy._run_action(action, component, root / "image.sif", root, root, image_revision="6" * 40)
            self.assertEqual(json.loads(script.with_suffix('.json').read_text()), ["6" * 40])
            action["id"] = "host-tools-install"
            self.deploy._run_action(action, component, root / "image.sif", root, root, image_revision="6" * 40)
            self.assertEqual(json.loads(script.with_suffix('.json').read_text()), ["c" * 40])

    def test_deployment_lock_parent_is_private_for_new_and_existing_state(self):
        """Create or tighten the current-user-owned lifecycle interlock parent."""
        with tempfile.TemporaryDirectory(prefix="deployment-lock-", dir="/tmp/mkchad-v1") as temporary:
            root = pathlib.Path(temporary)
            for existing in (False, True):
                with self.subTest(existing=existing):
                    parent = root / ("existing" if existing else "new") / "mkchad"
                    if existing:
                        parent.mkdir(parents=True, mode=0o755)
                        parent.chmod(0o755)
                    with self.deploy._lock(parent / "deployment.lock"):
                        status = parent.stat()
                        self.assertEqual(status.st_uid, os.geteuid())
                        self.assertEqual(status.st_mode & 0o777, 0o700)

    def test_checked_in_manifest_deploys_the_pinned_opencode_db_launcher(self):
        """Keep the managed database utility distinct from configuration handoff."""
        component = next(component for component in self.release["components"] if component["name"] == "opencode-db")
        self.assertEqual(component["disposition"], "deployed")
        self.assertEqual(component["repository"], "git@github.com:krafczyk/opencode-db.git")
        self.assertEqual(component["commit"], "48fe2862579b95ec4eaabaa3333658bfaec69ac7")
        self.assertEqual(component["destination"], {"root": "xdg_data_home", "path": "mkchad/components/opencode-db"})
        self.assertEqual(
            component["actions"],
            [
                {"id": "opencode-db-preflight", "phase": "preflight", "path": "bin/install_opencode_db.sh", "args": ["--check", "--recovery-dir", {"token": "recovery_dir"}]},
                {"id": "opencode-db-install", "phase": "apply", "path": "bin/install_opencode_db.sh", "args": ["--recovery-dir", {"token": "recovery_dir"}]},
                {"id": "opencode-db-verify", "phase": "verify", "path": "bin/install_opencode_db.sh", "args": ["--check"]},
            ],
        )

    def test_checked_in_manifest_has_only_image_artifacts(self):
        """Keep host source selection in components rather than package artifacts."""
        self.assertEqual(set(self.release["artifacts"]), {"nvim-image"})
        container_tools = next(
            component for component in self.release["components"]
            if component["name"] == "container_tools"
        )
        self.assertEqual(container_tools["actions"], [])

    def test_generated_package_scripts_are_not_launcher_sources(self):
        """Keep compatibility scripts out of the launcher installer source set."""
        sources = {path.name for path in self.deploy._installer_sources(ROOT / "msk_containers")}
        self.assertNotIn("ct_args.sh", sources)
        self.assertNotIn("ct_exec.sh", sources)
        self.assertIn("nvim", sources)

    def test_release_host_install_uses_cmake_and_compiled_identity(self):
        """Build the release-pinned source through the normal static CMake path."""
        source_commit = "a" * 40
        architecture = "x86_64"
        identity = json.dumps({
            "product_version": "1.0.0-dev",
            "source_commit": source_commit,
            "architecture": architecture,
            "mount_plan_grammar": "ct-mount-plan-v1",
        })
        commands = []

        def capture(command, **_kwargs):
            commands.append(command)
            output = identity if command[-2:] == ["--version", "--json"] else ""
            return subprocess.CompletedProcess(command, 0, stdout=output, stderr="")

        with tempfile.TemporaryDirectory(prefix="release-host-install-", dir="/tmp/mkchad-v1") as temporary, mock.patch.object(
            self.deploy, "_native_architecture", return_value=architecture
        ), mock.patch.object(
            self.deploy.shutil, "which", return_value="/usr/bin/tool"
        ), mock.patch.object(self.deploy, "_capture", side_effect=capture), mock.patch.object(
            self.deploy, "_roots", return_value={"home": pathlib.Path(temporary) / "home"}
        ):
            self.deploy._install_host_tools(pathlib.Path(temporary) / "source", source_commit, pathlib.Path(temporary))

        compiler = "musl-gcc"
        self.assertEqual(commands[0], [compiler, "-fno-link-libatomic", "-x", "c", "-c", "/dev/null", "-o", "/dev/null"])
        self.assertIn("-DCONTAINER_TOOLS_STATIC=ON", commands[1])
        self.assertIn("-DCMAKE_C_FLAGS=-fno-link-libatomic", commands[1])
        self.assertIn(f"-DCMAKE_C_COMPILER={compiler}", commands[1])
        self.assertEqual(commands[2][0:2], ["cmake", "--build"])
        self.assertEqual(commands[3][0:2], ["cmake", "--install"])
        self.assertEqual(commands[4][-2:], ["--version", "--json"])

    def test_release_host_install_omits_unsupported_libatomic_opt_out(self):
        """Keep GCC 15 musl builds working when the GCC 16 option is absent."""
        with mock.patch.object(self.deploy.shutil, "which", return_value="/usr/bin/tool"), mock.patch.object(
            self.deploy,
            "_capture",
            return_value=subprocess.CompletedProcess([], 1, stdout="", stderr="unsupported"),
        ):
            _architecture, commands = self.deploy._container_tools_build_commands(
                pathlib.Path("/source"), pathlib.Path("/build"), pathlib.Path("/prefix")
            )
        self.assertNotIn("-DCMAKE_C_FLAGS=-fno-link-libatomic", commands[0])

    def test_container_tools_compiler_override_uses_the_exact_absolute_path(self):
        """Use an explicit compiler path unchanged for probing and CMake."""
        with tempfile.TemporaryDirectory(prefix="compiler-override-", dir="/tmp/mkchad-v1") as temporary:
            compiler = pathlib.Path(temporary) / "static-cc"
            compiler.write_text("#!/bin/sh\nexit 0\n", encoding="ascii")
            compiler.chmod(0o755)
            probes = []

            def capture(command, **_kwargs):
                probes.append(command)
                return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

            with mock.patch.dict(os.environ, {"CONTAINER_TOOLS_C_COMPILER": str(compiler)}), mock.patch.object(
                self.deploy.shutil, "which", side_effect=lambda command: "/usr/bin/cmake" if command == "cmake" else None
            ), mock.patch.object(self.deploy, "_capture", side_effect=capture), mock.patch.object(
                self.deploy, "_elf_is_static_executable", return_value=True
            ):
                _architecture, commands = self.deploy._container_tools_build_commands(
                    pathlib.Path("/source"), pathlib.Path(temporary) / "build", pathlib.Path("/prefix")
                )

        self.assertEqual(probes[0][0], str(compiler))
        self.assertEqual(probes[1][0], str(compiler))
        self.assertEqual(probes[2][0], probes[1][-1])
        self.assertIn(f"-DCMAKE_C_COMPILER={compiler}", commands[0])

    def test_container_tools_compiler_override_must_produce_an_executable(self):
        """Reject an executable command that reports success without compiling."""
        with tempfile.TemporaryDirectory(prefix="compiler-override-", dir="/tmp/mkchad-v1") as temporary, mock.patch.dict(
            os.environ, {"CONTAINER_TOOLS_C_COMPILER": "/bin/true"}
        ), mock.patch.object(
            self.deploy.shutil, "which", side_effect=lambda command: "/usr/bin/cmake" if command == "cmake" else None
        ):
            with self.assertRaises(self.deploy.DeploymentError) as raised:
                self.deploy._container_tools_build_commands(
                    pathlib.Path("/source"), pathlib.Path(temporary) / "build", pathlib.Path("/prefix")
                )

        self.assertEqual(raised.exception.category, "compiler-override")

    def test_container_tools_compiler_override_rejects_invalid_paths_before_probing(self):
        """Reject malformed, unavailable, and non-executable compiler overrides."""
        with tempfile.TemporaryDirectory(prefix="compiler-override-", dir="/tmp/mkchad-v1") as temporary:
            root = pathlib.Path(temporary)
            unavailable = root / "missing-cc"
            non_executable = root / "non-executable-cc"
            non_executable.write_text("#!/bin/sh\nexit 0\n", encoding="ascii")
            for compiler in ("relative-cc", str(unavailable), str(non_executable), str(root)):
                with self.subTest(compiler=compiler), mock.patch.dict(
                    os.environ, {"CONTAINER_TOOLS_C_COMPILER": compiler}
                ), mock.patch.object(self.deploy, "_capture") as capture:
                    with self.assertRaises(self.deploy.DeploymentError) as raised:
                        self.deploy._container_tools_build_commands(
                            pathlib.Path("/source"), pathlib.Path("/build"), pathlib.Path("/prefix")
                        )

                    self.assertEqual(raised.exception.category, "compiler-override")
                    capture.assert_not_called()

    def test_empty_container_tools_compiler_override_uses_automatic_selection(self):
        """Treat an empty override like the default compiler-selection path."""
        probes = []

        def capture(command, **_kwargs):
            probes.append(command)
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

        available = {"cmake": "/usr/bin/cmake", "musl-gcc": "/usr/bin/musl-gcc"}
        with mock.patch.dict(os.environ, {"CONTAINER_TOOLS_C_COMPILER": ""}), mock.patch.object(
            self.deploy, "_native_architecture", return_value="x86_64"
        ), mock.patch.object(self.deploy.shutil, "which", side_effect=available.get), mock.patch.object(
            self.deploy, "_capture", side_effect=capture
        ):
            _architecture, commands = self.deploy._container_tools_build_commands(
                pathlib.Path("/source"), pathlib.Path("/build"), pathlib.Path("/prefix")
            )

        self.assertEqual(probes[0][0], "musl-gcc")
        self.assertIn("-DCMAKE_C_COMPILER=musl-gcc", commands[0])

    def test_container_tools_compiler_override_requires_static_linking(self):
        """Reject an executable override that cannot build the required static binary."""
        with tempfile.TemporaryDirectory(prefix="compiler-override-", dir="/tmp/mkchad-v1") as temporary:
            compiler = pathlib.Path(temporary) / "dynamic-cc"
            compiler.write_text("#!/bin/sh\nexit 0\n", encoding="ascii")
            compiler.chmod(0o755)
            responses = [
                subprocess.CompletedProcess([], 0, stdout="", stderr=""),
                subprocess.CompletedProcess([], 1, stdout="", stderr="static libc unavailable"),
            ]
            with mock.patch.dict(os.environ, {"CONTAINER_TOOLS_C_COMPILER": str(compiler)}), mock.patch.object(
                self.deploy.shutil, "which", side_effect=lambda command: "/usr/bin/cmake" if command == "cmake" else None
            ), mock.patch.object(self.deploy, "_capture", side_effect=responses):
                with self.assertRaises(self.deploy.DeploymentError) as raised:
                    self.deploy._container_tools_build_commands(
                        pathlib.Path("/source"), pathlib.Path(temporary) / "build", pathlib.Path("/prefix")
                    )

        self.assertEqual(raised.exception.category, "compiler-override")

    def test_x86_and_arm_host_install_fall_back_to_gcc_with_static_libc(self):
        """Allow HPC hosts without musl to build a verified static executable."""
        for architecture in ("x86_64", "aarch64"):
            with self.subTest(architecture=architecture):
                probes = []

                def capture(command, **_kwargs):
                    probes.append(command)
                    return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

                available = {"cmake": "/usr/bin/cmake", "gcc": "/opt/gcc/bin/gcc"}
                with mock.patch.object(self.deploy, "_native_architecture", return_value=architecture), mock.patch.object(
                    self.deploy.shutil, "which", side_effect=available.get
                ), mock.patch.object(self.deploy, "_capture", side_effect=capture):
                    _architecture, commands = self.deploy._container_tools_build_commands(
                        pathlib.Path("/source"), pathlib.Path("/build"), pathlib.Path("/prefix")
                    )

                self.assertEqual(probes[0][0], "gcc")
                self.assertEqual(probes[1][0:3], ["gcc", "-fno-link-libatomic", "-static"])
                self.assertIn("-Wl,--defsym=main=0", probes[1])
                self.assertIn("-DCMAKE_C_COMPILER=gcc", commands[0])
                self.assertIn("-DCONTAINER_TOOLS_STATIC=ON", commands[0])

    def test_ppc64le_host_install_uses_verified_static_gcc(self):
        """Keep PPC64LE on GCC while applying the same static-link preflight."""
        probes = []

        def capture(command, **_kwargs):
            probes.append(command)
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

        with mock.patch.object(self.deploy, "_native_architecture", return_value="ppc64le"), mock.patch.object(
            self.deploy.shutil, "which", return_value="/usr/bin/tool"
        ), mock.patch.object(self.deploy, "_capture", side_effect=capture):
            _architecture, commands = self.deploy._container_tools_build_commands(
                pathlib.Path("/source"), pathlib.Path("/build"), pathlib.Path("/prefix")
            )

        self.assertEqual(probes[0][0], "gcc")
        self.assertIn("-static", probes[1])
        self.assertIn("-DCMAKE_C_COMPILER=gcc", commands[0])

    def test_gcc_fallback_requires_static_libc(self):
        """Fail before CMake when GCC cannot link against a static libc."""
        available = {"cmake": "/usr/bin/cmake", "gcc": "/usr/bin/gcc"}
        responses = [
            subprocess.CompletedProcess([], 0, stdout="", stderr=""),
            subprocess.CompletedProcess([], 1, stdout="", stderr="missing libc.a"),
        ]
        with mock.patch.object(self.deploy, "_native_architecture", return_value="x86_64"), mock.patch.object(
            self.deploy.shutil, "which", side_effect=available.get
        ), mock.patch.object(self.deploy, "_capture", side_effect=responses):
            with self.assertRaises(self.deploy.DeploymentError) as raised:
                self.deploy._container_tools_build_commands(
                    pathlib.Path("/source"), pathlib.Path("/build"), pathlib.Path("/prefix")
                )

        self.assertEqual(raised.exception.category, "static-toolchain")
        self.assertIn("static libc", raised.exception.action)
        self.assertIn("gcc", raised.exception.action)

    def test_host_install_names_missing_build_tools(self):
        """Identify unavailable build commands instead of reporting a generic tool."""
        with mock.patch.object(self.deploy.shutil, "which", return_value=None):
            with self.assertRaises(self.deploy.DeploymentError) as raised:
                self.deploy._container_tools_build_commands(
                    pathlib.Path("/source"), pathlib.Path("/build"), pathlib.Path("/prefix")
                )

        self.assertEqual(raised.exception.category, "missing-tool")
        self.assertIn("cmake", raised.exception.action)

        available = {"cmake": "/usr/bin/cmake"}
        with mock.patch.object(self.deploy, "_native_architecture", return_value="x86_64"), mock.patch.object(
            self.deploy.shutil, "which", side_effect=available.get
        ):
            with self.assertRaises(self.deploy.DeploymentError) as raised:
                self.deploy._container_tools_build_commands(
                    pathlib.Path("/source"), pathlib.Path("/build"), pathlib.Path("/prefix")
                )

        self.assertEqual(raised.exception.category, "missing-tool")
        self.assertIn("gcc", raised.exception.action)

    def test_release_host_install_reports_the_failed_cmake_phase_and_status(self):
        responses = [
            subprocess.CompletedProcess([], 0, stdout="", stderr=""),
            subprocess.CompletedProcess([], 78, stdout="", stderr="failed"),
        ]
        with tempfile.TemporaryDirectory(prefix="release-host-install-", dir="/tmp/mkchad-v1") as temporary, mock.patch.object(
            self.deploy.shutil, "which", return_value="/usr/bin/tool"
        ), mock.patch.object(self.deploy, "_capture", side_effect=responses), mock.patch.object(
            self.deploy, "_roots", return_value={"home": pathlib.Path(temporary) / "home"}
        ):
            with self.assertRaises(self.deploy.DeploymentError) as raised:
                self.deploy._install_host_tools(pathlib.Path(temporary) / "source", "a" * 40, pathlib.Path(temporary))

        self.assertEqual(raised.exception.category, "cmake-configure")
        self.assertIn("status 78", raised.exception.action)

    def test_image_artifacts_and_action_order_fail_closed(self):
        """Reject forged image metadata and deployment actions before staging."""
        mutations = (
            lambda value: value["artifacts"].__setitem__("container-tools-package", []),
            lambda value: value["artifacts"]["nvim-image"].append(copy.deepcopy(value["artifacts"]["nvim-image"][0])),
            lambda value: value["components"][2].__setitem__("name", "host-bridge"),
            lambda value: next(component for component in value["components"] if component["name"] == "msk_containers").__setitem__("actions", list(reversed(next(component for component in value["components"] if component["name"] == "msk_containers")["actions"]))),
            lambda value: next(component for component in value["components"] if component["name"] == "container_tools")["actions"].append({"id": "package-install", "phase": "apply", "path": "scripts/install-package.sh", "args": []}),
        )
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                malformed = copy.deepcopy(self.release)
                mutate(malformed)
                with self.assertRaises(self.deploy.DeploymentError):
                    self.deploy.validate_release_v2_document(malformed)

    def test_json_schemas_close_eight_components_and_preserve_three_component_handoff(self):
        """Keep schema-2 results aligned with the active component set."""
        release_schema = json.loads((ROOT / "deploy/release-v2.schema.json").read_text(encoding="utf-8"))
        result_schema = json.loads((ROOT / "deploy/result-v2.schema.json").read_text(encoding="utf-8"))
        self.assertEqual((release_schema["properties"]["components"]["minItems"], release_schema["properties"]["components"]["maxItems"]), (8, 8))
        self.assertEqual(set(release_schema["properties"]["artifacts"]["properties"]), {"nvim-image"})
        self.assertEqual((result_schema["properties"]["components"]["minItems"], result_schema["properties"]["components"]["maxItems"]), (8, 8))
        self.assertNotIn("packages", result_schema["properties"])

    def test_release_schema_enforces_unique_image_architectures(self):
        """Keep schema-only release consumers aligned with image validation."""
        schema = json.loads((ROOT / "deploy/release-v2.schema.json").read_text(encoding="utf-8"))
        validator = jsonschema.Draft202012Validator(schema)
        self.assertEqual(list(validator.iter_errors(self.release)), [])
        mutations = (
            lambda value: value["artifacts"]["nvim-image"].clear(),
            lambda value: value["artifacts"].__setitem__("container-tools-package", []),
            lambda value: value["artifacts"]["nvim-image"][0].__setitem__("sha256", "bad"),
            lambda value: value["artifacts"]["nvim-image"][0].__setitem__("source_revision", "bad"),
            lambda value: value["artifacts"]["nvim-image"][0].__setitem__("source_revision", 42),
        )
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                malformed = copy.deepcopy(self.release)
                mutate(malformed)
                self.assertTrue(list(validator.iter_errors(malformed)))

    def test_schema_1_and_unknown_fields_are_rejected(self):
        schema_1 = copy.deepcopy(self.release)
        schema_1["schema"] = 1
        with self.assertRaisesRegex(self.deploy.DeploymentError, "schema"):
            self.deploy.validate_release_v2_document(schema_1)
        unknown = copy.deepcopy(self.release)
        unknown["components"][0]["authority"] = "legacy"
        with self.assertRaisesRegex(self.deploy.DeploymentError, "unknown"):
            self.deploy.validate_release_v2_document(unknown)

    def test_manifest_pins_do_not_depend_on_gitlinks(self):
        different_pin = copy.deepcopy(self.release)
        different_pin["components"][0]["commit"] = "f" * 40
        self.assertEqual(self.deploy.validate_release_v2_document(different_pin), different_pin)

    def test_only_internal_handoff_is_parsed(self):
        handoff = ["deploy", "--release", "v2", "--image", "/tmp/image.sif", "--replace-partial", "--log-path", "/tmp/run.log", "--result-path", "/tmp/result.json", "--run-id", "123e4567-e89b-12d3-a456-426614174000"]
        with mock.patch.object(self.deploy, "execute_deployment", return_value=0) as execute:
            self.assertEqual(self.deploy.main(handoff), 0)
        self.assertEqual(execute.call_args.kwargs["release_tag"], "v2")
        self.assertTrue(execute.call_args.kwargs["replace_partial"])
        for old in ("validate-release", "recover", "supervise", "deploy --verified-release x"):
            with self.subTest(old=old), self.assertRaises(SystemExit):
                self.deploy.main(old.split())

    def test_terminal_result_validation_is_closed(self):
        result = {
            "schema": 2,
            "run_id": "123e4567-e89b-12d3-a456-426614174000",
            "release": "v2",
            "started_at": "2026-08-02T00:00:00Z",
            "completed_at": "2026-08-02T00:00:01Z",
            "outcome": "succeeded",
            "phase": "verify",
            "components": [
                {
                    "name": component["name"],
                    "disposition": component["disposition"],
                    "requested_commit": component["commit"],
                    "observed_commit": component["commit"] if component["disposition"] == "deployed" else None,
                }
                for component in self.release["components"]
            ],
            "artifact": {"architecture": "x86_64", "expected_sha256": "a" * 64, "observed_sha256": "a" * 64},
            "actions": [],
            "configuration_handoff": {
                "state": "configuration-pending",
                "contract_version": 1,
                "guidance": self.release["configuration"]["guidance"],
                "components": [
                    {"name": component["name"], "repository": component["repository"], "commit": component["commit"]}
                    for component in self.release["components"]
                    if component["disposition"] == "configuration-owned"
                ],
            },
            "failed_step": None,
            "diagnostic": "deployment complete",
            "log_path": "/tmp/mkchad-v1/result.log",
        }
        self.assertEqual(self.deploy.validate_result_v2_document(result), result)
        result_schema = json.loads((ROOT / "deploy/result-v2.schema.json").read_text(encoding="utf-8"))
        result_validator = jsonschema.Draft202012Validator(result_schema)
        self.assertEqual(list(result_validator.iter_errors(result)), [])
        for mutate in (
            lambda value: value["artifact"].__setitem__("environment", {}),
            lambda value: value["components"][0].__setitem__("requested_commit", "bad"),
            lambda value: value["configuration_handoff"]["components"].pop(),
        ):
            malformed = copy.deepcopy(result)
            mutate(malformed)
            with self.assertRaises(self.deploy.DeploymentError):
                self.deploy.validate_result_v2_document(malformed)

    def test_deployment_diagnostic_redacts_exception_text_without_commands_or_environment(self):
        error = self.deploy.DeploymentError("command failed: API_TOKEN=DO-NOT-PUBLISH /private/command")

        diagnostic = self.deploy._deployment_diagnostic("msk_containers:image-install", error, pathlib.Path("/tmp/mkchad-v1/run.log"))

        self.assertEqual(
            diagnostic,
            "msk_containers:image-install: command-failure: repair the failed deployment prerequisite and rerun; "
            "inspect log: /tmp/mkchad-v1/run.log",
        )
        self.assertNotIn("DO-NOT-PUBLISH", diagnostic)
        self.assertNotIn("/private/command", diagnostic)

    def test_deployment_diagnostic_preserves_log_suffix_when_safe_detail_is_large(self):
        error = self.deploy.DeploymentError(
            "partial target",
            category="lifecycle-prerequisite",
            action="confirm inactivity and retry",
            safe_detail="x" * 5000,
        )

        diagnostic = self.deploy._deployment_diagnostic(
            "preflight", error, pathlib.Path("/tmp/mkchad-v1/retained.log")
        )

        self.assertEqual(len(diagnostic), 4096)
        self.assertTrue(diagnostic.endswith("; inspect log: /tmp/mkchad-v1/retained.log"))


class DeploymentExecutionTests(unittest.TestCase):
    """Exercise the real schema-2 flow against isolated local fixture repositories."""

    def setUp(self):
        self.deploy = load_deployer()
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="simplified-deploy-", dir="/tmp/mkchad-v1"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.home = self.root / "home"
        self.config = self.root / "config"
        self.data = self.root / "data"
        self.state = self.root / "state"
        self.runtime = self.root / "runtime"
        self.bin = self.root / "bin"
        for path in (self.home, self.config, self.data, self.state, self.runtime, self.bin):
            path.mkdir(mode=0o700)
        self.environment = mock.patch.dict(os.environ, {
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.config),
            "XDG_DATA_HOME": str(self.data),
            "XDG_STATE_HOME": str(self.state),
            "XDG_RUNTIME_DIR": str(self.runtime),
            "NVIM_CONTAINER_DIR": str(self.home / "containers"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": str(self.home / ".gitconfig"),
            "TMPDIR": str(self.root),
            "PATH": str(self.bin) + os.pathsep + os.environ["PATH"],
        })
        self.environment.start()
        self.addCleanup(self.environment.stop)
        previous_tempdir = tempfile.tempdir
        tempfile.tempdir = str(self.root)
        self.addCleanup(setattr, tempfile, "tempdir", previous_tempdir)
        runtime = self.bin / "apptainer"
        runtime.write_text("#!/bin/sh\nset -eu\n[ \"$1\" = exec ] || exit 2\n[ \"$3\" = uname ] && [ \"$4\" = -m ] || exit 2\nprintf '%s\\n' \"${FAKE_IMAGE_ARCH:-x86_64}\"\n", encoding="ascii")
        runtime.chmod(0o755)
        self.commits = self._sources()
        (self.home / ".gitconfig").write_text(
            f'[url "file://{self.root}/sources/"]\n\tinsteadOf = git@github.com:krafczyk/\n',
            encoding="ascii",
        )
        self.repo = self.root / "release"
        (self.repo / "deploy").mkdir(parents=True)
        self.manifest = json.loads((ROOT / "deploy" / "release.json").read_text(encoding="utf-8"))
        for component in self.manifest["components"]:
            if component["name"] in self.commits:
                component["commit"] = self.commits[component["name"]]
        self.image = self.root / "image.sif"
        self.image.write_bytes(b"fixture image\n")
        self.manifest["artifacts"]["nvim-image"][0]["sha256"] = hashlib.sha256(self.image.read_bytes()).hexdigest()
        self._write_manifest()

    def _repo(self, name, files, executable=()):
        repository = self.root / "sources" / name
        repository.mkdir(parents=True)
        for relative, contents in files.items():
            path = repository / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(contents, encoding="ascii")
            if relative in executable:
                path.chmod(0o755)
        subprocess.run(["git", "init", "-q", str(repository)], check=True)
        subprocess.run(["git", "-C", str(repository), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repository), "-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", name], check=True)
        return subprocess.check_output(["git", "-C", str(repository), "rev-parse", "HEAD"], text=True).strip()

    def _sources(self):
        tools = self._repo("container_tools", {"tool.sh": "#!/bin/sh\nexit 0\n"}, {"tool.sh"})
        msk = self._repo(
            "msk_containers",
            {
                "bin/install_nvim.sh": "#!/bin/sh\nset -eu\nif [ \"${1:-}\" = --check ]; then\n  { [ \"$#\" -eq 1 ] || { [ \"$#\" -eq 3 ] && [ \"$2\" = --recovery-dir ] && [ -d \"$3\" ]; }; } || exit 2\n  exit \"${HOST_PREFLIGHT_STATUS:-0}\"\nfi\n[ \"$#\" -eq 2 ] && [ \"$1\" = --recovery-dir ] && [ -d \"$2\" ] || exit 2\nmkdir -p \"$HOME/.local/bin\"\ncp container_tools/*.sh nvim/bin/* \"$HOME/.local/bin/\"\nchmod 755 \"$HOME/.local/bin\"/*\n",
                "nvim/bin/nvim": "#!/bin/sh\nexit 0\n",
                "nvim/bin/nvim_library.sh": "#!/bin/sh\nreturn 0\n",
                "nvim/bin/nvim_clear_npm_global": "#!/bin/sh\nexit 0\n",
                "nvim/bin/mkchad-opencode-server": "#!/bin/sh\nprintf '{\"schema\":1,\"ok\":true,\"command\":\"status\",\"status\":\"%s\"}\\n' \"${LIFECYCLE_STATUS:-inactive}\"\n",
                "nvim/bin/install_nvim_container": "#!/bin/sh\nset -eu\ndry_run=0\nif [ \"${1:-}\" = --dry-run ]; then dry_run=1; shift; fi\n[ \"$#\" -eq 3 ] || exit 2\n[ \"$dry_run\" -eq 0 ] || exit \"${IMAGE_PREFLIGHT_STATUS:-0}\"\n[ \"${IMAGE_INSTALL_STATUS:-0}\" = 0 ] || exit \"$IMAGE_INSTALL_STATUS\"\nmkdir -p \"$NVIM_CONTAINER_DIR\"\ncp \"$3\" \"$NVIM_CONTAINER_DIR/neovim_fixture.sif\"\nln -sfn neovim_fixture.sif \"$NVIM_CONTAINER_DIR/neovim.sif\"\n",
            },
            {"bin/install_nvim.sh", "nvim/bin/nvim", "nvim/bin/nvim_library.sh", "nvim/bin/nvim_clear_npm_global", "nvim/bin/mkchad-opencode-server", "nvim/bin/install_nvim_container"},
        )
        msk_source = self.root / "sources" / "msk_containers"
        host_installer = msk_source / "bin" / "install_nvim.sh"
        host_installer.write_text("#!/bin/sh\nset -eu\n[ \"${1:-}\" = --check ] && exit 0\nmkdir -p \"$HOME/.local/bin\"\ncp container_tools/*.sh nvim/bin/* \"$HOME/.local/bin/\"\nchmod 755 \"$HOME/.local/bin/\"*\n", encoding="ascii")
        subprocess.run(["git", "-C", str(msk_source), "add", "bin/install_nvim.sh"], check=True)
        subprocess.run(["git", "-C", str(msk_source), "-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "install launchers"], check=True)
        msk = subprocess.check_output(["git", "-C", str(msk_source), "rev-parse", "HEAD"], text=True).strip()
        old_mkchad = self._repo("mkchad", {".gitignore": "opencode-server.json\n", "init.lua": "return {}\n"})
        mkchad_source = self.root / "sources" / "mkchad"
        (mkchad_source / ".gitignore").write_text("opencode-server.json\nlazy-lock.json\n", encoding="ascii")
        subprocess.run(["git", "-C", str(mkchad_source), "add", ".gitignore"], check=True)
        subprocess.run(["git", "-C", str(mkchad_source), "-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "ignore generated lock"], check=True)
        mkchad = subprocess.check_output(["git", "-C", str(mkchad_source), "rev-parse", "HEAD"], text=True).strip()
        opencode_db = self._repo(
            "opencode-db.git",
            {
                "bin/install_opencode_db.sh": "#!/bin/sh\nset -eu\ntarget=\"$HOME/.local/bin/opencode-db\"\nif [ \"${1:-}\" = --check ]; then\n  if [ \"$#\" -eq 3 ]; then [ \"$2\" = --recovery-dir ] && [ -d \"$3\" ] && [ ! -L \"$target\" ] || exit 2; exit \"${OPENCODE_DB_PREFLIGHT_STATUS:-0}\"; fi\n  [ \"$#\" -eq 1 ] && [ -f \"$target\" ] && [ ! -L \"$target\" ] && [ \"$(stat -c %a \"$target\")\" = 755 ] && cmp -s bin/opencode-db \"$target\" && \"$target\" --help >/dev/null || exit 2\n  exit 0\nfi\n[ \"$#\" -eq 2 ] && [ \"$1\" = --recovery-dir ] && [ -d \"$2\" ] && [ ! -L \"$target\" ] || exit 2\n[ \"${OPENCODE_DB_INSTALL_STATUS:-0}\" = 0 ] || exit \"$OPENCODE_DB_INSTALL_STATUS\"\nmkdir -p \"$HOME/.local/bin\"\ncp bin/opencode-db \"$target\"\nchmod 755 \"$target\"\n",
                "bin/opencode-db": "#!/bin/sh\n[ \"${1:-}\" = --help ] && { printf '%s\\n' 'opencode-db help'; exit 0; }\nexit 0\n",
            },
            {"bin/install_opencode_db.sh", "bin/opencode-db"},
        )
        return {"msk_containers": msk, "container_tools": tools, "mkchad": mkchad, "opencode-db": opencode_db, "old_mkchad": old_mkchad}

    def _write_manifest(self):
        (self.repo / "deploy" / "release.json").write_text(json.dumps(self.manifest), encoding="utf-8")

    def _execute(self, run_id="123e4567-e89b-12d3-a456-426614174000", *, replace_partial=False, install_error=None):
        self.result = self.root / "result.json"
        with mock.patch.object(self.deploy, "_install_host_tools", side_effect=install_error) as install_host_tools:
            result = self.deploy.execute_deployment(
                self.repo,
                self.image,
                release_tag="v2-fixture",
                log_path=self.root / "run.log",
                result_path=self.result,
                run_id=run_id,
                replace_partial=replace_partial,
            )
        if result == 0:
            install_host_tools.assert_called_once()
            self.assertEqual(install_host_tools.call_args.args[1], self.commits["container_tools"])
        return result

    def _result(self):
        return json.loads(self.result.read_text(encoding="utf-8"))

    def _destination(self, name):
        if name == "mkchad":
            return self.config / "mkchad"
        if name == "opencode-db":
            return self.data / "mkchad" / "components" / "opencode-db"
        base = self.data / "mkchad" / "components" / "msk_containers"
        return base / "container_tools" if name == "container_tools" else base

    def test_fresh_update_and_active_compliant_rerun(self):
        self.assertEqual(self._execute(), 0)
        first = self._result()
        self.assertEqual(first["outcome"], "succeeded")
        self.assertEqual([action["status"] for action in first["actions"]], ["succeeded"] * 8)
        for name in ("msk_containers", "container_tools", "mkchad", "opencode-db"):
            destination = self._destination(name)
            self.assertEqual(subprocess.check_output(["git", "-C", str(destination), "rev-parse", "HEAD"], text=True).strip(), self.commits[name])
            self.assertEqual(subprocess.check_output(["git", "-C", str(destination), "config", "--get", "remote.origin.url"], text=True).strip().removesuffix(".git"), f"git@github.com:krafczyk/{name}")
        installed_image = self.home / "containers" / os.readlink(self.home / "containers" / "neovim.sif")
        self.assertEqual(hashlib.sha256(installed_image.read_bytes()).hexdigest(), self.manifest["artifacts"]["nvim-image"][0]["sha256"])
        self.assertEqual((self.home / ".local" / "bin" / "nvim_library.sh").stat().st_mode & 0o777, 0o755)
        self.assertTrue((self.home / ".local" / "bin" / "nvim_clear_npm_global").is_file())
        launcher = self.home / ".local" / "bin" / "opencode-db"
        self.assertEqual(launcher.read_bytes(), (self._destination("opencode-db") / "bin" / "opencode-db").read_bytes())
        self.assertEqual(launcher.stat().st_mode & 0o777, 0o755)
        self.assertIn("opencode-db help", subprocess.check_output([str(launcher), "--help"], text=True))
        preserved = {"opencode-server.json": "private\n", "lazy-lock.json": "{}\n"}
        for name, contents in preserved.items():
            (self._destination("mkchad") / name).write_text(contents, encoding="ascii")
        source = self.root / "sources" / "mkchad"
        (source / "init.lua").write_text("return { updated = true }\n", encoding="ascii")
        subprocess.run(["git", "-C", str(source), "add", "init.lua"], check=True)
        subprocess.run(["git", "-C", str(source), "-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "update"], check=True)
        next(component for component in self.manifest["components"] if component["name"] == "mkchad")["commit"] = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
        self._write_manifest()
        self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000"), 0)
        self.assertEqual({name: (self._destination("mkchad") / name).read_text(encoding="ascii") for name in preserved}, preserved)
        os.environ["LIFECYCLE_STATUS"] = "healthy"
        self.assertEqual(self._execute("323e4567-e89b-12d3-a456-426614174000"), 0)
        statuses = {action["id"]: action["status"] for action in self._result()["actions"]}
        self.assertEqual(statuses["image-install"], "skipped-compliant")
        self.assertEqual(statuses["host-tools-verify"], "succeeded")
        self.assertEqual(statuses["opencode-db-verify"], "succeeded")

    def test_same_active_digest_skips_all_image_work(self):
        self.assertEqual(self._execute(), 0)
        container_dir = self.home / "containers"
        topology = sorted((path.name, path.is_symlink(), path.read_bytes() if path.is_file() and not path.is_symlink() else path.readlink() if path.is_symlink() else None) for path in container_dir.iterdir())

        with mock.patch.object(self.deploy, "_stage_image", side_effect=AssertionError("image must not be staged")), mock.patch.object(
            self.deploy, "_runtime_image", side_effect=AssertionError("image must not be inspected")
        ), mock.patch.object(self.deploy, "_consume_caller_image", side_effect=AssertionError("caller image must not be consumed")), mock.patch.object(
            self.deploy, "_active_image_digest", side_effect=AssertionError("image must not be verified")
        ), mock.patch.object(
            self.deploy, "_run_action", wraps=self.deploy._run_action
        ) as action:
            self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000"), 0)

        self.assertFalse(any(call.args[0]["id"].startswith("image-") for call in action.call_args_list))
        self.assertEqual(
            sorted((path.name, path.is_symlink(), path.read_bytes() if path.is_file() and not path.is_symlink() else path.readlink() if path.is_symlink() else None) for path in container_dir.iterdir()),
            topology,
        )

    def test_active_image_observation_rejects_unsafe_selectors(self):
        container_dir = self.home / "containers"
        container_dir.mkdir()
        target = container_dir / "image.sif"
        target.write_bytes(b"active")
        selector = container_dir / "neovim.sif"

        for target_value in ("/outside.sif", "../outside.sif", "missing.sif"):
            with self.subTest(target=target_value):
                selector.unlink(missing_ok=True)
                selector.symlink_to(target_value)
                self.assertEqual(self.deploy._active_image_observation(self.home)["state"], "unsafe")

        selector.unlink(missing_ok=True)
        selector.symlink_to(target.name)
        self.assertEqual(self.deploy._active_image_observation(self.home)["digest"], hashlib.sha256(b"active").hexdigest())
        with mock.patch.object(self.deploy, "_stable_regular_digest", side_effect=self.deploy.DeploymentError("changed")):
            self.assertEqual(self.deploy._active_image_observation(self.home)["state"], "unsafe")
        selector.unlink()
        selector.write_bytes(b"not a selector")
        self.assertEqual(self.deploy._active_image_observation(self.home)["state"], "unsafe")
        selector.unlink()
        nested = container_dir / "nested"
        nested.symlink_to(self.root)
        selector.symlink_to("nested/outside.sif")
        self.assertEqual(self.deploy._active_image_observation(self.home)["state"], "unsafe")
        selector.unlink()
        selector.symlink_to(target.name)
        target.unlink()
        target.mkdir()
        self.assertEqual(self.deploy._active_image_observation(self.home)["state"], "unsafe")

    def test_previous_only_image_match_still_installs(self):
        self.assertEqual(self._execute(), 0)
        container_dir = self.home / "containers"
        active = container_dir / os.readlink(container_dir / "neovim.sif")
        active.write_bytes(b"different active image")
        (container_dir / "neovim.previous.sif").write_bytes(self.image.read_bytes())

        with mock.patch.object(self.deploy, "_stage_image", wraps=self.deploy._stage_image) as stage:
            self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000"), 0)

        stage.assert_called_once()

    def test_active_service_requires_no_checkout_host_or_image_mutation(self):
        self.assertEqual(self._execute(), 0)
        os.environ["LIFECYCLE_STATUS"] = "healthy"
        host_tool = self.home / ".local" / "bin" / "nvim"
        host_tool.chmod(0o700)

        with mock.patch.object(self.deploy, "_stage_image", side_effect=AssertionError("matching image must be reused")):
            self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000"), 2)
        self.assertIn("lifecycle-status", self._result()["diagnostic"])

        os.environ["LIFECYCLE_STATUS"] = "inactive"
        with mock.patch.object(self.deploy, "_stage_image", side_effect=AssertionError("matching image must be reused")):
            self.assertEqual(self._execute("323e4567-e89b-12d3-a456-426614174000"), 0)
        self.assertEqual(host_tool.stat().st_mode & 0o777, 0o755)

    def test_malformed_lifecycle_stdout_reports_the_repair_prerequisite(self):
        self.assertEqual(self._execute(), 0)
        lifecycle = self.home / ".local" / "bin" / "mkchad-opencode-server"
        lifecycle.write_text(
            "#!/bin/sh\nprintf '%s\\n' debug '{\"schema\":1,\"ok\":true,\"command\":\"status\",\"status\":\"inactive\"}'\n",
            encoding="ascii",
        )
        lifecycle.chmod(0o755)

        self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000"), 2)

        diagnostic = self._result()["diagnostic"]
        self.assertIn("lifecycle-status", diagnostic)
        self.assertIn("installed lifecycle command returned malformed status JSON", diagnostic)
        self.assertIn("Host Launcher Recovery in msk_containers/docs/host-installation.md", diagnostic)
        self.assertNotIn("command-failure", diagnostic)

    def test_opencode_db_launcher_mismatch_reinstalls_with_active_lifecycle(self):
        """A utility-only mismatch may be repaired beside a compliant active runtime."""
        self.assertEqual(self._execute(), 0)
        launcher = self.home / ".local" / "bin" / "opencode-db"
        launcher.write_text("outdated\n", encoding="ascii")
        os.environ["LIFECYCLE_STATUS"] = "healthy"
        self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000"), 0)
        self.assertEqual(launcher.read_bytes(), (self._destination("opencode-db") / "bin" / "opencode-db").read_bytes())
        statuses = {action["id"]: action["status"] for action in self._result()["actions"]}
        self.assertEqual(statuses["opencode-db-install"], "succeeded")
        self.assertEqual(statuses["opencode-db-verify"], "succeeded")
        self.assertEqual(statuses["host-tools-install"], "skipped-compliant")
        self.assertEqual(statuses["image-install"], "skipped-compliant")

    def test_opencode_db_action_failure_and_unsafe_launcher_are_reported(self):
        os.environ["OPENCODE_DB_INSTALL_STATUS"] = "7"
        self.assertEqual(self._execute(), 2)
        failed = self._result()
        self.assertEqual(failed["failed_step"], "opencode-db:opencode-db-install")
        statuses = {action["id"]: action["status"] for action in failed["actions"]}
        self.assertEqual(statuses["opencode-db-install"], "failed")
        self.assertEqual(statuses["opencode-db-verify"], "pending")
        os.environ.pop("OPENCODE_DB_INSTALL_STATUS")
        launcher = self.home / ".local" / "bin" / "opencode-db"
        launcher.parent.mkdir(parents=True, exist_ok=True)
        launcher.symlink_to(self.root / "outside")
        self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000", replace_partial=True), 2)
        self.assertIn("opencode-db:opencode-db-preflight: action-nonzero", self._result()["diagnostic"])

    def test_opencode_db_launcher_is_a_partial_target_without_the_lifecycle_command(self):
        launcher = self.home / ".local" / "bin" / "opencode-db"
        launcher.parent.mkdir(parents=True)
        launcher.write_text("legacy launcher\n", encoding="ascii")

        self.assertEqual(self._execute(), 2)

        self.assertEqual(
            self._result()["diagnostic"],
            "preflight: lifecycle-prerequisite: confirm the managed service is inactive, then rerun with --replace-partial; "
            f"affected: lifecycle={self.home / '.local/bin/mkchad-opencode-server'}; managed paths={launcher}; "
            f"inspect log: {self.root / 'run.log'}",
        )

    def test_dirty_wrong_image_and_preflight_failure_do_not_mutate(self):
        wrong = self.manifest["artifacts"]["nvim-image"][0]["sha256"]
        self.manifest["artifacts"]["nvim-image"][0]["sha256"] = "0" * 64
        self._write_manifest()
        self.assertEqual(self._execute(), 2)
        self.assertFalse(self._destination("msk_containers").exists())
        self.manifest["artifacts"]["nvim-image"][0]["sha256"] = wrong
        self._write_manifest()
        os.environ["IMAGE_PREFLIGHT_STATUS"] = "7"
        self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000"), 2)
        self.assertFalse(self._destination("msk_containers").exists())
        os.environ.pop("IMAGE_PREFLIGHT_STATUS")
        self.assertEqual(self._execute("323e4567-e89b-12d3-a456-426614174000"), 0)
        (self._destination("mkchad") / "dirty").write_text("user work\n", encoding="ascii")
        self.assertEqual(self._execute("423e4567-e89b-12d3-a456-426614174000"), 2)
        self.assertEqual((self._destination("mkchad") / "dirty").read_text(encoding="ascii"), "user work\n")

    def test_apply_failure_is_repairable_without_recovery_state(self):
        os.environ["IMAGE_INSTALL_STATUS"] = "7"
        self.assertEqual(self._execute(), 2)
        failed = self._result()
        self.assertEqual(failed["failed_step"], "msk_containers:image-install")
        statuses = {action["id"]: action["status"] for action in failed["actions"]}
        self.assertEqual(statuses["image-install"], "failed")
        self.assertEqual(statuses["image-install-preflight"], "succeeded")
        self.assertEqual(statuses["host-tools-verify"], "pending")
        self.assertEqual(
            failed["diagnostic"],
            "msk_containers:image-install: action-nonzero: inspect the retained action output, repair status 7, and rerun; "
            f"inspect log: {self.root / 'run.log'}",
        )
        self.assertFalse(list(self.state.rglob("*journal*")))
        self.assertFalse(list(self.state.rglob("*recovery*")))
        os.environ.pop("IMAGE_INSTALL_STATUS")
        self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000"), 0)

    def test_failure_result_refreshes_the_active_image_digest_after_mutation(self):
        digest = self.manifest["artifacts"]["nvim-image"][0]["sha256"]
        with mock.patch.object(self.deploy, "_host_tool_mismatch", side_effect=[None, "nvim"]):
            self.assertEqual(self._execute(), 2)

        self.assertEqual(self._result()["artifact"]["observed_sha256"], digest)

    def test_host_tool_build_failure_uses_its_own_step_and_action(self):
        error = self.deploy.DeploymentError(
            "container-tools CMake build failed",
            category="cmake-build",
            action="inspect the retained CMake output, repair the build prerequisites after status 78, and rerun",
        )

        self.assertEqual(self._execute(install_error=error), 2)

        result = self._result()
        self.assertEqual(result["failed_step"], "container-tools-install")
        self.assertEqual(
            result["diagnostic"],
            "container-tools-install: cmake-build: inspect the retained CMake output, repair the build prerequisites after status 78, and rerun; "
            f"inspect log: {self.root / 'run.log'}",
        )

    def test_interrupted_result_refreshes_the_active_image_digest_after_mutation(self):
        digest = self.manifest["artifacts"]["nvim-image"][0]["sha256"]
        with mock.patch.object(self.deploy, "_host_tool_mismatch", side_effect=[None, KeyboardInterrupt()]):
            self.assertEqual(self._execute(), 2)

        self.assertEqual(self._result()["outcome"], "interrupted")
        self.assertEqual(self._result()["artifact"]["observed_sha256"], digest)

    def test_preflight_refuses_unavailable_inputs_partial_targets_and_lock_contention(self):
        msk_component = next(component for component in self.manifest["components"] if component["name"] == "msk_containers")
        valid_commit = msk_component["commit"]
        msk_component["commit"] = "f" * 40
        self._write_manifest()
        self.assertEqual(self._execute(), 2)
        self.assertFalse(self._destination("msk_containers").exists())
        msk_component["commit"] = valid_commit
        self._write_manifest()

        partial = self.home / ".local" / "bin" / "nvim_library.sh"
        partial.parent.mkdir(parents=True)
        partial.write_text("partial\n", encoding="ascii")
        self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000"), 2)
        self.assertIn(f"managed paths={partial}", self._result()["diagnostic"])
        self.assertFalse(self._destination("msk_containers").exists())
        partial.unlink()

        lock = self.state / "mkchad" / "deployment.lock"
        lock.parent.mkdir(parents=True, exist_ok=True)
        with lock.open("w") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(self._execute("323e4567-e89b-12d3-a456-426614174000"), 2)
        self.assertFalse(self._destination("msk_containers").exists())

        os.environ["FAKE_IMAGE_ARCH"] = "aarch64"
        self.assertEqual(self._execute("423e4567-e89b-12d3-a456-426614174000"), 2)
        self.assertFalse(self._destination("msk_containers").exists())

    def test_wrong_origin_and_tracked_work_are_preserved(self):
        self.assertEqual(self._execute(), 0)
        mkchad = self._destination("mkchad")
        subprocess.run(["git", "-C", str(mkchad), "remote", "set-url", "origin", "git@github.com:krafczyk/other"], check=True)
        self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000"), 2)
        self.assertIn("affected: component=mkchad", self._result()["diagnostic"])
        subprocess.run(["git", "-C", str(mkchad), "remote", "set-url", "origin", "git@github.com:krafczyk/mkchad"], check=True)
        (mkchad / "init.lua").write_text("user change\n", encoding="ascii")
        self.assertEqual(self._execute("323e4567-e89b-12d3-a456-426614174000"), 2)
        self.assertEqual((mkchad / "init.lua").read_text(encoding="ascii"), "user change\n")

    def test_replace_partial_allows_verified_replacement_of_legacy_tools(self):
        partial = self.home / ".local" / "bin" / "nvim_library.sh"
        partial.parent.mkdir(parents=True)
        partial.write_text("legacy tool\n", encoding="ascii")

        self.assertEqual(self._execute(replace_partial=True), 0)

        self.assertNotEqual(partial.read_text(encoding="ascii"), "legacy tool\n")
        self.assertTrue((self.home / ".local" / "bin" / "mkchad-opencode-server").is_file())

    def test_replace_partial_does_not_bypass_an_active_managed_service(self):
        self.assertEqual(self._execute(), 0)
        source = self.root / "sources" / "mkchad"
        (source / "init.lua").write_text("return { changed = true }\n", encoding="ascii")
        subprocess.run(["git", "-C", str(source), "add", "init.lua"], check=True)
        subprocess.run(["git", "-C", str(source), "-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "change"], check=True)
        next(component for component in self.manifest["components"] if component["name"] == "mkchad")["commit"] = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
        self._write_manifest()
        os.environ["LIFECYCLE_STATUS"] = "healthy"

        self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000", replace_partial=True), 2)
        self.assertIn("lifecycle-status", self._result()["diagnostic"])

    def test_caller_image_inside_managed_directory_is_not_a_partial_target(self):
        container_dir = self.home / "containers"
        container_dir.mkdir()
        source_image = container_dir / "neovim_x86_g1_fixture_build.sif"
        self.image = self.image.replace(source_image)

        self.assertEqual(self._execute(), 0)
        self.assertFalse(source_image.exists())
        self.assertTrue((container_dir / os.readlink(container_dir / "neovim.sif")).is_file())

    def test_failed_install_preserves_caller_image_inside_managed_directory(self):
        container_dir = self.home / "containers"
        container_dir.mkdir()
        source_image = container_dir / "neovim_x86_g1_fixture_build.sif"
        self.image = self.image.replace(source_image)
        os.environ["IMAGE_INSTALL_STATUS"] = "7"

        self.assertEqual(self._execute(), 2)
        self.assertTrue(source_image.is_file())

    def test_active_canonical_caller_image_is_not_removed(self):
        self.assertEqual(self._execute(), 0)
        container_dir = self.home / "containers"
        active_image = container_dir / os.readlink(container_dir / "neovim.sif")
        self.image = active_image

        self.assertEqual(self._execute("223e4567-e89b-12d3-a456-426614174000"), 0)
        self.assertTrue(active_image.is_file())

    def test_other_image_inside_managed_directory_remains_a_partial_target(self):
        container_dir = self.home / "containers"
        container_dir.mkdir()
        (container_dir / "neovim_x86_g1_existing_build.sif").write_bytes(b"existing image\n")

        self.assertEqual(self._execute(), 2)

    def test_existing_config_only_target_bootstraps_lifecycle_and_preserves_lazy_lock(self):
        mkchad = self._destination("mkchad")
        mkchad.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", str(self.root / "sources" / "mkchad"), str(mkchad)], check=True)
        subprocess.run(["git", "-C", str(mkchad), "checkout", "-q", "--detach", self.commits["old_mkchad"]], check=True)
        subprocess.run(["git", "-C", str(mkchad), "remote", "set-url", "origin", "git@github.com:krafczyk/mkchad"], check=True)
        lazy_lock = mkchad / "lazy-lock.json"
        lazy_lock.write_text('{"plugins": {}}\n', encoding="ascii")

        self.assertEqual(self._execute(), 0)

        self.assertEqual(lazy_lock.read_text(encoding="ascii"), '{"plugins": {}}\n')
        self.assertTrue((self.home / ".local" / "bin" / "mkchad-opencode-server").is_file())


if __name__ == "__main__":
    unittest.main()
