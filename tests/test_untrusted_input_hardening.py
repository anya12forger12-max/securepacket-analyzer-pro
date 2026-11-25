# ruff: noqa: E402 -- imports intentionally follow the PySide6 mock
"""Regression tests for hardening data that originates outside the app."""

from __future__ import annotations

import csv
import json
import sys
import urllib.error
import zipfile
from unittest.mock import MagicMock, patch

import pytest

_mock_qt = MagicMock()
_mock_qt.QObject = type("QObject", (), {"__init__": lambda _self, *_a, **_kw: None})
_mock_qt.Signal = lambda *_a, **_kw: MagicMock()
sys.modules["PySide6"] = MagicMock()
sys.modules["PySide6.QtCore"] = _mock_qt

from src.analysis.reporting_models import Report
from src.core.backup import BackupEntry, BackupManager, BackupType
from src.core.updater import _ValidatingRedirectHandler
from src.plugins.base import PluginMetadata, PluginState
from src.plugins.loader import PluginLoader
from src.reports.exporter import ReportExporter
from src.security.manager import SecurityManager
from src.security.path_safety import contained_path, is_safe_component, is_safe_identifier
from src.workspace.manager import WorkspaceManager


def test_path_helpers_reject_traversal(tmp_path):
    assert is_safe_component("safe name.json")
    assert not is_safe_component("../evil")
    assert not is_safe_component("sub/dir")
    assert is_safe_identifier("my_plugin")
    assert not is_safe_identifier("../../evil")
    assert not is_safe_identifier("pkg.module")
    assert contained_path(tmp_path / "base", "nested/file.json") is not None
    assert contained_path(tmp_path / "base", "../../evil") is None
    assert contained_path(tmp_path / "base", "/etc/passwd") is None


def test_backup_restore_rejects_zip_slip(tmp_path):
    """A shared backup must not be able to write outside its target dir."""
    with (
        patch("src.core.backup.EventBus") as bus_cls,
        patch("src.core.backup.AppPaths") as paths_cls,
    ):
        paths_cls.config_dir.return_value = tmp_path / "config"
        paths_cls.workspaces_dir.return_value = tmp_path / "workspaces"
        paths_cls.data_dir.return_value = tmp_path / "data"
        paths_cls.plugins_dir.return_value = tmp_path / "plugins"
        bus_cls.instance.return_value = MagicMock()
        manager = BackupManager(settings=MagicMock(), security=MagicMock())

    archive = tmp_path / "evil.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("config/../../pwned.txt", "owned")

    manager._backups.append(
        BackupEntry(
            id="evil",
            name="evil",
            backup_type=BackupType.FULL,
            created_at="2026-01-01T00:00:00Z",
            file_path=str(archive),
        )
    )
    assert manager.restore_backup("evil") is False
    assert not (tmp_path / "pwned.txt").exists()


def test_imported_workspace_cannot_choose_a_traversal_name(tmp_path):
    settings = MagicMock()
    settings.get.side_effect = lambda key, default=None: default
    with patch("src.workspace.manager.AppPaths") as paths_cls:
        paths_cls.workspaces_dir.return_value = tmp_path / "workspaces"
        manager = WorkspaceManager(settings=settings)

        source = tmp_path / "shared.json"
        source.write_text(json.dumps({"name": "../../evil", "description": "shared"}))
        workspace = manager.import_workspace(source)

    assert workspace is not None
    assert "/" not in workspace.name and ".." not in workspace.name
    assert not (tmp_path / "evil.json").exists()

    bare = WorkspaceManager.__new__(WorkspaceManager)
    with pytest.raises(ValueError):
        bare._workspace_path("../../config/user_settings")


def test_plugin_loader_rejects_traversal_ids_and_entry_points(tmp_path):
    security = MagicMock()
    loader = PluginLoader(security_manager=security)
    metadata = PluginMetadata(
        id="../../evil",
        name="Evil",
        version="1.0.0",
        api_version="1.0.0",
    )
    assert loader.validate_plugin(metadata)

    plugin_dir = tmp_path / "plugin"
    plugin_dir.mkdir()
    manifest = json.dumps({"entry_point": "../../evil", "id": "safe", "name": "Safe"})
    (plugin_dir / "plugin.json").write_text(manifest)
    security.safe_file_read.return_value = manifest
    good_metadata = PluginMetadata(
        id="safe", name="Safe", version="1.0.0", api_version="1.0.0"
    )
    assert loader.load_plugin(plugin_dir, good_metadata) is None
    assert good_metadata.state == PluginState.ERROR
    assert loader.uninstall_plugin("../../evil", plugin_dir=tmp_path) is False


def test_url_validation_resolves_dns_before_allowing_update_fetches():
    manager = SecurityManager.__new__(SecurityManager)
    addresses = [(None, None, None, "", ("127.0.0.1", 80))]
    with patch("src.security.manager.socket.getaddrinfo", return_value=addresses):
        assert manager.validate_url("http://localtest.me/internal/config.json") is False
        assert manager.validate_url("http://metadata.google.internal/creds") is False


def test_update_redirects_are_revalidated():
    security = MagicMock()
    security.validate_url.return_value = False
    handler = _ValidatingRedirectHandler(security)
    with pytest.raises(urllib.error.URLError):
        handler.redirect_request(
            MagicMock(), MagicMock(), 302, "Found", {}, "http://127.0.0.1/admin"
        )
    security.validate_url.assert_called_once()


def test_csv_export_neutralises_formulas(tmp_path):
    payload = '=HYPERLINK("http://evil.test/","open")'
    report = Report(
        title="/network scan",
        sections_enabled=["hosts"],
        content={"hosts": {"hostname": payload}},
    )
    exporter = ReportExporter.__new__(ReportExporter)
    output = tmp_path / "report.csv"
    exporter.export_csv(report, output)
    with output.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    assert any(len(row) == 3 and row[2] == "'" + payload for row in rows)
    assert not any(len(row) == 3 and row[2] == payload for row in rows)
