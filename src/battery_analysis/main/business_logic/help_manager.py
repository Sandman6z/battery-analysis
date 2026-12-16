"""
帮助管理器

负责处理应用程序的帮助功能，包括用户手册和在线帮助
"""

import json
import logging
import re
from html import escape
from urllib.request import Request, urlopen

# 第三方库导入
from PyQt6 import QtWidgets as QW
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices

from battery_analysis import __version__

# 本地应用/库导入
from battery_analysis.i18n.language_manager import _
from battery_analysis.main.workers.task_runner import TaskManager

_RELEASE_API = "https://api.github.com/repos/Sandman6z/battery-analysis/releases/latest"
_RELEASE_PAGE = "https://github.com/Sandman6z/battery-analysis/releases/tag/"
_GITEE_RELEASES = "https://gitee.com/boedt/battery-analysis/releases"
_VERSION = re.compile(r"v?(\d+)\.(\d+)\.(\d+)")


def _with_download_fallback(message):
    link = f'<a href="{_GITEE_RELEASES}">{escape(_("Gitee Releases"))}</a>'
    hint = escape(_("If the download page is hard to reach, get the latest version from {link}."))
    return f"<p>{escape(message)}</p><p>{hint.format(link=link)}</p>"


def _fetch_update(current_version, *, progress_callback=None):
    request = Request(_RELEASE_API, headers={"Accept": "application/vnd.github+json"})
    with urlopen(request, timeout=8) as response:
        release = json.load(response)
    tag = release["tag_name"]
    current, latest = _VERSION.fullmatch(current_version), _VERSION.fullmatch(tag)
    if current is None or latest is None:
        raise ValueError("Cannot compare release versions")
    if tuple(map(int, latest.groups())) <= tuple(map(int, current.groups())):
        return None
    if not any(
        asset["name"].lower().startswith("battery-analyzer_")
        and asset["name"].lower().endswith(".exe")
        and asset["state"] == "uploaded"
        for asset in release["assets"]
    ):
        raise ValueError("The latest release has no Windows executable")
    return tag


class HelpManager:
    """
    帮助管理器类，负责处理应用程序的帮助功能
    """

    def __init__(self, main_window=None):
        """
        初始化帮助管理器

        Args:
            main_window: 主窗口实例（旧接口）
        """
        self.main_window = main_window
        self.logger = logging.getLogger(__name__)
        self._update_tasks = TaskManager()

    def check_for_updates(self):
        action = self.main_window.actionCheckForUpdates
        if not action.isEnabled():
            return
        action.setEnabled(False)
        self._update_tasks.run_async(
            _fetch_update, self._show_update, self._show_update_error, __version__
        )

    def _show_update(self, tag):
        self.main_window.actionCheckForUpdates.setEnabled(True)
        title = _("Check for Updates")
        if tag is None:
            QW.QMessageBox.information(
                self.main_window, title, _with_download_fallback(_("You already have the latest version."))
            )
            return

        message = _("Version {version} is available. Open the download page?").format(version=tag)
        if QW.QMessageBox.question(self.main_window, title, _with_download_fallback(message)) == QW.QMessageBox.StandardButton.Yes:
            url = _RELEASE_PAGE + tag
            if not QDesktopServices.openUrl(QUrl(url)):
                QW.QMessageBox.warning(self.main_window, title, _with_download_fallback(url))

    def _show_update_error(self, error):
        self.main_window.actionCheckForUpdates.setEnabled(True)
        self.logger.warning("Update check failed: %s", error)
        QW.QMessageBox.warning(
            self.main_window, _("Check for Updates"),
            _with_download_fallback(
                _("Unable to check for updates. Check your connection or visit GitHub Releases.")
                + " https://github.com/Sandman6z/battery-analysis/releases"
            ),
        )

    def show_user_manual(self) -> None:
        """
        显示用户手册（在线文档）
        """
        try:
            manual_url = "https://github.com/Sandman6z/battery-analysis/wiki"
            if not QDesktopServices.openUrl(QUrl(manual_url)):
                raise RuntimeError(manual_url)
        except (ImportError, AttributeError, TypeError, RuntimeError) as e:
            self.logger.error("Failed to open user manual: %s", e)
            QW.QMessageBox.warning(
                self.main_window,
                _("Error"),
                f"{_('Cannot open user manual')}: {e!s}",
                QW.QMessageBox.StandardButton.Ok,
            )

    def show_online_help(self) -> None:
        """
        显示在线帮助
        """
        try:
            QDesktopServices.openUrl(QUrl("https://sandman6z.github.io/battery-analysis/"))
        except (ImportError, AttributeError, TypeError, RuntimeError) as e:
            self.logger.error("Failed to open online help: %s", e)
            QW.QMessageBox.warning(
                self.main_window,
                _("Warning"),
                _("Failed to open online help."),
                QW.QMessageBox.StandardButton.Ok,
            )
