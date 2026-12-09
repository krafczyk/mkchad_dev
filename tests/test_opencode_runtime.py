"""Developer-prefix selection, staging and lifecycle integration without network."""
import base64
import hashlib
import io
import json
import os
import pathlib
import shutil
import subprocess
import unittest
from unittest import mock

from tests import test_mkchad_develop as fixtures


class NativeRuntimeTests(unittest.TestCase):
    """Exercise the new package step with real local Git sources and fake HTTP/runtime."""

    def setUp(self):
        self.fixture = fixtures.DeveloperWorkspaceTests('test_local_snapshots_reach_the_regular_checkout_procedure')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.command = fixtures.load_developer_command()
        self.module = self.command.opencode_runtime
        f = self.fixture
        self.body = {'opencode': b'public-core-tarball', 'usage': b'public-usage-tarball'}
        self.binary = b'fixture native executable'
        self.control = b'fixture built controls'
        for name in ('opencode', 'opencode-project-reload'):
            f._init(f.workspace / name, {'README': name})
        controls_commit = f._commit_value(f.workspace / 'opencode-project-reload')
        controls_hash = hashlib.sha256(self.control).hexdigest()
        helper = (
            'from pathlib import Path\n'
            f'REVISION = {controls_commit!r}\nENTRY_SHA256 = {controls_hash!r}\n'
            'def prepare(repository, output):\n'
            ' output.mkdir()\n path = output / "controls.tgz"\n path.write_bytes(b"fixture controls archive")\n'
            ' return {"artifact": str(path)}\n'
        )
        f._init(f.workspace / 'config_files', {'scripts/prepare_opencode_v2_controls.py': helper})
        self.selection = {
            'architecture': os.uname().machine, 'prefix_key': 'linux-x64-node24', 'version': '2.0.26-mkchad.1',
            'opencode': {'source_commit': f._commit_value(f.workspace / 'opencode'), 'url': 'https://fixture.invalid/opencode',
                         'sha256': hashlib.sha256(self.body['opencode']).hexdigest(), 'binary_sha256': hashlib.sha256(self.binary).hexdigest()},
            'controls': {'source_commit': controls_commit, 'entry_sha256': controls_hash},
            'usage': {'version': '2.2.2', 'url': 'https://fixture.invalid/usage',
                      'integrity': 'sha512-' + base64.b64encode(hashlib.sha512(self.body['usage']).digest()).decode()},
        }
        (f.workspace / 'deploy').mkdir()
        self.selection_file = f.workspace / 'deploy/opencode-runtime.json'
        self.selection_file.write_text(json.dumps(self.selection))
        self.plan = self.module.select(f.workspace, f.deploy._developer_child)
        self.home = f.root / 'home'
        self.environment = {'HOME': str(self.home), 'XDG_CONFIG_HOME': str(f.root / 'config'),
                            'XDG_DATA_HOME': str(f.root / 'data'), 'XDG_STATE_HOME': str(f.root / 'state'),
                            'NVIM_CONTAINER_DIR': str(self.home / 'containers')}

    def _http(self, url, **kwargs):
        return io.BytesIO(self.body[url.rsplit('/', 1)[-1]])

    def _install_fixture(self):
        """Emulate npm's public package files without invoking a model or container."""
        modules = self.plan.prefix({'home': self.home}) / 'lib/node_modules'
        files = {'opencode-ai/package.json': json.dumps({'version': self.selection['version']}).encode(),
                 'opencode-ai/bin/opencode': self.binary, 'opencode-project-reload/dist/tui.js': self.control,
                 'opencode-codex-usage/package.json': b'{"version":"2.2.2"}',
                 'opencode-codex-usage/opencode2-plugin/index.js': b'',
                 'opencode-codex-usage/opencode2-tui-plugin/index.js': b''}
        for name, value in files.items():
            file = modules / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(value)

    def _deploy(self, *, active=False, fail_install=False, fail_probe=False, public=False, install_runtime=False, components=None):
        f = self.fixture
        image = f.root / 'image.sif'
        image.write_bytes(b'image')
        if active:
            lifecycle = self.home / '.local/bin/mkchad-opencode-server'
            lifecycle.parent.mkdir(parents=True, exist_ok=True)
            lifecycle.write_text('#!/bin/sh\n')
            lifecycle.chmod(0o700)

        real_capture = f.deploy._capture
        def capture(command, **kwargs):
            if pathlib.Path(command[0]).name == 'mkchad-opencode-server' and command[-2:] == ['status', '--json']:
                return subprocess.CompletedProcess(command, 0, json.dumps({'schema': 1, 'ok': True, 'command': 'status', 'status': 'healthy' if active else 'inactive'}), '')
            if pathlib.Path(command[0]).name != 'nvim_shell':
                return real_capture(command, **kwargs)
            if 'exec npm install' not in command[2]:
                self.probe_command = command
                return subprocess.CompletedProcess(command, 1 if fail_probe else 0, '', '')
            self.install_command = command
            if not fail_install:
                self._install_fixture()
            return subprocess.CompletedProcess(command, 1 if fail_install else 0, '', 'fixture npm failure' if fail_install else '')

        self.result_path = f.root / 'runtime-result.json'
        with mock.patch.dict(os.environ, self.environment, clear=False), mock.patch.object(f.deploy, '_runtime_image'), mock.patch.object(f.deploy, '_run_action'), mock.patch.object(f.deploy, '_host_tool_mismatches', return_value={'msk_containers': None, 'opencode-db': None}), mock.patch.object(f.deploy, '_active_image_digest', return_value=hashlib.sha256(b'image').hexdigest()), mock.patch.object(f.deploy, '_capture', side_effect=capture), mock.patch.object(self.module.urllib.request, 'urlopen', side_effect=self._http):
            if public:
                self.result_path = f.root / 'state/mkchad/deploy/latest-result.json'
                arguments = ['--image', str(image)] if components is None or 'msk_containers' in components else []
                if components is not None:
                    arguments.extend(['--install-component', ','.join(components)])
                if install_runtime:
                    arguments.append('--install-runtime')
                with mock.patch.object(self.command.pathlib.Path, 'cwd', return_value=f.workspace), mock.patch.object(self.command, 'BUILD_ROOT', f.root / 'build-root'), mock.patch.object(self.command, '_install_host_tools'), mock.patch.object(self.command.deploy, 'execute_developer_deployment', side_effect=f.deploy.execute_developer_deployment):
                    return self.command.main(arguments)
            return f.deploy.execute_developer_deployment(f.workspace, image, runtime_plan=self.plan,
                log_path=f.root / 'runtime.log', result_path=self.result_path,
                run_id='123e4567-e89b-12d3-a456-426614174000', **f._package_kwargs())

    def test_public_default_preserves_newer_packages_despite_stale_artifact_selection(self):
        """An unrelated source/artifact mismatch must not downgrade a development runtime."""
        self._install_fixture()
        modules = self.plan.prefix({'home': self.home}) / 'lib/node_modules'
        manifest = modules / 'opencode-ai/package.json'
        manifest.write_text('{"version":"2.0.26-mkchad.3"}')
        before = {path.relative_to(modules): path.read_bytes() for path in modules.rglob('*') if path.is_file()}
        self.selection['opencode']['source_commit'] = '0' * 40
        self.selection_file.write_text(json.dumps(self.selection))
        with mock.patch.object(self.module, 'select', side_effect=AssertionError('default read runtime selection')):
            self.assertEqual(self._deploy(public=True), 0)
        result = json.loads(self.result_path.read_text())
        self.assertEqual(result['outcome'], 'succeeded')
        self.assertNotIn('runtime', result)
        self.assertFalse(hasattr(self, 'install_command'))
        self.assertFalse(hasattr(self, 'probe_command'))
        self.assertEqual(before, {path.relative_to(modules): path.read_bytes() for path in modules.rglob('*') if path.is_file()})

    def test_public_default_ignores_malformed_runtime_selection(self):
        """Package configuration is outside the default checkout/image deployment."""
        self.selection_file.write_text('{')
        self.assertEqual(self._deploy(public=True), 0)
        self.assertFalse(hasattr(self, 'install_command'))

    def test_public_explicit_option_installs_selected_packages(self):
        """The public opt-in reaches the real package stage and result evidence."""
        self.assertEqual(self._deploy(public=True, install_runtime=True), 0)
        result = json.loads(self.result_path.read_text())
        self.assertEqual(result['runtime']['state'], 'verified')
        self.assertEqual(len(self.install_command[4:]), 3)

    def test_public_explicit_option_requires_a_selection(self):
        """Never silently omit requested runtime installation when no selection exists."""
        self.selection_file.unlink()
        self.assertEqual(self._deploy(public=True, install_runtime=True), 2)
        result = json.loads(self.result_path.read_text())
        self.assertIn('runtime-selection', result['diagnostic'])
        self.assertIn('deploy/opencode-runtime.json', result['diagnostic'])
        self.assertFalse((self.fixture.root / 'config/mkchad').exists())
        self.assertFalse(hasattr(self, 'install_command'))

    def _runtime_prerequisites(self):
        """Provide already-installed launchers/image without any deployable checkouts."""
        for name, body in {
            'nvim_shell': '#!/bin/sh\nexit 0\n',
            'mkchad-opencode-server': '#!/bin/sh\nprintf \'%s\\n\' \'{"schema":1,"ok":true,"command":"status","status":"inactive"}\'\n',
        }.items():
            path = self.home / '.local/bin' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body)
            path.chmod(0o755)
        directory = self.home / 'containers'
        directory.mkdir(parents=True, exist_ok=True)
        (directory / 'installed.sif').write_bytes(b'installed image')
        (directory / 'neovim.sif').symlink_to('installed.sif')

    def test_runtime_group_only_does_not_deploy_checkouts_or_require_their_sources(self):
        """Select the existing three-package group without replacing launchers/image."""
        self._runtime_prerequisites()
        for path in (self.fixture.msk, self.fixture.mkchad, self.fixture.database):
            shutil.rmtree(path)
        before = (self.home / 'containers/installed.sif').read_bytes()
        self.assertEqual(self._deploy(public=True, components=['opencode-runtime']), 0)
        result = json.loads(self.result_path.read_text())
        self.assertEqual(result['selected_components'], ['opencode-runtime'])
        self.assertEqual(result['components'], [])
        self.assertEqual(result['runtime']['state'], 'verified')
        self.assertTrue(all(item['component'] == 'opencode-runtime' for item in result['actions']))
        self.assertEqual(len(self.install_command[4:]), 3)
        self.assertFalse((self.fixture.root / 'data/mkchad/components').exists())
        self.assertFalse((self.fixture.root / 'config/mkchad').exists())
        self.assertEqual((self.home / 'containers/installed.sif').read_bytes(), before)

    def test_standalone_runtime_group_requires_installed_launcher_and_image(self):
        """Report dependency guidance before downloading packages or mutating targets."""
        with mock.patch.object(self.module.RuntimePlan, 'prepare', side_effect=AssertionError('download')):
            self.assertEqual(self._deploy(public=True, components=['opencode-runtime']), 2)
        self.assertIn('component-prerequisite', json.loads(self.result_path.read_text())['diagnostic'])
        self.assertFalse(hasattr(self, 'install_command'))

    def test_legacy_runtime_flag_adds_the_group_to_an_explicit_checkout_selection(self):
        """Keep the opt-in flag additive without restoring unselected default groups."""
        self._runtime_prerequisites()
        self.assertEqual(self._deploy(public=True, components=['mkchad'], install_runtime=True), 0)
        result = json.loads(self.result_path.read_text())
        self.assertEqual(result['selected_components'], ['mkchad', 'opencode-runtime'])
        self.assertEqual([item['name'] for item in result['components']], ['mkchad'])
        self.assertEqual(result['runtime']['state'], 'verified')
        self.assertFalse((self.fixture.root / 'data/mkchad/components/msk_containers').exists())

    def test_runtime_group_only_still_requires_inactive_service_for_package_changes(self):
        """Adding an independent utility must not bypass the package lifecycle gate."""
        self._runtime_prerequisites()
        for components in (['opencode-runtime'], ['opencode-db', 'opencode-runtime']):
            with self.subTest(components=components):
                self.assertEqual(self._deploy(public=True, components=components, active=True), 2)
                self.assertIn('lifecycle-status', json.loads(self.result_path.read_text())['diagnostic'])
                self.assertFalse(hasattr(self, 'install_command'))
                self.assertFalse((self.fixture.root / 'data/mkchad/components/opencode-db').exists())

    def test_snapshots_and_installs_selected_packages_without_starting_server(self):
        """Native packages join the ordinary isolated developer target procedure."""
        self.assertEqual(self._deploy(), 0)
        result = json.loads(self.result_path.read_text())
        self.assertEqual(result['runtime']['state'], 'verified')
        self.assertFalse(result['runtime']['starts_server'])
        self.assertFalse(result['runtime']['migrates_sessions'])
        self.assertEqual(result['runtime']['source_commits'], self.plan.commits)
        self.assertTrue(self.install_command[0].endswith('/.local/bin/nvim_shell'))
        self.assertIn('exec npm install --global --ignore-scripts', self.install_command[2])
        subprocess.run(['bash', '-n', '-c', self.install_command[2]], check=True)
        self.assertEqual(len(self.install_command[4:]), 3)

    def test_active_service_blocks_missing_native_packages_before_target_mutation(self):
        """Prefix updates obey the existing inactive-service requirement."""
        self.assertEqual(self._deploy(active=True), 2)
        self.assertFalse((self.fixture.root / 'config/mkchad').exists())
        self.assertFalse(hasattr(self, 'install_command'))

    def test_failed_package_install_is_published_as_failed_not_verified(self):
        """Keep successful checkout work but report a bounded failed package step."""
        self.assertEqual(self._deploy(fail_install=True), 2)
        result = json.loads(self.result_path.read_text())
        self.assertEqual(result['outcome'], 'failed')
        self.assertEqual(result['failed_step'], 'opencode-runtime:opencode-runtime-install')
        self.assertEqual(result['runtime']['state'], 'failed')
        self.assertTrue((self.fixture.root / 'config/mkchad/init.lua').exists())

    def test_unchanged_native_prefix_skips_download_and_install(self):
        """A compliant repeat does not reinstall packages or fetch public archives."""
        self._install_fixture()
        with mock.patch.object(self.plan, 'prepare', side_effect=AssertionError('unexpected download')):
            self.assertEqual(self._deploy(), 0)
        self.assertFalse(hasattr(self, 'install_command'))

    def _activate_compliant_image(self):
        """Make the already-deployed fixture image reusable for an active rerun."""
        directory = self.home / 'containers'
        directory.mkdir(parents=True, exist_ok=True)
        name = 'neovim_0.12.6_gabcdef0_' + hashlib.sha256(b'image').hexdigest() + '_x86_64.sif'
        (directory / name).write_bytes(b'image')
        (directory / 'neovim.sif').symlink_to(name)
        del self.install_command
        self.plan = self.module.select(self.fixture.workspace, self.fixture.deploy._developer_child)

    def test_active_compliant_repeat_remains_verify_only(self):
        """Keep the existing active-service allowance when every selected byte agrees."""
        self.assertEqual(self._deploy(), 0)
        self._activate_compliant_image()
        with mock.patch.object(self.plan, 'prepare', side_effect=AssertionError('unexpected download')):
            self.assertEqual(self._deploy(active=True), 0)
        self.assertFalse(hasattr(self, 'install_command'))

    def test_runtime_only_mismatch_blocks_an_otherwise_compliant_active_target(self):
        """The new package step cannot bypass inactivity through matching checkouts."""
        self.assertEqual(self._deploy(), 0)
        self._activate_compliant_image()
        (self.plan.prefix({'home': self.home}) / 'lib/node_modules/opencode-ai/bin/opencode').unlink()
        self.assertEqual(self._deploy(active=True), 2)
        self.assertFalse(hasattr(self, 'install_command'))

    def test_wrong_public_archive_fails_before_deployment_mutation(self):
        """Downloaded bytes must match the selected artifact before checkouts change."""
        self.body['opencode'] = b'wrong archive'
        self.assertEqual(self._deploy(), 2)
        self.assertFalse((self.fixture.root / 'config/mkchad').exists())
        self.assertFalse(hasattr(self, 'install_command'))

    def test_artifact_source_mismatch_and_dirty_source_are_refused(self):
        """Never install a release package while claiming different local source."""
        self.selection['opencode']['source_commit'] = '0' * 40
        self.selection_file.write_text(json.dumps(self.selection))
        with self.assertRaisesRegex(OSError, 'differ'):
            self.module.select(self.fixture.workspace, self.fixture.deploy._developer_child)
        self.selection['opencode']['source_commit'] = self.fixture._commit_value(self.fixture.workspace / 'opencode')
        self.selection_file.write_text(json.dumps(self.selection))
        (self.fixture.workspace / 'opencode-project-reload/uncommitted').write_text('keep')
        with self.assertRaisesRegex(self.fixture.deploy.DeploymentError, 'local work'):
            self.module.select(self.fixture.workspace, self.fixture.deploy._developer_child)

    def test_missing_selection_keeps_legacy_developer_workflow(self):
        """Old workspaces retain their ordinary four-child checkout deployment."""
        self.selection_file.unlink()
        self.assertIsNone(self.module.select(self.fixture.workspace, self.fixture.deploy._developer_child))

    def test_malformed_installed_metadata_is_not_reported_compliant(self):
        """A partial/corrupt prefix is repaired through installation, not accepted."""
        self._install_fixture()
        manifest = self.plan.prefix({'home': self.home}) / 'lib/node_modules/opencode-ai/package.json'
        manifest.write_text('null')
        self.assertFalse(self.plan.compliant({'home': self.home}))

    def test_matching_host_prefix_does_not_hide_an_incompatible_image_node(self):
        """A repeat still probes the selected image's actual Node/prefix contract."""
        self._install_fixture()
        self.assertEqual(self._deploy(fail_probe=True), 2)
        result = json.loads(self.result_path.read_text())
        self.assertEqual(result['failed_step'], 'opencode-runtime:opencode-runtime-verify')
        self.assertEqual(result['runtime']['state'], 'failed')
        self.assertFalse(hasattr(self, 'install_command'))


if __name__ == '__main__':
    unittest.main()
