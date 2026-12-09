"""Focused workspace-admission and local-snapshot tests for mkchad-develop."""

import contextlib
import fcntl
import importlib.util
import io
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
import unittest
from unittest import mock
import sys


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_deployer():
    """Load the deployment engine directly from the parent checkout."""
    spec = importlib.util.spec_from_file_location("mkchad_deploy", ROOT / "deploy/mkchad_deploy.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load_developer_command():
    """Load the repository-local command with its sibling deployment modules."""
    deploy_directory = str(ROOT / "deploy")
    sys.path.insert(0, deploy_directory)
    try:
        spec = importlib.util.spec_from_file_location("mkchad_develop", ROOT / "deploy/mkchad_develop.py")
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(deploy_directory)


class DeveloperWorkspaceTests(unittest.TestCase):
    """Prove developer snapshots admit only clean local committed child bytes."""

    def setUp(self):
        self.deploy = load_deployer()
        self.enterContext(mock.patch.dict(os.environ, {"CONTAINER_TOOLS_C_COMPILER": ""}, clear=False))
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="mkchad-develop-", dir="/tmp/mkchad-v1"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.workspace = self.root / "workspace"
        self._init(self.workspace, {"README": "parent\n"})
        tools = self.root / "tools"
        self._init(tools, {
            "tool.sh": "#!/bin/sh\nexit 0\n",
            "VERSION": "1.0.0-dev\n",
        })
        msk = self.root / "msk"
        self._init(msk, {"bin/install_nvim.sh": "#!/bin/sh\nexit 0\n", "nvim/bin/install_nvim_container": "#!/bin/sh\nexit 0\n"})
        (msk / "nvim/bin/install_nvim_container").chmod(0o755)
        self._commit(msk, "make image installer executable")
        self._run(["git", "-C", str(msk), "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(tools), "container_tools"])
        self._commit(msk, "add tools")
        mkchad = self.root / "config"
        self._init(mkchad, {"init.lua": "return {}\n", ".gitignore": "opencode-server.json\nlazy-lock.json\n"})
        database = self.root / "database"
        self._init(database, {
            "bin/install_opencode_db.sh": "#!/bin/sh\nexit 0\n",
            "bin/opencode-db": "#!/bin/sh\n[ \"${1:-}\" = --help ] && exit 0\nexit 0\n",
        })
        (database / "bin/opencode-db").chmod(0o755)
        self._commit(database, "make database launcher executable")
        self._run(["git", "-C", str(self.workspace), "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(msk), "msk_containers"])
        self._run(["git", "-C", str(self.workspace), "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(mkchad), "mkchad"])
        self._run(["git", "-C", str(self.workspace), "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(database), "opencode-db"])
        self._commit(self.workspace, "add children")
        self._run(["git", "-C", str(self.workspace), "-c", "protocol.file.allow=always", "submodule", "update", "--init", "--recursive"])
        self.msk = self.workspace / "msk_containers"
        self.tools = self.msk / "container_tools"
        self.mkchad = self.workspace / "mkchad"
        self.database = self.workspace / "opencode-db"
    def _run(self, command):
        return subprocess.run(command, check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def _init(self, path, files):
        path.mkdir()
        for name, contents in files.items():
            target = path / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(contents, encoding="ascii")
            if name.endswith(".sh"):
                target.chmod(0o755)
        self._run(["git", "init", "-q", str(path)])
        self._commit(path, "initial")

    def _commit(self, path, message):
        self._run(["git", "-C", str(path), "add", "."])
        self._run(["git", "-C", str(path), "-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", message])

    def _commit_value(self, path):
        return self._run(["git", "-C", str(path), "rev-parse", "HEAD"]).stdout.strip()

    def _package_kwargs(self):
        """Return a deterministic installer fixture."""
        return {"installer": lambda _source, _commit, _staging: None, "staging_root": self.root}

    def _write_image(self, path):
        """Write one opaque image fixture."""
        path.write_bytes(b"image")

    def _command_args(self, image=None, source=None):
        """Return the reduced public command interface for the fixture sources."""
        image = image or self.root / "image.sif"
        image.write_bytes(b"image")
        arguments = ["--image", str(image)]
        if source is not None:
            arguments.extend(("--container-tools-source", str(source)))
        return arguments

    def _deploy_selected(self, arguments, *, lifecycle="inactive", fail_action=None, interrupt_action=None):
        """Drive real selection/staging/checkouts while replacing container/build effects."""
        command = load_developer_command()
        home = self.root / "home"
        environment = {
            "HOME": str(home), "XDG_CONFIG_HOME": str(self.root / "config"),
            "XDG_DATA_HOME": str(self.root / "data"), "XDG_STATE_HOME": str(self.root / "state"),
            "NVIM_CONTAINER_DIR": str(home / "containers"),
        }
        if lifecycle is not None:
            path = home / ".local/bin/mkchad-opencode-server"
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = json.dumps({"schema": 1, "ok": True, "command": "status", "status": lifecycle})
            path.write_text("#!/bin/sh\nprintf '%s\\n' '" + payload + "'\n")
            path.chmod(0o755)
        self.selected_actions = []

        def action(spec, component, image, _recovery, checkout, **_kwargs):
            self.selected_actions.append((component["name"], spec["id"]))
            if spec["id"] == fail_action:
                raise self.deploy.DeploymentError("fixture action failed")
            if spec["id"] == interrupt_action:
                raise KeyboardInterrupt
            if spec["id"] == "host-tools-install":
                for source in self.deploy._installer_sources(checkout):
                    target = home / ".local/bin" / source.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
                    target.chmod(0o755)
            if spec["id"] == "opencode-db-install":
                target = home / ".local/bin/opencode-db"
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(checkout / "bin/opencode-db", target)
                target.chmod(0o755)
            if spec["id"] == "image-install":
                directory = home / "containers"
                directory.mkdir(parents=True, exist_ok=True)
                target = directory / "selected.sif"
                shutil.copyfile(image, target)
                (directory / "neovim.sif").unlink(missing_ok=True)
                (directory / "neovim.sif").symlink_to(target.name)

        with mock.patch.dict(os.environ, environment, clear=False), mock.patch.object(
            command.pathlib.Path, "cwd", return_value=self.workspace
        ), mock.patch.object(command, "BUILD_ROOT", self.root / "build-root"), mock.patch.object(
            command.deploy, "execute_developer_deployment", side_effect=self.deploy.execute_developer_deployment
        ), mock.patch.object(self.deploy, "_runtime_image"), mock.patch.object(
            self.deploy, "_run_action", side_effect=action
        ), mock.patch.object(command, "_install_host_tools") as installer:
            status = command.main(arguments)
        self.selected_installer_calls = installer.call_args_list
        self.selected_result = json.loads((self.root / "state/mkchad/deploy/latest-result.json").read_text())
        return status

    def test_component_names_validate_before_any_deployment_state_access(self):
        """Reject unknown/empty selectors and incompatible image arguments up front."""
        command = load_developer_command()
        invalid = ("", ",", "mkchad,", "mkchad,,opencode-db", "unknown", "opencode.nvim")
        with mock.patch.object(command.release, "_state_root", side_effect=AssertionError("state access")), contextlib.redirect_stderr(io.StringIO()):
            for names in invalid:
                with self.subTest(names=names), self.assertRaises(SystemExit) as error:
                    command.main(["--install-component", names])
                self.assertEqual(error.exception.code, 2)
            for arguments in ([], ["--install-component", "msk_containers"], ["--install-component", "mkchad", "--image", "unused.sif"]):
                with self.subTest(arguments=arguments), self.assertRaises(SystemExit):
                    command.main(arguments)

    def test_comma_separated_repeated_components_skip_unselected_dirty_sources(self):
        """Only chosen checkout groups participate in source admission and apply."""
        (self.msk / "unrelated-work").write_text("keep")
        (self.tools / "unrelated-work").write_text("keep")
        self.assertEqual(self._deploy_selected(["--install-component", " mkchad , opencode-db ", "--install-component", "mkchad"]), 0)
        self.assertEqual(self.selected_result["selected_components"], ["mkchad", "opencode-db"])
        self.assertEqual([item["name"] for item in self.selected_result["components"]], ["mkchad", "opencode-db"])
        self.assertEqual(self.selected_result["image"]["decision"], "preserved")
        self.assertTrue((self.root / "config/mkchad/init.lua").is_file())
        self.assertTrue((self.root / "home/.local/bin/opencode-db").is_file())
        self.assertFalse((self.root / "data/mkchad/components/msk_containers").exists())
        self.assertFalse(self.selected_installer_calls)
        self.assertTrue(all(name == "opencode-db" for name, _action in self.selected_actions))

    def test_single_config_selection_does_not_require_other_source_checkouts(self):
        """An uninitialized unrelated child must not block a selected config update."""
        shutil.rmtree(self.msk)
        shutil.rmtree(self.database)
        self.assertEqual(self._deploy_selected(["--install-component", "mkchad"]), 0)
        self.assertEqual(self.selected_result["selected_components"], ["mkchad"])
        self.assertEqual(self.selected_actions, [])
        self.assertFalse(self.selected_installer_calls)

    def test_msk_selection_includes_tools_but_not_other_groups(self):
        """The declared msk dependency is installed and recorded without scope creep."""
        self.assertEqual(self._deploy_selected([*self._command_args(), "--install-component", "msk_containers"]), 0)
        self.assertEqual(self.selected_result["selected_components"], ["msk_containers", "container_tools"])
        self.assertEqual(len(self.selected_installer_calls), 1)
        self.assertTrue((self.root / "data/mkchad/components/msk_containers/container_tools/tool.sh").exists())
        self.assertFalse((self.root / "config/mkchad").exists())
        self.assertFalse((self.root / "data/mkchad/components/opencode-db").exists())
        self.assertTrue(all(name == "msk_containers" for name, _action in self.selected_actions))

    def test_standalone_tools_require_installed_parent_then_preserve_it(self):
        """Do not create a partial parent directory or update its unselected revision."""
        self.assertEqual(self._deploy_selected(["--install-component", "container_tools"]), 2)
        self.assertIn("component-prerequisite", self.selected_result["diagnostic"])
        self.assertFalse((self.root / "data/mkchad/components/msk_containers").exists())
        self.assertEqual(self._deploy_selected([*self._command_args(), "--install-component", "msk_containers"]), 0)
        parent = self.root / "data/mkchad/components/msk_containers"
        before = self._commit_value(parent)
        (self.tools / "tool.sh").write_text("#!/bin/sh\nexit 1\n")
        self._commit(self.tools, "new tools")
        (self.msk / "unrelated-work").write_text("keep")
        self.assertEqual(self._deploy_selected(["--install-component", "container_tools"]), 0)
        self.assertEqual(self._commit_value(parent), before)
        self.assertEqual(self._commit_value(parent / "container_tools"), self._commit_value(self.tools))
        self.assertEqual(self.selected_result["selected_components"], ["container_tools"])
        self.assertEqual(self.selected_actions, [])
        self.assertEqual(len(self.selected_installer_calls), 1)

    def test_config_only_update_preserves_unselected_dirty_targets_and_host_tools(self):
        """An explicit selection must not inspect, reset or reinstall unrelated targets."""
        self.assertEqual(self._deploy_selected(self._command_args()), 0)
        msk = self.root / "data/mkchad/components/msk_containers"
        database = self.root / "data/mkchad/components/opencode-db"
        for target in (msk, database):
            (target / "local-work").write_text("preserve")
        host = self.root / "home/.local/bin/opencode-db"
        host.write_text("modified unselected host launcher")
        (self.database / "local-work").write_text("preserve source")
        before = (self._commit_value(msk), self._commit_value(database), host.read_bytes(), (self.root / "home/containers/selected.sif").read_bytes())
        (self.mkchad / "init.lua").write_text("return { selected = true }\n")
        self._commit(self.mkchad, "selected update")
        self.assertEqual(self._deploy_selected(["--install-component", "mkchad"]), 0)
        self.assertEqual(self._commit_value(self.root / "config/mkchad"), self._commit_value(self.mkchad))
        self.assertEqual(before, (self._commit_value(msk), self._commit_value(database), host.read_bytes(), (self.root / "home/containers/selected.sif").read_bytes()))
        self.assertEqual((msk / "local-work").read_text(), "preserve")
        self.assertEqual((database / "local-work").read_text(), "preserve")
        self.assertFalse(self.selected_installer_calls)
        self.assertEqual(self.selected_actions, [])

    def test_selected_mutation_still_requires_inactivity(self):
        """Runtime-affecting component changes still require an inactive service."""
        self.assertEqual(self._deploy_selected(["--install-component", "mkchad"], lifecycle="healthy"), 2)
        self.assertIn("lifecycle-status", self.selected_result["diagnostic"])
        self.assertFalse((self.root / "config/mkchad").exists())
        self.assertFalse(self.selected_installer_calls)

    def test_database_tool_installs_updates_and_repairs_while_service_is_active(self):
        """Standalone utility changes must not require stopping the managed service."""
        arguments = ["--install-component", "opencode-db"]
        self.assertEqual(self._deploy_selected(arguments, lifecycle="healthy"), 0)
        destination = self.root / "data/mkchad/components/opencode-db"
        self.assertEqual(self._commit_value(destination), self._commit_value(self.database))
        self.assertEqual(self.selected_result["selected_components"], ["opencode-db"])
        self.assertEqual(self.selected_actions, [
            ("opencode-db", "opencode-db-preflight"),
            ("opencode-db", "opencode-db-install"),
            ("opencode-db", "opencode-db-verify"),
        ])
        (self.database / "tool-update").write_text("new utility version")
        self._commit(self.database, "update database tool")
        launcher = self.root / "home/.local/bin/opencode-db"
        launcher.write_text("outdated launcher")
        self.assertEqual(self._deploy_selected(arguments, lifecycle="degraded"), 0)
        self.assertEqual(self._commit_value(destination), self._commit_value(self.database))
        self.assertEqual(launcher.read_bytes(), (self.database / "bin/opencode-db").read_bytes())
        self.assertFalse(self.selected_installer_calls)
        self.assertFalse((self.root / "config/mkchad").exists())

    def test_database_tool_does_not_probe_lifecycle_or_require_partial_replacement(self):
        """Missing or unusable service tooling is irrelevant to a utility-only install."""
        launcher = self.root / "home/.local/bin/nvim_shell"
        launcher.parent.mkdir(parents=True)
        launcher.write_text("preserve runtime launcher")
        real_capture = self.deploy._capture

        def capture(command, **kwargs):
            if pathlib.Path(command[0]).name == "mkchad-opencode-server":
                self.fail("utility install probed the service lifecycle")
            return real_capture(command, **kwargs)

        with mock.patch.object(self.deploy, "_capture", side_effect=capture), mock.patch.object(
            self.deploy, "_managed_paths", side_effect=AssertionError("runtime partial-target inspection")
        ):
            for lifecycle in (None, "malformed", "starting", "failed"):
                with self.subTest(lifecycle=lifecycle):
                    (self.database / "tool-update").write_text(str(lifecycle))
                    self._commit(self.database, "update utility")
                    self.assertEqual(self._deploy_selected(["--install-component", "opencode-db"], lifecycle=lifecycle), 0)
        self.assertEqual(launcher.read_text(), "preserve runtime launcher")

    def test_database_tool_changes_do_not_block_compliant_runtime_selection(self):
        """A mixed install gates actual runtime changes, not an unrelated utility update."""
        arguments = ["--install-component", "mkchad,opencode-db"]
        self.assertEqual(self._deploy_selected(arguments), 0)
        (self.database / "tool-update").write_text("new utility version")
        self._commit(self.database, "update database tool")
        self.assertEqual(self._deploy_selected(arguments, lifecycle="healthy"), 0)
        destination = self.root / "data/mkchad/components/opencode-db"
        self.assertEqual(self._commit_value(destination), self._commit_value(self.database))
        before = self._commit_value(destination)
        (self.database / "tool-update").write_text("next utility version")
        self._commit(self.database, "next database tool")
        (self.mkchad / "init.lua").write_text("return { changed = true }")
        self._commit(self.mkchad, "runtime config change")
        self.assertEqual(self._deploy_selected(arguments, lifecycle="healthy"), 2)
        self.assertIn("lifecycle-status", self.selected_result["diagnostic"])
        self.assertEqual(self._commit_value(destination), before)
        self.assertEqual(self.selected_actions, [])

    def test_database_tool_lifecycle_exemption_preserves_dirty_work_refusals(self):
        """Exempting service inactivity must not bypass source/target admission."""
        arguments = ["--install-component", "opencode-db"]
        self.assertEqual(self._deploy_selected(arguments), 0)
        destination = self.root / "data/mkchad/components/opencode-db"
        before = self._commit_value(destination)
        dirty = self.database / "local-work"
        dirty.write_text("preserve source")
        with self.assertRaisesRegex(self.deploy.DeploymentError, "local work"):
            self.deploy.admit_developer_workspace(self.workspace, components=("opencode-db",))
        self.assertEqual(dirty.read_text(), "preserve source")
        dirty.unlink()
        (destination / "local-work").write_text("preserve target")
        (self.database / "tool-update").write_text("new utility version")
        self._commit(self.database, "update database tool")
        self.assertEqual(self._deploy_selected(arguments, lifecycle="healthy"), 2)
        self.assertEqual((destination / "local-work").read_text(), "preserve target")
        self.assertEqual(self._commit_value(destination), before)

    def test_container_tool_update_is_allowed_with_active_service(self):
        """Shared host executable replacement does not require stopping the service."""
        self.assertEqual(self._deploy_selected([*self._command_args(), "--install-component", "msk_containers"]), 0)
        parent = self.root / "data/mkchad/components/msk_containers"
        parent_before = self._commit_value(parent)
        destination = self.root / "data/mkchad/components/msk_containers/container_tools"
        (self.tools / "tool.sh").write_text("#!/bin/sh\nexit 1\n")
        self._commit(self.tools, "update runtime tools")
        self.assertEqual(self._deploy_selected(["--install-component", "container_tools"], lifecycle="healthy"), 0)
        self.assertEqual(self._commit_value(destination), self._commit_value(self.tools))
        self.assertEqual(self._commit_value(parent), parent_before)
        self.assertEqual(len(self.selected_installer_calls), 1)
        self.assertEqual(self.selected_actions, [])
        self.assertEqual(self._deploy_selected(["--install-component", "container_tools,opencode-db"], lifecycle="healthy"), 0)
        self.assertEqual(self.selected_result["selected_components"], ["container_tools", "opencode-db"])
        self.assertEqual(len(self.selected_installer_calls), 1)
        self.assertTrue((self.root / "data/mkchad/components/opencode-db").exists())

    def test_container_tool_selection_skips_lifecycle_but_requires_parent(self):
        """Missing/unusable service tooling is irrelevant; an installed parent is not."""
        arguments = ["--install-component", "container_tools"]
        self.assertEqual(self._deploy_selected(arguments, lifecycle="healthy"), 2)
        self.assertIn("component-prerequisite", self.selected_result["diagnostic"])
        self.assertFalse(self.selected_installer_calls)
        self.assertEqual(self._deploy_selected([*self._command_args(), "--install-component", "msk_containers"]), 0)
        (self.root / "home/.local/bin/mkchad-opencode-server").unlink()
        with mock.patch.object(self.deploy, "_managed_paths", side_effect=AssertionError("runtime partial-target inspection")):
            for lifecycle in (None, "malformed"):
                with self.subTest(lifecycle=lifecycle):
                    (self.tools / "tool-update").write_text(str(lifecycle))
                    self._commit(self.tools, "update container tool")
                    self.assertEqual(self._deploy_selected(arguments, lifecycle=lifecycle), 0)
                    self.assertEqual(len(self.selected_installer_calls), 1)

    def test_image_changes_still_require_inactivity(self):
        """Matching launcher/tool checkouts cannot authorize a different active image."""
        arguments = [*self._command_args(), "--install-component", "msk_containers"]
        self.assertEqual(self._deploy_selected(arguments), 0)
        active = self.root / "home/containers/selected.sif"
        before = active.read_bytes()
        (self.root / "image.sif").write_bytes(b"different image")
        self.assertEqual(self._deploy_selected(arguments, lifecycle="healthy"), 2)
        self.assertIn("lifecycle-status", self.selected_result["diagnostic"])
        self.assertEqual(active.read_bytes(), before)
        self.assertFalse(self.selected_installer_calls)
        self.assertEqual(self.selected_actions, [])

    def test_msk_launcher_changes_still_require_inactivity(self):
        """The service-independent nested tools do not exempt their launcher parent."""
        arguments = [*self._command_args(), "--install-component", "msk_containers"]
        self.assertEqual(self._deploy_selected(arguments), 0)
        destination = self.root / "data/mkchad/components/msk_containers"
        before = self._commit_value(destination)
        (self.msk / "launcher-update").write_text("new launchers")
        self._commit(self.msk, "update launchers")
        self.assertEqual(self._deploy_selected(arguments, lifecycle="healthy"), 2)
        self.assertIn("lifecycle-status", self.selected_result["diagnostic"])
        self.assertEqual(self._commit_value(destination), before)
        self.assertFalse(self.selected_installer_calls)
        self.assertEqual(self.selected_actions, [])

    def test_compliant_selected_config_allows_active_service_despite_unselected_mismatch(self):
        """Unselected source/target drift must not turn a verify-only rerun into mutation."""
        self.assertEqual(self._deploy_selected(["--install-component", "mkchad"]), 0)
        (self.database / "local-work").write_text("unrelated")
        self.assertEqual(self._deploy_selected(["--install-component", "mkchad"], lifecycle="healthy"), 0)
        self.assertEqual(self.selected_actions, [])
        self.assertFalse(self.selected_installer_calls)

    def test_selected_sources_are_rechecked_without_admitting_unselected_changes(self):
        """Subset staging retains source-change detection without widening admission."""
        admission = self.deploy.admit_developer_workspace(self.workspace, components=("mkchad",))
        staging = self.root / "selected-staging"
        staging.mkdir()
        self.deploy.stage_developer_sources(admission, staging)
        (self.database / "local-work").write_text("unrelated")
        self.deploy.recheck_developer_workspace(admission)
        (self.mkchad / "init.lua").write_text("return { changed = true }")
        with self.assertRaisesRegex(self.deploy.DeploymentError, "source changed while staging"):
            self.deploy.recheck_developer_workspace(admission)

    def test_selected_config_preserves_missing_lifecycle_partial_target_guard(self):
        """A missing lifecycle command still needs an explicit inactivity assertion."""
        launcher = self.root / "home/.local/bin/nvim_shell"
        launcher.parent.mkdir(parents=True)
        launcher.write_text("existing")
        self.assertEqual(self._deploy_selected(["--install-component", "mkchad"], lifecycle=None), 2)
        self.assertIn("lifecycle-prerequisite", self.selected_result["diagnostic"])
        self.assertFalse((self.root / "config/mkchad").exists())
        self.assertEqual(self._deploy_selected(["--install-component", "mkchad", "--replace-partial"], lifecycle=None), 0)
        self.assertEqual(launcher.read_text(), "existing")

    def test_selected_action_failure_and_interruption_can_be_retried(self):
        """Publish bounded subset results and retain only the selected partial work."""
        arguments = ["--install-component", "opencode-db"]
        self.assertEqual(self._deploy_selected(arguments, fail_action="opencode-db-install"), 2)
        self.assertEqual(self.selected_result["outcome"], "failed")
        self.assertEqual(self.selected_result["failed_step"], "opencode-db:opencode-db-install")
        self.assertEqual(self._deploy_selected(arguments, interrupt_action="opencode-db-install"), 2)
        self.assertEqual(self.selected_result["outcome"], "interrupted")
        self.assertEqual(self._deploy_selected(arguments), 0)
        self.assertEqual(self.selected_result["selected_components"], ["opencode-db"])
        self.assertFalse((self.root / "config/mkchad").exists())
        self.assertFalse(self.selected_installer_calls)

    def test_clean_unpublished_heads_are_staged_from_local_objects_with_dirty_parent_allowed(self):
        (self.workspace / "parent-untracked").write_text("allowed\n", encoding="ascii")
        (self.tools / "unpublished").write_text("snapshot\n", encoding="ascii")
        self._commit(self.tools, "unpublished tools")
        (self.mkchad / "init.lua").write_text("return { local_commit = true }\n", encoding="ascii")
        self._commit(self.mkchad, "unpublished config")
        for child in (self.msk, self.tools, self.mkchad, self.database):
            self._run(["git", "-C", str(child), "remote", "remove", "origin"])

        admission = self.deploy.admit_developer_workspace(self.workspace)
        self.assertTrue(admission["parent"]["dirty"])
        self.assertEqual(admission["commits"]["container_tools"], self._commit_value(self.tools))
        self.assertEqual(admission["commits"]["mkchad"], self._commit_value(self.mkchad))
        self.assertEqual(admission["commits"]["opencode-db"], self._commit_value(self.database))
        staging = pathlib.Path(tempfile.mkdtemp(prefix="mkchad-develop-stage-", dir="/tmp/mkchad-v1"))
        self.addCleanup(shutil.rmtree, staging, True)
        staged = self.deploy.stage_developer_sources(admission, staging)
        self.assertEqual(self._commit_value(staged["container_tools"][1]), admission["commits"]["container_tools"])
        self.assertEqual((staged["msk_containers"][1] / "container_tools" / "unpublished").read_text(encoding="ascii"), "snapshot\n")
        self.assertEqual(self._commit_value(staged["opencode-db"][1]), admission["commits"]["opencode-db"])

    def test_dirty_children_and_workspace_layout_fail_before_staging(self):
        for child, relative in ((self.msk, "untracked"), (self.tools, "untracked"), (self.mkchad, "init.lua"), (self.database, "untracked")):
            with self.subTest(child=child):
                target = child / relative
                target.write_text("dirty\n", encoding="ascii")
                with self.assertRaisesRegex(self.deploy.DeploymentError, "local work"):
                    self.deploy.admit_developer_workspace(self.workspace)
                target.unlink()
        with self.assertRaises(self.deploy.DeploymentError):
            self.deploy.admit_developer_workspace(self.workspace / "mkchad")
        shutil.rmtree(self.mkchad)
        with self.assertRaisesRegex(self.deploy.DeploymentError, "expected child"):
            self.deploy.admit_developer_workspace(self.workspace)

    def test_staged_and_type_changing_child_work_is_rejected(self):
        (self.tools / "staged").write_text("staged\n", encoding="ascii")
        self._run(["git", "-C", str(self.tools), "add", "staged"])
        with self.assertRaisesRegex(self.deploy.DeploymentError, "local work"):
            self.deploy.admit_developer_workspace(self.workspace)

    def test_type_changing_child_work_is_rejected(self):
        action = self.msk / "bin" / "install_nvim.sh"
        action.unlink()
        action.mkdir()
        with self.assertRaisesRegex(self.deploy.DeploymentError, "local work"):
            self.deploy.admit_developer_workspace(self.workspace)

    def test_unmerged_child_work_is_rejected(self):
        blobs = [
            subprocess.check_output(["git", "-C", str(self.tools), "hash-object", "-w", "--stdin"], input=value, text=False).decode().strip()
            for value in (b"base\n", b"ours\n", b"theirs\n")
        ]
        index = "".join(f"100644 {blob} {stage}\ttool.sh\n" for stage, blob in enumerate(blobs, start=1))
        subprocess.run(["git", "-C", str(self.tools), "update-index", "--index-info"], input=index, text=True, check=True)
        with self.assertRaisesRegex(self.deploy.DeploymentError, "local work"):
            self.deploy.admit_developer_workspace(self.workspace)

    def test_unmerged_nested_gitlink_is_not_treated_as_an_independent_head(self):
        for code in ("AA", "DD"):
            with self.subTest(code=code), mock.patch.object(
                self.deploy,
                "_workspace_status",
                side_effect=lambda path, code=code: [(code, "container_tools")] if path == self.msk else [],
            ):
                with self.assertRaisesRegex(self.deploy.DeploymentError, "local work"):
                    self.deploy.admit_developer_workspace(self.workspace)

    def test_source_changes_after_snapshot_recheck_are_rejected(self):
        admission = self.deploy.admit_developer_workspace(self.workspace)
        staging = pathlib.Path(tempfile.mkdtemp(prefix="mkchad-develop-stage-", dir="/tmp/mkchad-v1"))
        self.addCleanup(shutil.rmtree, staging, True)
        self.deploy.stage_developer_sources(admission, staging)
        (self.mkchad / "init.lua").write_text("changed\n", encoding="ascii")
        with self.assertRaisesRegex(self.deploy.DeploymentError, "source changed while staging"):
            self.deploy.recheck_developer_workspace(admission)

    def test_clean_head_advancement_after_snapshot_recheck_is_rejected(self):
        admission = self.deploy.admit_developer_workspace(self.workspace)
        staging = pathlib.Path(tempfile.mkdtemp(prefix="mkchad-develop-stage-", dir="/tmp/mkchad-v1"))
        self.addCleanup(shutil.rmtree, staging, True)
        self.deploy.stage_developer_sources(admission, staging)
        (self.database / "bin/opencode-db").write_text("#!/bin/sh\nexit 1\n", encoding="ascii")
        self._commit(self.database, "advance clean database head")

        with self.assertRaisesRegex(self.deploy.DeploymentError, "source changed while staging"):
            self.deploy.recheck_developer_workspace(admission)

    def test_developer_result_is_mode_tagged_and_contains_workspace_and_component_evidence(self):
        admission = self.deploy.admit_developer_workspace(self.workspace)
        result = self.deploy.developer_result(
            admission,
            actions=[],
            artifact={"architecture": "x86_64", "sha256": "a" * 64},
            image={"choice": "reused", "supplied_sha256": "a" * 64, "active_sha256": "a" * 64, "decision": "reused-active"},
            run_id="123e4567-e89b-12d3-a456-426614174000",
            started_at="2026-08-03T00:00:00Z",
            log_path=pathlib.Path("/tmp/mkchad-v1/develop.log"),
            outcome="succeeded",
            phase="verify",
            failed_step=None,
            diagnostic="deployment complete",
        )
        self.assertEqual(result["mode"], "developer")
        self.assertEqual(result["workspace"], admission["parent"])
        self.assertEqual({item["name"]: item["requested_commit"] for item in result["components"]}, admission["commits"])
        self.assertEqual(result["artifact"]["requested_sha256"], "a" * 64)
        self.assertEqual(result["image"]["choice"], "reused")

    def test_local_snapshots_reach_the_regular_checkout_procedure(self):
        image = self.root / "image.sif"
        self._write_image(image)
        (self.mkchad / "init.lua").write_text("return { deployed = true }\n", encoding="ascii")
        self._commit(self.mkchad, "local deployment")
        for child in (self.msk, self.tools, self.mkchad, self.database):
            self._run(["git", "-C", str(child), "remote", "remove", "origin"])
        home = self.root / "home"
        environment = {
            "HOME": str(home), "XDG_CONFIG_HOME": str(self.root / "config"), "XDG_DATA_HOME": str(self.root / "data"),
            "XDG_STATE_HOME": str(self.root / "state"), "NVIM_CONTAINER_DIR": str(home / "containers"),
        }
        result_path = self.root / "developer-result.json"
        installed = {}

        def install(source, source_commit, staging):
            installed["source"] = source
            installed["commit"] = self._commit_value(source)
            installed["selected_commit"] = source_commit
            installed["staging"] = staging

        with mock.patch.dict(os.environ, environment, clear=False), mock.patch.object(self.deploy, "_runtime_image"), mock.patch.object(self.deploy, "_run_action"), mock.patch.object(self.deploy, "_host_tool_mismatches", return_value={"msk_containers": None, "opencode-db": None}), mock.patch.object(self.deploy, "_active_image_digest", return_value=hashlib.sha256(image.read_bytes()).hexdigest()):
            self.assertEqual(self.deploy.execute_developer_deployment(self.workspace, image, installer=install, staging_root=self.root, log_path=self.root / "developer.log", result_path=result_path, run_id="123e4567-e89b-12d3-a456-426614174000"), 0)
        result = json.loads(result_path.read_text(encoding="utf-8"))
        self.assertEqual(result["mode"], "developer")
        self.assertEqual(result["outcome"], "succeeded")
        self.assertEqual(result["diagnostic"], "developer deployment verified")
        destination = self.root / "config" / "mkchad"
        self.assertEqual(self._commit_value(destination), self._commit_value(self.mkchad))
        self.assertEqual(self._commit_value(self.root / "data" / "mkchad" / "components" / "opencode-db"), self._commit_value(self.database))
        self.assertNotEqual(installed["source"], self.tools)
        self.assertEqual(installed["commit"], self._commit_value(self.tools))
        self.assertEqual(installed["selected_commit"], installed["commit"])
        self.assertEqual(installed["source"].parent, installed["staging"])
        self.assertEqual(installed["staging"].parent, self.root)
        self.assertTrue(image.is_file())

    def test_omitted_image_preserves_active_state_and_skips_image_actions(self):
        home = self.root / "home"
        container_dir = home / "containers"
        container_dir.mkdir(parents=True)
        (container_dir / "neovim.sif").symlink_to("missing.sif")
        environment = {
            "HOME": str(home), "XDG_CONFIG_HOME": str(self.root / "config"), "XDG_DATA_HOME": str(self.root / "data"),
            "XDG_STATE_HOME": str(self.root / "state"), "NVIM_CONTAINER_DIR": str(container_dir),
        }
        result_path = self.root / "developer-result.json"
        with mock.patch.dict(os.environ, environment, clear=False), mock.patch.object(self.deploy, "_stage_image", side_effect=AssertionError("image staging")), mock.patch.object(
            self.deploy, "_runtime_image", side_effect=AssertionError("runtime validation")
        ), mock.patch.object(self.deploy, "_active_image_digest", side_effect=AssertionError("image verification")), mock.patch.object(
            self.deploy, "_run_action", wraps=self.deploy._run_action
        ) as action, mock.patch.object(self.deploy, "_host_tool_mismatches", return_value={"msk_containers": None, "opencode-db": None}):
            self.assertEqual(self.deploy.execute_developer_deployment(self.workspace, None, log_path=self.root / "developer.log", result_path=result_path, run_id="123e4567-e89b-12d3-a456-426614174000", replace_partial=True, **self._package_kwargs()), 0)

        result = json.loads(result_path.read_text(encoding="utf-8"))
        self.assertEqual(result["image"], {"choice": "omitted", "supplied_sha256": None, "active_sha256": None, "decision": "preserved"})
        self.assertEqual([item["id"] for item in result["actions"]], ["host-tools-preflight", "host-tools-install", "host-tools-verify", "opencode-db-preflight", "opencode-db-install", "opencode-db-verify"])
        self.assertFalse(any(call.args[0]["id"].startswith("image-") for call in action.call_args_list))
        self.assertTrue((container_dir / "neovim.sif").is_symlink())

    def test_omitted_image_does_not_bypass_missing_lifecycle_partial_target_refusal(self):
        home = self.root / "home"
        container_dir = home / "containers"
        container_dir.mkdir(parents=True)
        (container_dir / "neovim.sif").symlink_to("missing.sif")
        environment = {
            "HOME": str(home), "XDG_CONFIG_HOME": str(self.root / "config"), "XDG_DATA_HOME": str(self.root / "data"),
            "XDG_STATE_HOME": str(self.root / "state"), "NVIM_CONTAINER_DIR": str(container_dir),
        }
        result_path = self.root / "developer-result.json"

        with mock.patch.dict(os.environ, environment, clear=False):
            self.assertEqual(self.deploy.execute_developer_deployment(self.workspace, None, log_path=self.root / "developer.log", result_path=result_path, run_id="123e4567-e89b-12d3-a456-426614174000", **self._package_kwargs()), 2)

        self.assertIn("lifecycle-prerequisite", json.loads(result_path.read_text(encoding="utf-8"))["diagnostic"])
        self.assertTrue((container_dir / "neovim.sif").is_symlink())

    def test_matching_developer_image_skips_image_work_and_preserves_caller(self):
        home = self.root / "home"
        container_dir = home / "containers"
        container_dir.mkdir(parents=True)
        image_bytes = b"image"
        digest = hashlib.sha256(image_bytes).hexdigest()
        architecture = {"amd64": "x86_64", "arm64": "aarch64"}.get(os.uname().machine.lower(), os.uname().machine.lower())
        image = container_dir / f"neovim_1.2.3_gabcdef0_{digest}_{architecture}.sif"
        image.write_bytes(image_bytes)
        (container_dir / "neovim.sif").symlink_to(image.name)
        environment = {
            "HOME": str(home), "XDG_CONFIG_HOME": str(self.root / "config"), "XDG_DATA_HOME": str(self.root / "data"),
            "XDG_STATE_HOME": str(self.root / "state"), "NVIM_CONTAINER_DIR": str(container_dir),
        }
        topology = sorted(path.name for path in container_dir.iterdir())
        with mock.patch.dict(os.environ, environment, clear=False), mock.patch.object(self.deploy, "_stage_image", side_effect=AssertionError("image staging")), mock.patch.object(
            self.deploy, "_runtime_image", side_effect=AssertionError("runtime validation")
        ), mock.patch.object(self.deploy, "_active_image_digest", side_effect=AssertionError("image verification")), mock.patch.object(
            self.deploy, "_run_action", wraps=self.deploy._run_action
        ) as action, mock.patch.object(self.deploy, "_host_tool_mismatches", return_value={"msk_containers": None, "opencode-db": None}):
            self.assertEqual(self.deploy.execute_developer_deployment(self.workspace, image, log_path=self.root / "developer.log", result_path=self.root / "developer-result.json", run_id="123e4567-e89b-12d3-a456-426614174000", replace_partial=True, **self._package_kwargs()), 0)

        self.assertTrue(image.is_file())
        self.assertEqual(sorted(path.name for path in container_dir.iterdir()), topology)
        self.assertFalse(any(call.args[0]["id"].startswith("image-") for call in action.call_args_list))

    def test_install_rejects_a_developer_caller_the_installer_can_prune(self):
        home = self.root / "home"
        container_dir = home / "containers"
        container_dir.mkdir(parents=True)
        image_bytes = b"image"
        digest = hashlib.sha256(image_bytes).hexdigest()
        architecture = {"amd64": "x86_64", "arm64": "aarch64"}.get(os.uname().machine.lower(), os.uname().machine.lower())
        image = container_dir / f"neovim_1.2.3_gabcdef0_{digest}_{architecture}.sif"
        image.write_bytes(image_bytes)
        environment = {
            "HOME": str(home), "XDG_CONFIG_HOME": str(self.root / "config"), "XDG_DATA_HOME": str(self.root / "data"),
            "XDG_STATE_HOME": str(self.root / "state"), "NVIM_CONTAINER_DIR": str(container_dir),
        }
        result_path = self.root / "developer-result.json"

        with mock.patch.dict(os.environ, environment, clear=False), mock.patch.object(self.deploy, "_run_action") as action:
            self.assertEqual(self.deploy.execute_developer_deployment(self.workspace, image, log_path=self.root / "developer.log", result_path=result_path, run_id="123e4567-e89b-12d3-a456-426614174000", **self._package_kwargs()), 2)

        self.assertTrue(image.is_file())
        action.assert_not_called()
        self.assertIn("image-admission", json.loads(result_path.read_text(encoding="utf-8"))["diagnostic"])

    def test_supplied_image_rejects_an_unsafe_active_selector_before_target_mutation(self):
        image = self.root / "image.sif"
        self._write_image(image)
        home = self.root / "home"
        container_dir = home / "containers"
        container_dir.mkdir(parents=True)
        (container_dir / "neovim.sif").symlink_to("../escaping.sif")
        environment = {
            "HOME": str(home), "XDG_CONFIG_HOME": str(self.root / "config"), "XDG_DATA_HOME": str(self.root / "data"),
            "XDG_STATE_HOME": str(self.root / "state"), "NVIM_CONTAINER_DIR": str(container_dir),
        }
        result_path = self.root / "developer-result.json"

        with mock.patch.dict(os.environ, environment, clear=False), mock.patch.object(self.deploy, "_stage_image", side_effect=AssertionError("image staging")):
            self.assertEqual(self.deploy.execute_developer_deployment(self.workspace, image, log_path=self.root / "developer.log", result_path=result_path, run_id="123e4567-e89b-12d3-a456-426614174000", **self._package_kwargs()), 2)

        self.assertFalse((self.root / "config" / "mkchad").exists())
        self.assertTrue(image.is_file())
        self.assertEqual(json.loads(result_path.read_text(encoding="utf-8"))["image"]["decision"], "blocked-unsafe-active")

    def test_public_command_shares_the_release_invocation_lock(self):
        command = load_developer_command()
        state = self.root / "state"
        image = self.root / "image.sif"
        image.write_bytes(b"image")
        lock = state / "mkchad" / "deploy" / "invocation.lock"
        lock.parent.mkdir(parents=True)
        terminal = io.StringIO()
        with lock.open("w") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with mock.patch.dict(os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False), contextlib.redirect_stderr(terminal):
                self.assertEqual(command.main(self._command_args(image)), 2)
        self.assertIn("another invocation", terminal.getvalue())
        self.assertFalse((state / "mkchad" / "deploy" / "latest-result.json").exists())

    def test_public_command_has_only_the_reduced_required_interface(self):
        command = load_developer_command()
        state = self.root / "state"
        observed = {}

        def execute_deployment(_workspace, image, **kwargs):
            observed["image"] = image
            kwargs["installer"](self.tools, self._commit_value(self.tools), self.root / "staging")
            return 2

        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False), mock.patch.object(
            command, "_install_host_tools"
        ), mock.patch.object(
            command.deploy, "execute_developer_deployment", side_effect=execute_deployment
        ):
            self.assertEqual(command.main(self._command_args()), 2)

        self.assertEqual(observed["image"], (self.root / "image.sif").absolute())
        with self.assertRaises(SystemExit):
            command.main([*self._command_args(), "--container-tools-host-package", "/tmp/package.tar.gz"])
        with self.assertRaises(SystemExit):
            command.main([*self._command_args(), "--container-tools-source", str(self.tools)])

    def test_build_invocation_uses_cmake_musl_and_compiled_identity(self):
        command = load_developer_command()
        command.BUILD_ROOT.mkdir(parents=True, exist_ok=True)
        build_root = pathlib.Path(tempfile.mkdtemp(prefix="mkchad-develop-build-", dir="/tmp/mkchad-v1/container-tools-runtime-boundary"))
        self.addCleanup(shutil.rmtree, build_root, True)
        commands = []
        source_commit = self._commit_value(self.tools)
        architecture = "x86_64"
        identity = json.dumps({
            "product_version": "1.0.0-dev",
            "source_commit": source_commit,
            "architecture": architecture,
            "mount_plan_grammar": "ct-mount-plan-v1",
        }) + "\n"

        def build(argv, **kwargs):
            commands.append(argv)
            stdout = identity if argv[-2:] == ["--version", "--json"] else "built\n"
            return subprocess.CompletedProcess(argv, 0, stdout=stdout, stderr="")

        with mock.patch.object(command.deploy, "_native_architecture", return_value=architecture), mock.patch.object(
            command.deploy.shutil, "which", return_value="/usr/bin/tool"
        ), mock.patch.object(
            command.deploy, "_capture", side_effect=build
        ) as capture:
            command._install_host_tools(self.tools, source_commit, build_root)

        expected_compiler = "musl-gcc"
        self.assertEqual(commands[0], [expected_compiler, "-fno-link-libatomic", "-x", "c", "-c", "/dev/null", "-o", "/dev/null"])
        self.assertEqual(commands[1][:3], ["cmake", "-S", str(self.tools)])
        self.assertIn("-DCONTAINER_TOOLS_STATIC=ON", commands[1])
        self.assertIn("-DCMAKE_C_FLAGS=-fno-link-libatomic", commands[1])
        self.assertIn(f"-DCMAKE_C_COMPILER={expected_compiler}", commands[1])
        self.assertEqual(commands[2][0:2], ["cmake", "--build"])
        self.assertEqual(commands[3][0:2], ["cmake", "--install"])
        self.assertEqual(commands[4][-2:], ["--version", "--json"])
        self.assertEqual(capture.call_args.kwargs, {"timeout": command.BUILD_TIMEOUT})

    def test_build_invocation_uses_the_compiler_override_exactly(self):
        """Pass the override unchanged through the developer CMake build path."""
        command = load_developer_command()
        source_commit = self._commit_value(self.tools)
        identity = json.dumps({
            "product_version": "1.0.0-dev",
            "source_commit": source_commit,
            "architecture": "x86_64",
            "mount_plan_grammar": "ct-mount-plan-v1",
        })
        commands = []
        with tempfile.TemporaryDirectory(prefix="compiler-override-", dir="/tmp/mkchad-v1") as temporary:
            compiler = pathlib.Path(temporary) / "static-cc"
            compiler.write_text("#!/bin/sh\nexit 0\n", encoding="ascii")
            compiler.chmod(0o755)

            def build(argv, **_kwargs):
                commands.append(argv)
                stdout = identity if argv[-2:] == ["--version", "--json"] else ""
                return subprocess.CompletedProcess(argv, 0, stdout=stdout, stderr="")

            with mock.patch.dict(os.environ, {"CONTAINER_TOOLS_C_COMPILER": str(compiler)}), mock.patch.object(
                command.deploy.shutil, "which", side_effect=lambda value: "/usr/bin/cmake" if value == "cmake" else None
            ), mock.patch.object(command.deploy, "_capture", side_effect=build), mock.patch.object(
                command.deploy, "_elf_is_static_executable", return_value=True
            ):
                command._install_host_tools(self.tools, source_commit, pathlib.Path(temporary))

        self.assertEqual(commands[0][0], str(compiler))
        self.assertEqual(commands[1][0], str(compiler))
        self.assertEqual(commands[2][0], commands[1][-1])
        self.assertIn(f"-DCMAKE_C_COMPILER={compiler}", commands[3])

    def test_public_command_builds_from_the_deployer_supplied_checkout(self):
        command = load_developer_command()
        state = self.root / "state"
        build_root = self.root / "container-tools-runtime-boundary"
        observed = {}

        def build(source, source_commit, temporary, log):
            observed["source"] = source
            observed["commit"] = source_commit
            observed["temporary"] = temporary
            self.assertEqual(self._commit_value(source), source_commit)
            self.assertEqual((source / "VERSION").read_text(encoding="ascii"), "1.0.0-dev\n")
        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(
            os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False
        ), mock.patch.object(command, "BUILD_ROOT", build_root), mock.patch.object(
            command, "_install_host_tools", side_effect=build
        ), mock.patch.object(command.deploy, "execute_developer_deployment", side_effect=lambda *_args, **kwargs: (kwargs["installer"](self.tools, self._commit_value(self.tools), self.root / "staging"), 2)[1]):
            self.assertEqual(command.main(self._command_args()), 2)

        self.assertEqual(observed["commit"], self._commit_value(self.tools))
        self.assertFalse(observed["temporary"].exists())

    def test_stale_build_reclamation_leaves_non_run_entries_untouched(self):
        command = load_developer_command()
        build_root = self.root / "container-tools-runtime-boundary"
        stale = build_root / "run-old"
        retained = build_root / "keep"
        run_file = build_root / "run-output.txt"
        build_root.mkdir()
        stale.mkdir()
        retained.mkdir()
        run_file.write_text("retain\n", encoding="ascii")
        (build_root / "run-link").symlink_to(retained)

        with mock.patch.object(command, "BUILD_ROOT", build_root):
            command._reclaim_stale_build_runs()

        self.assertFalse(stale.exists())
        self.assertTrue(retained.is_dir())
        self.assertTrue(run_file.is_file())
        self.assertTrue((build_root / "run-link").is_symlink())

    def test_cleanup_error_after_verified_deploy_does_not_replace_its_result(self):
        command = load_developer_command()
        state = self.root / "state"
        build_root = self.root / "container-tools-runtime-boundary"

        def deploy_success(*args, **kwargs):
            kwargs["result_path"].write_text(
                json.dumps(
                    {
                        "mode": "developer",
                        "run_id": kwargs["run_id"],
                        "log_path": str(kwargs["log_path"]),
                        "outcome": "succeeded",
                    }
                ),
                encoding="utf-8",
            )
            return 0

        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(
            os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False
        ), mock.patch.object(command, "BUILD_ROOT", build_root), mock.patch.object(
            command, "_install_host_tools"
        ), mock.patch.object(command.deploy, "execute_developer_deployment", side_effect=deploy_success), mock.patch.object(
            command.shutil, "rmtree", side_effect=OSError("cleanup unavailable")
        ) as cleanup:
            self.assertEqual(command.main(self._command_args()), 0)

        cleanup.assert_called_once()
        result = json.loads((state / "mkchad" / "deploy" / "latest-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["outcome"], "succeeded")
        self.assertEqual(len(list(build_root.glob("run-*"))), 1)

    def test_public_command_cleans_run_after_verified_deploy(self):
        command = load_developer_command()
        state = self.root / "state"
        build_root = self.root / "container-tools-runtime-boundary"

        def deploy_success(*args, **kwargs):
            kwargs["result_path"].write_text(
                json.dumps(
                    {
                        "mode": "developer",
                        "run_id": kwargs["run_id"],
                        "log_path": str(kwargs["log_path"]),
                        "outcome": "succeeded",
                    }
                ),
                encoding="utf-8",
            )
            return 0

        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(
            os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False
        ), mock.patch.object(command, "BUILD_ROOT", build_root), mock.patch.object(
            command, "_install_host_tools"
        ), mock.patch.object(command.deploy, "execute_developer_deployment", side_effect=deploy_success):
            self.assertEqual(command.main(self._command_args()), 0)

        result = json.loads((state / "mkchad" / "deploy" / "latest-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["outcome"], "succeeded")
        self.assertEqual(list(build_root.glob("run-*")), [])

    def test_cleanup_interruption_after_verified_deploy_does_not_replace_its_result(self):
        command = load_developer_command()
        state = self.root / "state"
        build_root = self.root / "container-tools-runtime-boundary"

        def deploy_success(*args, **kwargs):
            kwargs["result_path"].write_text(
                json.dumps(
                    {
                        "mode": "developer",
                        "run_id": kwargs["run_id"],
                        "log_path": str(kwargs["log_path"]),
                        "outcome": "succeeded",
                    }
                ),
                encoding="utf-8",
            )
            return 0

        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(
            os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False
        ), mock.patch.object(command, "BUILD_ROOT", build_root), mock.patch.object(
            command, "_install_host_tools"
        ), mock.patch.object(command.deploy, "execute_developer_deployment", side_effect=deploy_success), mock.patch.object(
            command.shutil, "rmtree", side_effect=KeyboardInterrupt
        ) as cleanup:
            self.assertEqual(command.main(self._command_args()), 0)

        cleanup.assert_called_once()
        result = json.loads((state / "mkchad" / "deploy" / "latest-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["outcome"], "succeeded")
        self.assertEqual(len(list(build_root.glob("run-*"))), 1)

    def test_public_command_cleans_run_after_matching_deployment_failure(self):
        command = load_developer_command()
        state = self.root / "state"
        build_root = self.root / "container-tools-runtime-boundary"

        def deploy_failure(*args, **kwargs):
            kwargs["result_path"].write_text(
                json.dumps(
                    {
                        "mode": "developer",
                        "run_id": kwargs["run_id"],
                        "log_path": str(kwargs["log_path"]),
                        "outcome": "failed",
                    }
                ),
                encoding="utf-8",
            )
            return 2

        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(
            os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False
        ), mock.patch.object(command, "BUILD_ROOT", build_root), mock.patch.object(
            command, "_install_host_tools"
        ), mock.patch.object(command.deploy, "execute_developer_deployment", side_effect=deploy_failure):
            self.assertEqual(command.main(self._command_args()), 2)

        result = json.loads((state / "mkchad" / "deploy" / "latest-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["outcome"], "failed")
        self.assertEqual(list(build_root.glob("run-*")), [])

    def test_global_build_lock_blocks_distinct_state_roots_with_a_result(self):
        command = load_developer_command()
        build_root = self.root / "container-tools-runtime-boundary"
        state = self.root / "other-state"

        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.object(
            command, "BUILD_ROOT", build_root
        ), command._build_root_lock(), mock.patch.dict(
            os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False
        ):
            self.assertEqual(command.main(self._command_args()), 2)

        result = json.loads((state / "mkchad" / "deploy" / "latest-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["outcome"], "failed")
        self.assertIn("build-contention", result["diagnostic"])

    def test_public_command_publishes_final_wait_cleanup_failure(self):
        command = load_developer_command()
        state = self.root / "state"
        build_root = self.root / "container-tools-runtime-boundary"

        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(
            os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False
        ), mock.patch.object(command, "BUILD_ROOT", build_root), mock.patch.object(
            command, "_install_host_tools", side_effect=command.deploy.DeploymentError("process-group cleanup did not complete")
        ), mock.patch.object(
            command.deploy, "execute_developer_deployment", side_effect=lambda *_args, **kwargs: kwargs["installer"](self.tools, self._commit_value(self.tools), self.root / "staging")
        ):
            self.assertEqual(command.main(self._command_args()), 2)

        result = json.loads((state / "mkchad" / "deploy" / "latest-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["outcome"], "failed")
        self.assertIn("command-cleanup", result["diagnostic"])

    def test_capture_replaces_malformed_subprocess_output(self):
        result = self.deploy._capture(
            [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'\\xff'); sys.stderr.buffer.write(b'\\xfe')"]
        )

        self.assertEqual(result.stdout, "\ufffd")
        self.assertEqual(result.stderr, "\ufffd")

    def test_capture_retains_normal_stdout_and_stderr_channels(self):
        result = self.deploy._capture(
            [sys.executable, "-c", "import sys; print('standard'); print('error', file=sys.stderr)"]
        )

        self.assertEqual(result.stdout, "standard\n")
        self.assertEqual(result.stderr, "error\n")

    def test_capture_rejects_output_overflow(self):
        with self.assertRaisesRegex(self.deploy.DeploymentError, "stdout output exceeded"):
            self.deploy._capture(
                [sys.executable, "-c", f"import sys; sys.stdout.write('x' * {self.deploy.CAPTURE_LIMIT + 1})"]
            )

    def test_build_rejects_cmake_failure(self):
        command = load_developer_command()
        command.BUILD_ROOT.mkdir(parents=True, exist_ok=True)
        source_commit = self._commit_value(self.tools)
        with tempfile.TemporaryDirectory(prefix="mkchad-develop-build-", dir="/tmp/mkchad-v1/container-tools-runtime-boundary") as temporary, mock.patch.object(
            command.deploy, "_native_architecture", return_value="x86_64"
        ), mock.patch.object(command.deploy.shutil, "which", return_value="/usr/bin/tool"), mock.patch.object(
            command.deploy, "_capture", return_value=subprocess.CompletedProcess([], 1, stdout="", stderr="failed\n")
        ):
            with self.assertRaisesRegex(command.deploy.DeploymentError, "CMake configure failed"):
                command._install_host_tools(self.tools, source_commit, pathlib.Path(temporary))

    def test_build_rejects_malformed_or_mismatched_compiled_identity(self):
        command = load_developer_command()
        command.BUILD_ROOT.mkdir(parents=True, exist_ok=True)
        source_commit = self._commit_value(self.tools)
        identities = ("not-json", json.dumps({"product_version": "1.0.0-dev", "source_commit": "0" * 40, "architecture": self.deploy._native_architecture(), "mount_plan_grammar": "ct-mount-plan-v1"}))
        for identity in identities:
            responses = [subprocess.CompletedProcess([], 0, stdout="", stderr="")] * 4 + [subprocess.CompletedProcess([], 0, stdout=identity, stderr="")]
            with self.subTest(identity=identity), tempfile.TemporaryDirectory(prefix="mkchad-develop-build-", dir="/tmp/mkchad-v1/container-tools-runtime-boundary") as temporary, mock.patch.object(
                command.deploy, "_native_architecture", return_value="x86_64"
            ), mock.patch.object(
                command.deploy.shutil, "which", return_value="/usr/bin/tool"
            ), mock.patch.object(command.deploy, "_capture", side_effect=responses):
                with self.assertRaises(command.deploy.DeploymentError):
                    command._install_host_tools(self.tools, source_commit, pathlib.Path(temporary))

    def test_build_output_is_redacted_and_emitted_once_per_destination(self):
        command = load_developer_command()
        command.BUILD_ROOT.mkdir(parents=True, exist_ok=True)
        source_commit = self._commit_value(self.tools)
        terminal = io.StringIO()
        log = io.StringIO()
        calls = 0

        def build(argv, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                return subprocess.CompletedProcess(argv, 0, stdout="token=secret\n", stderr="password=secret\n")
            if calls == 5:
                identity = {"product_version": "1.0.0-dev", "source_commit": source_commit, "architecture": self.deploy._native_architecture(), "mount_plan_grammar": "ct-mount-plan-v1"}
                return subprocess.CompletedProcess(argv, 0, stdout=json.dumps(identity), stderr="")
            return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

        with tempfile.TemporaryDirectory(prefix="mkchad-develop-build-", dir="/tmp/mkchad-v1/container-tools-runtime-boundary") as temporary, contextlib.redirect_stdout(command._StreamLog(terminal, log)), contextlib.redirect_stderr(command._StreamLog(terminal, log)), mock.patch.object(
            command.deploy, "_native_architecture", return_value="x86_64"
        ), mock.patch.object(
            command.deploy.shutil, "which", return_value="/usr/bin/tool"
        ), mock.patch.object(command.deploy, "_capture", side_effect=build):
            command._install_host_tools(self.tools, source_commit, pathlib.Path(temporary), log)

        expected = "token=<redacted>\npassword=<redacted>\n"
        self.assertEqual(terminal.getvalue(), expected)
        self.assertEqual(log.getvalue(), expected)

    def test_bounded_capture_terminates_timeout_descendants(self):
        """Kill a SIGTERM-ignoring descendant after its leader exits on SIGTERM."""
        marker = self.root / "timeout-descendant-marker"
        started = self.root / "timeout-descendant-started"
        release = self.root / "timeout-descendant-release"
        descendant = self.root / "ignore-term.py"
        descendant.write_text(
            "import pathlib, signal, sys, time\n"
            "marker = pathlib.Path(sys.argv[1])\n"
            "started = pathlib.Path(sys.argv[2])\n"
            "release = pathlib.Path(sys.argv[3])\n"
            "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
            "started.write_text('started')\n"
            "while not release.exists():\n"
            "    time.sleep(0.01)\n"
            "marker.write_text('survived')\n",
            encoding="ascii",
        )
        script = self.root / "spawn-descendant.py"
        script.write_text(
            "import pathlib, subprocess, sys, time\n"
            "marker = pathlib.Path(sys.argv[1])\n"
            "started = pathlib.Path(sys.argv[2])\n"
            "release = pathlib.Path(sys.argv[3])\n"
            "descendant = pathlib.Path(sys.argv[4])\n"
            "subprocess.Popen([sys.executable, str(descendant), str(marker), str(started), str(release)])\n"
            "time.sleep(60)\n",
            encoding="ascii",
        )

        with self.assertRaisesRegex(self.deploy.DeploymentError, "timed out"):
            self.deploy._capture([sys.executable, str(script), str(marker), str(started), str(release), str(descendant)], timeout=0.5)
        self.assertTrue(started.exists())
        release.write_text("release", encoding="ascii")
        time.sleep(0.5)
        self.assertFalse(marker.exists())

    def test_timeout_closes_pipes_held_by_an_escaped_descendant(self):
        """Return promptly without signaling a detached descendant retaining stdout/stderr."""
        started = self.root / "escaped-descendant-started"
        release = self.root / "escaped-descendant-release"
        completed = self.root / "escaped-descendant-completed"
        descendant = self.root / "escaped-descendant.py"
        descendant.write_text(
            "import os, pathlib, sys, time\n"
            "started = pathlib.Path(sys.argv[1])\n"
            "release = pathlib.Path(sys.argv[2])\n"
            "completed = pathlib.Path(sys.argv[3])\n"
            "started.write_text(f'{os.getpid()} {os.getsid(0)}')\n"
            "while not release.exists():\n"
            "    time.sleep(0.01)\n"
            "completed.write_text('released')\n",
            encoding="ascii",
        )
        leader = self.root / "spawn-escaped-descendant.py"
        leader.write_text(
            "import pathlib, subprocess, sys, time\n"
            "started = pathlib.Path(sys.argv[1])\n"
            "subprocess.Popen([sys.executable, sys.argv[2], sys.argv[1], sys.argv[3], sys.argv[4]], start_new_session=True)\n"
            "while not started.exists():\n"
            "    time.sleep(0.01)\n"
            "time.sleep(60)\n",
            encoding="ascii",
        )
        probe = (
            "import importlib.util, pathlib, sys, time\n"
            "spec = importlib.util.spec_from_file_location('mkchad_deploy', sys.argv[1])\n"
            "module = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(module)\n"
            "started, leader, descendant, release, completed = sys.argv[2:]\n"
            "began = time.monotonic()\n"
            "try:\n"
            "    module._capture([sys.executable, leader, started, descendant, release, completed], timeout=0.25)\n"
            "except module.DeploymentError:\n"
            "    print(time.monotonic() - began)\n"
            "else:\n"
            "    raise AssertionError('capture unexpectedly completed')\n"
        )
        try:
            result = subprocess.run(
                [
                    sys.executable, "-c", probe, str(ROOT / "deploy/mkchad_deploy.py"),
                    str(started), str(leader), str(descendant), str(release), str(completed),
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=3,
            )
            self.assertLess(float(result.stdout), 2)
            pid, session = started.read_text(encoding="ascii").split()
            self.assertEqual(pid, session)
            release.write_text("release", encoding="ascii")
            deadline = time.monotonic() + 2
            while not completed.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(completed.exists())
        finally:
            release.touch()

    def test_termination_keeps_the_exited_leader_unreaped_until_group_kill(self):
        """Retain the leader PID as the process-group identity anchor through SIGKILL."""
        process = mock.Mock(pid=12345, returncode=None)
        events = []

        def killpg(pid, signum):
            events.append(("killpg", pid, signum))

        def waitid(kind, pid, options):
            events.append(("waitid", kind, pid, options))
            return object()

        def wait(timeout):
            events.append(("wait", timeout))

        process.wait.side_effect = wait
        with mock.patch.object(self.deploy.os, "killpg", side_effect=killpg), mock.patch.object(
            self.deploy.os, "waitid", side_effect=waitid
        ):
            self.deploy._terminate_group(process)

        self.assertEqual(
            events,
            [
                ("killpg", process.pid, self.deploy.signal.SIGTERM),
                ("waitid", self.deploy.os.P_PID, process.pid, self.deploy.os.WEXITED | self.deploy.os.WNOHANG | self.deploy.os.WNOWAIT),
                ("killpg", process.pid, self.deploy.signal.SIGKILL),
                ("wait", 5),
            ],
        )

    def test_termination_reports_an_unreaped_group_without_resignaling(self):
        process = mock.Mock(pid=12345, returncode=None)
        process.wait.side_effect = subprocess.TimeoutExpired([], 5)
        events = []

        def killpg(pid, signum):
            events.append((pid, signum))

        with mock.patch.object(self.deploy.os, "killpg", side_effect=killpg), mock.patch.object(
            self.deploy.os, "waitid", return_value=object()
        ):
            with self.assertRaisesRegex(self.deploy.DeploymentError, "cleanup did not complete"):
                self.deploy._terminate_group(process)

        self.assertEqual(events, [(process.pid, self.deploy.signal.SIGTERM), (process.pid, self.deploy.signal.SIGKILL)])

    def test_termination_does_not_signal_when_the_leader_was_reaped_elsewhere(self):
        process = mock.Mock(pid=12345, returncode=None)

        with mock.patch.object(self.deploy.os, "killpg") as killpg, mock.patch.object(
            self.deploy.os, "waitid", side_effect=ChildProcessError
        ):
            self.deploy._terminate_group(process)

        killpg.assert_called_once_with(process.pid, self.deploy.signal.SIGTERM)

    def test_public_command_cleans_failed_or_timed_out_build_and_publishes_failure(self):
        command = load_developer_command()
        state = self.root / "state"
        build_parent = self.root / "container-tools-runtime-boundary"

        for build, category in (
            (subprocess.CompletedProcess([], 78, stdout="", stderr="build failed\n"), "cmake-configure"),
            (command.deploy.DeploymentError("command timed out after 1 seconds: cmake"), "command-timeout"),
        ):
            capture = command.deploy._capture

            def fail_build(argv, **kwargs):
                if pathlib.Path(argv[0]).name == "cmake":
                    if isinstance(build, Exception):
                        raise build
                    return build
                return capture(argv, **kwargs)

            with self.subTest(build=type(build).__name__), mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False), mock.patch.object(
                command, "BUILD_ROOT", build_parent
            ), mock.patch.object(command.deploy, "_capture", side_effect=fail_build), mock.patch.object(
                command.deploy, "execute_developer_deployment", side_effect=lambda *_args, **kwargs: kwargs["installer"](self.tools, self._commit_value(self.tools), self.root / "staging")
            ):
                self.assertEqual(command.main(self._command_args()), 2)

            self.assertEqual([path.name for path in build_parent.iterdir()], ["build.lock"])
            result = json.loads((state / "mkchad" / "deploy" / "latest-result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["outcome"], "failed")
            self.assertIn(category, result["diagnostic"])

    def test_public_command_cleans_interrupted_build_and_publishes_interruption(self):
        command = load_developer_command()
        state = self.root / "state"
        build_parent = self.root / "container-tools-runtime-boundary"
        capture = command.deploy._capture

        def interrupt_build(argv, **kwargs):
            if pathlib.Path(argv[0]).name == "cmake":
                raise KeyboardInterrupt
            return capture(argv, **kwargs)

        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False), mock.patch.object(
            command, "BUILD_ROOT", build_parent
        ), mock.patch.object(command.deploy, "_capture", side_effect=interrupt_build), mock.patch.object(
            command.deploy, "execute_developer_deployment", side_effect=lambda *_args, **kwargs: kwargs["installer"](self.tools, self._commit_value(self.tools), self.root / "staging")
        ):
            self.assertEqual(command.main(self._command_args()), 2)

        self.assertEqual([path.name for path in build_parent.iterdir()], ["build.lock"])
        result = json.loads((state / "mkchad" / "deploy" / "latest-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["outcome"], "interrupted")

    def test_public_command_publishes_a_field_complete_fallback_for_os_errors(self):
        command = load_developer_command()
        state = self.root / "state"

        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False), mock.patch.object(
            command.deploy, "execute_developer_deployment", side_effect=OSError("preflight unavailable")
        ):
            with mock.patch.object(command, "_install_host_tools"):
                self.assertEqual(command.main(self._command_args()), 2)

        result = json.loads((state / "mkchad" / "deploy" / "latest-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["mode"], "developer")
        self.assertEqual(result["outcome"], "failed")
        self.assertEqual(result["phase"], "preflight")
        self.assertEqual(result["failed_step"], "developer-admission")
        self.assertEqual(result["image"], {"choice": "install", "supplied_sha256": None, "active_sha256": None, "decision": "unavailable"})
        self.assertIn("deployment-failure", result["diagnostic"])

    def test_public_source_admission_failure_is_actionable_and_logged_once(self):
        command = load_developer_command()
        state = self.root / "state"
        terminal = io.StringIO()
        build = self.tools / "build"
        build.mkdir()
        (build / "CMakeCache.txt").write_text("generated\n", encoding="ascii")

        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(
            os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False
        ), mock.patch.object(command, "BUILD_ROOT", self.root / "build-root"), contextlib.redirect_stderr(terminal):
            self.assertEqual(command.main(self._command_args()), 2)

        result = json.loads((state / "mkchad" / "deploy" / "latest-result.json").read_text(encoding="utf-8"))
        log = pathlib.Path(result["log_path"]).read_text(encoding="utf-8")
        self.assertIn("source-admission", result["diagnostic"])
        self.assertIn("component source tree is dirty", result["diagnostic"])
        self.assertIn("affected: component=container_tools", result["diagnostic"])
        self.assertNotIn("cmake-install", result["diagnostic"])
        self.assertEqual(terminal.getvalue().count("mkchad-develop:"), 1)
        self.assertEqual(log.count("mkchad-develop:"), 1)

    def test_developer_diagnostic_names_build_phase_and_retained_log(self):
        command = load_developer_command()

        diagnostic = command._diagnostic(
            "container-tools build", "cmake-build", "repair the build prerequisites and rerun",
            pathlib.Path("/tmp/mkchad-v1/run.log"),
        )

        self.assertEqual(
            diagnostic,
            "container-tools build: cmake-build: repair the build prerequisites and rerun; "
            "inspect log: /tmp/mkchad-v1/run.log",
        )

    def test_developer_result_rejection_reports_safe_binding_categories(self):
        command = load_developer_command()
        with tempfile.TemporaryDirectory(prefix="developer-result-", dir="/tmp/mkchad-v1") as temporary:
            result_path = pathlib.Path(temporary) / "result.json"
            log_path = pathlib.Path(temporary) / "run.log"
            expected = {
                "mode": "developer",
                "run_id": "run-1",
                "log_path": str(log_path),
                "outcome": "failed",
                "diagnostic": "failed",
            }
            cases = (
                (None, 2, "missing"),
                ({"mode": "other"}, 2, "schema-invalid"),
                ({**expected, "run_id": "run-2"}, 2, "run-binding-mismatch"),
                ({**expected, "log_path": "/tmp/other.log"}, 2, "log-binding-mismatch"),
                ({**expected, "outcome": "succeeded"}, 2, "status-outcome-mismatch"),
            )
            for document, status, issue in cases:
                with self.subTest(issue=issue):
                    result_path.unlink(missing_ok=True)
                    if document is not None:
                        result_path.write_text(json.dumps(document), encoding="utf-8")
                    self.assertEqual(command._child_result_issue(result_path, "run-1", log_path, status), issue)

    def test_public_command_publishes_an_interrupted_fallback(self):
        command = load_developer_command()
        state = self.root / "state"
        build_root = self.root / "container-tools-runtime-boundary"

        with mock.patch.object(command.pathlib.Path, "cwd", return_value=self.workspace), mock.patch.dict(os.environ, {"HOME": str(self.root / "home"), "XDG_STATE_HOME": str(state)}, clear=False), mock.patch.object(
            command, "BUILD_ROOT", build_root
        ), mock.patch.object(
            command.deploy, "execute_developer_deployment", side_effect=KeyboardInterrupt
        ):
            with mock.patch.object(command, "_install_host_tools"):
                self.assertEqual(command.main(self._command_args()), 2)

        result = json.loads((state / "mkchad" / "deploy" / "latest-result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["outcome"], "interrupted")
        self.assertEqual(result["failed_step"], "developer-admission")
        self.assertIn("interrupted", result["diagnostic"])
        self.assertEqual(list(build_root.glob("run-*")), [])


if __name__ == "__main__":
    unittest.main()
