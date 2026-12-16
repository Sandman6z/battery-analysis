"""
help_manager测试
"""

import io
import json
from unittest.mock import MagicMock, Mock, patch

import pytest
from PyQt6.QtCore import QUrl

from battery_analysis.main.business_logic.help_manager import HelpManager, _fetch_update


class TestHelpManager:
    """帮助管理器测试类"""

    def setup_method(self):
        """设置测试环境"""
        # 创建模拟主窗口对象
        self.mock_main_window = Mock()
        self.mock_main_window.current_directory = "."

        # 创建帮助管理器实例
        self.help_manager = HelpManager(self.mock_main_window)

    def test_show_user_manual(self):
        """测试显示用户手册（在线文档）"""
        # 模拟QDesktopServices.openUrl
        with patch("PyQt6.QtGui.QDesktopServices.openUrl") as mock_open_url:
            # 调用方法
            self.help_manager.show_user_manual()

            # 验证结果
            mock_open_url.assert_called_once_with(
                QUrl("https://github.com/Sandman6z/battery-analysis/wiki")
            )

    def test_show_user_manual_when_browser_cannot_open(self):
        """浏览器启动失败时显示 Wiki 地址，便于手动打开。"""
        with (
            patch("PyQt6.QtGui.QDesktopServices.openUrl", return_value=False),
            patch(
                "battery_analysis.main.business_logic.help_manager.QW.QMessageBox.warning"
            ) as mock_warning,
        ):
            self.help_manager.show_user_manual()

        mock_warning.assert_called_once()
        assert "https://github.com/Sandman6z/battery-analysis/wiki" in mock_warning.call_args.args[2]

    def test_show_user_manual_with_exception(self):
        """测试显示用户手册（发生异常）"""
        # 模拟QDesktopServices.openUrl抛出异常
        with patch("PyQt6.QtGui.QDesktopServices.openUrl", side_effect=ImportError("Test error")):
            with patch(
                "battery_analysis.main.business_logic.help_manager.QW.QMessageBox.warning"
            ) as mock_warning:
                # 调用方法
                self.help_manager.show_user_manual()

                # 验证结果
                mock_warning.assert_called_once()

    def test_show_online_help(self):
        """测试显示在线帮助"""
        # 模拟QDesktopServices.openUrl
        with patch("PyQt6.QtGui.QDesktopServices.openUrl") as mock_open_url:
            # 调用方法
            self.help_manager.show_online_help()

            # 验证结果
            mock_open_url.assert_called_once()

    def test_show_online_help_with_exception(self):
        """测试显示在线帮助（发生异常）"""
        # 模拟QDesktopServices.openUrl抛出异常
        with patch("PyQt6.QtGui.QDesktopServices.openUrl", side_effect=ImportError("Test error")):
            with patch(
                "battery_analysis.main.business_logic.help_manager.QW.QMessageBox.warning"
            ) as mock_warning:
                # 调用方法
                self.help_manager.show_online_help()

                # 验证结果
                mock_warning.assert_called_once()


@pytest.mark.parametrize(
    ("tag", "assets", "expected"),
    [
        ("v5.10.0", [{"name": "battery-analyzer_5.10.0_x64.exe", "state": "uploaded"}], "v5.10.0"),
        ("v5.2.0", [], None),
        ("v5.1.0", [], None),
    ],
)
def test_check_release_compares_versions_numerically(tag, assets, expected):
    data = {"tag_name": tag, "assets": assets}
    with patch(
        "battery_analysis.main.business_logic.help_manager.urlopen",
        return_value=io.BytesIO(json.dumps(data).encode()),
    ) as request:
        assert _fetch_update("5.2.0") == expected
    assert request.call_args.kwargs["timeout"] == 8


def test_new_release_without_windows_build_is_unavailable():
    data = {"tag_name": "v6.0.0", "assets": []}
    with (
        patch(
            "battery_analysis.main.business_logic.help_manager.urlopen",
            return_value=io.BytesIO(json.dumps(data).encode()),
        ),
        pytest.raises(ValueError, match="no Windows executable"),
    ):
        _fetch_update("5.2.0")


def test_update_network_failure_restores_menu_action():
    window = Mock()
    manager = HelpManager(window)
    manager._update_tasks = Mock()
    manager.check_for_updates()
    window.actionCheckForUpdates.setEnabled.assert_called_once_with(False)

    with patch("battery_analysis.main.business_logic.help_manager.QW.QMessageBox.warning") as warning:
        on_error = manager._update_tasks.run_async.call_args.args[2]
        on_error("network timeout")

    window.actionCheckForUpdates.setEnabled.assert_called_with(True)
    warning.assert_called_once()
    assert 'href="https://gitee.com/boedt/battery-analysis/releases"' in warning.call_args.args[2]


@pytest.mark.parametrize(("tag", "dialog"), [(None, "information"), ("v6.0.0", "question")])
def test_update_results_offer_gitee_download(tag, dialog):
    manager = HelpManager(Mock())
    with patch(f"PyQt6.QtWidgets.QMessageBox.{dialog}") as message_box:
        manager._show_update(tag)

    assert 'href="https://gitee.com/boedt/battery-analysis/releases"' in message_box.call_args.args[2]
