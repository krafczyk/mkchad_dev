"""Prepare and install the developer-selected native v2 prefix, without startup.

The developer command opts into this step by selecting opencode-runtime or using
--install-runtime, and requires a workspace selection file. Clean committed local
OpenCode identity is recorded; controls/configuration inputs are snapshotted before mutation.
Public release archives are staged and digest-checked; controls reuse their
committed built artifact. Installation invokes ordinary Node/npm in the selected
container with scripts disabled. It never starts OpenCode or migrates sessions.
"""
from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import urllib.request


def _sha(path: Path) -> str:
    """Hash one public installed artifact without evaluating its code."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


class RuntimePlan:
    """Own one frozen developer native-prefix selection and its public evidence.

    Construction reads selection/Git metadata only. stage/prepare use the caller's
    disposable directory; install mutates only the ordinary container npm prefix.
    Source/package failures raise OSError for the deployer's normal failure result.
    """

    def __init__(self, workspace: Path, inspect_child):
        """Read the local selection and clean source identities without mutation.

        workspace is the parent checkout; inspect_child(path, name) returns a
        clean commit ID or raises its ordinary source-admission error. OSError
        reports unsupported architecture or artifact/source mismatch; malformed
        JSON/fields are normalized by select(). No package code is executed.
        """
        self.selection = json.loads((workspace / 'deploy/opencode-runtime.json').read_text())
        if self.selection['architecture'] != os.uname().machine:
            raise OSError('native runtime selection is unavailable for this architecture')
        self.inspect_child = inspect_child
        self.sources = {name: workspace / name for name in ('opencode', 'opencode-project-reload', 'config_files')}
        self.commits = {name: inspect_child(path, name) for name, path in self.sources.items()}
        for name, key in (('opencode', 'opencode'), ('opencode-project-reload', 'controls')):
            if self.commits[name] != self.selection[key]['source_commit']:
                raise OSError('native runtime source and selected artifact differ: ' + name)
        self.snapshots = {}
        self.packages = []
        self.state = 'pending'

    def stage(self, staging: Path, stage_source):
        """Snapshot needed helper/controls inputs and recheck all three source heads.

        OpenCode's binary is already bound to its recorded source commit and
        archive digest; its unused source worktree need not be copied again.
        """
        for name in ('opencode-project-reload', 'config_files'):
            path = self.sources[name]
            component = {'name': 'runtime-' + name, 'commit': self.commits[name]}
            self.snapshots[name] = stage_source(component, staging, path)[1]
        for name, path in self.sources.items():
            if self.inspect_child(path, name) != self.commits[name]:
                raise OSError('native runtime source changed while staging: ' + name)

    def prefix(self, roots: dict) -> Path:
        """Return the host prefix bound by the maintained persistent launcher."""
        return roots['home'] / '.local/share/msk_containers/npm-global' / self.selection['prefix_key']

    def compliant(self, roots: dict) -> bool:
        """Inspect public package metadata/bytes, without opening a session database."""
        modules = self.prefix(roots) / 'lib/node_modules'
        try:
            return (
                json.loads((modules / 'opencode-ai/package.json').read_text())['version'] == self.selection['version']
                and _sha(modules / 'opencode-ai/bin/opencode') == self.selection['opencode']['binary_sha256']
                and _sha(modules / 'opencode-project-reload/dist/tui.js') == self.selection['controls']['entry_sha256']
                and json.loads((modules / 'opencode-codex-usage/package.json').read_text())['version'] == self.selection['usage']['version']
                and (modules / 'opencode-codex-usage/opencode2-plugin/index.js').is_file()
                and (modules / 'opencode-codex-usage/opencode2-tui-plugin/index.js').is_file()
            )
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def prepare(self, staging: Path):
        """Stage only selected public archives and the exact local controls tarball.

        Public HTTP reads have a finite socket timeout and per-archive deadline.
        No installed prefix is changed.
        """
        root = staging / 'native-packages'
        root.mkdir()
        self.state = 'preparing'
        for key in ('opencode', 'usage'):
            destination = root / (key + '.tgz')
            digest = hashlib.sha256() if key == 'opencode' else hashlib.sha512()
            deadline = time.monotonic() + 180
            with urllib.request.urlopen(self.selection[key]['url'], timeout=30) as source, destination.open('wb') as target:
                while True:
                    if time.monotonic() >= deadline:
                        raise OSError('native package download deadline: ' + key)
                    block = source.read1(1024 * 1024)
                    if not block:
                        break
                    digest.update(block)
                    target.write(block)
            actual = digest.hexdigest() if key == 'opencode' else 'sha512-' + base64.b64encode(digest.digest()).decode()
            expected = self.selection[key]['sha256' if key == 'opencode' else 'integrity']
            if actual != expected:
                raise OSError('selected native package digest differs: ' + key)
            self.packages.append(destination)
        helper = self.snapshots['config_files'] / 'scripts/prepare_opencode_v2_controls.py'
        spec = importlib.util.spec_from_file_location('developer_controls_package', helper)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if module.REVISION != self.selection['controls']['source_commit'] or module.ENTRY_SHA256 != self.selection['controls']['entry_sha256']:
            raise OSError('controls preparation helper and selected runtime differ')
        prepared = module.prepare(self.snapshots['opencode-project-reload'], root / 'controls')
        self.packages.append(Path(prepared['artifact']))
        self.state = 'prepared'

    def install(self, roots: dict, capture):
        """Install local archives through Node/npm in the real selected container.

        The caller holds the deployment/lifecycle lock and has proved inactivity
        for mutation. Capture bounds the subprocess and redacts its retained log.
        This step deliberately never invokes the OpenCode executable.
        """
        self._container(roots, capture, install=True)
        self.state = 'installed'

    def verify(self, roots: dict, capture):
        """Verify the image's actual Node/prefix selection and installed bytes.

        Runs only a Node metadata probe through the ordinary host launcher; no
        OpenCode process, provider request or database access occurs. A matching
        host prefix alone cannot qualify an image using another Node major.
        """
        self._container(roots, capture, install=False)
        if not self.compliant(roots):
            self.state = 'failed'
            raise OSError('native runtime prefix does not match the selected packages')

    def _container(self, roots: dict, capture, *, install: bool):
        """Use the same image/bootstrap and ABI checks for install and verify."""
        script = (
            'set -euo pipefail; '
            'test "$(node -p "process.platform + \'-\' + process.arch + \'-node\' + process.versions.node.split(\'.\')[0]")" = ' + self.selection['prefix_key'] + '; '
            'test "${NPM_CONFIG_PREFIX:-}" = /opt/msk/npm-global/' + self.selection['prefix_key']
        )
        if install:
            script += '; exec npm install --global --ignore-scripts --no-audit --no-fund "$@"'
        launcher = roots['home'] / '.local/bin/nvim_shell'
        image = Path(os.environ.get('NVIM_CONTAINER_DIR', roots['home'] / 'containers')) / 'neovim.sif'
        result = capture([str(launcher), '-c', script, 'mkchad-develop-runtime', *(map(str, self.packages) if install else ())],
                         env={**os.environ, 'NVIM_CONT_LOCATION': str(image)}, timeout=300 if install else 40)
        sys.stdout.write(result.stdout)
        sys.stderr.write(result.stderr)
        if result.returncode:
            self.state = 'failed'
            raise OSError('native prefix package installation failed' if install else 'native image Node/prefix verification failed')

    def evidence(self) -> dict:
        """Return package/source selections and state, containing no credentials."""
        return {'state': self.state, 'version': self.selection['version'], 'prefix_key': self.selection['prefix_key'],
                'source_commits': self.commits, 'selection': self.selection, 'starts_server': False, 'migrates_sessions': False}


def select(workspace: Path, inspect_child) -> RuntimePlan | None:
    """Return a native-prefix plan when this developer workspace declares one.

    A missing declaration retains the legacy checkout-only workflow. Malformed
    declarations and source mismatches fail rather than silently skipping v2.
    """
    if not (workspace / 'deploy/opencode-runtime.json').exists():
        return None
    try:
        return RuntimePlan(workspace, inspect_child)
    except (ValueError, KeyError, TypeError) as error:
        raise OSError('native runtime selection is malformed') from error
