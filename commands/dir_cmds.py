# commands/dir_cmds.py
"""
目录命令实现
"""

from typing import List, Tuple

from core.constants import ATTR_DIRECTORY, ATTR_NORMAL, ATTR_READONLY, ATTR_SYSTEM


class DirCommands:
    """
    目录相关命令
    """

    def __init__(self, directory_manager, disk):
        """
        初始化

        Args:
            directory_manager: DirectoryManager 实例
            disk: VirtualDisk 实例
        """
        self.dir_mgr = directory_manager
        self.disk = disk

    def md(self, path: str) -> Tuple[bool, str]:
        """
        创建目录 (mkdir)

        Args:
            path: 目录路径

        Returns:
            (成功标志, 消息)
        """
        if not path:
            return (False, "请指定目录路径")

        abs_path = self.dir_mgr.resolve_path(path)

        # 检查是否已存在
        if self.dir_mgr.find_entry(abs_path) is not None:
            return (False, f"目录或文件已存在: {abs_path}")

        # 创建目录
        if self.dir_mgr.create_entry(abs_path, is_dir=True):
            return (True, f"目录创建成功: {abs_path}")
        else:
            return (False, "创建目录失败，可能是磁盘空间不足或父目录不存在")

    def rd(self, path: str) -> Tuple[bool, str]:
        """
        删除空目录 (rmdir)

        Args:
            path: 目录路径

        Returns:
            (成功标志, 消息)
        """
        if not path:
            return (False, "请指定目录路径")

        abs_path = self.dir_mgr.resolve_path(path)

        if abs_path == "/":
            return (False, "不能删除根目录")

        entry = self.dir_mgr.find_entry(abs_path)
        if entry is None:
            return (False, f"目录不存在: {abs_path}")

        if not entry.is_directory():
            return (False, f"这不是目录: {abs_path}")

        # 检查目录是否为空
        contents = self.dir_mgr.list_dir(abs_path)
        if contents:
            return (False, f"目录非空，无法删除: {abs_path}")

        # 删除目录
        if self.dir_mgr.delete_entry(abs_path):
            return (True, f"目录删除成功: {abs_path}")
        else:
            return (False, "删除目录失败")

    def dir(self, path: str = None) -> Tuple[bool, str]:
        """
        列出目录内容

        Args:
            path: 目录路径（可选，默认当前目录）

        Returns:
            (成功标志, 目录列表字符串)
        """
        if not path:
            path = self.dir_mgr.get_current_dir()

        abs_path = self.dir_mgr.resolve_path(path)

        # 检查路径是否为目录
        if abs_path != "/":
            entry = self.dir_mgr.find_entry(abs_path)
            if entry is None:
                return (False, f"路径不存在: {abs_path}")
            if not entry.is_directory():
                return (False, f"这不是目录: {abs_path}")

        entries = self.dir_mgr.list_dir(abs_path)

        if not entries:
            result = f"目录 {abs_path} 为空"
        else:
            lines = [f"目录 {abs_path} 的内容:"]
            lines.append("-" * 50)
            lines.append(f"{'名称':<15} {'类型':<8} {'属性':<10} {'大小':<8}")
            lines.append("-" * 50)

            for e in entries:
                name = e.get_full_name()
                file_type = "<DIR>" if e.is_directory() else "<FILE>"

                # 属性描述
                attrs = []
                if e.attr & ATTR_READONLY:
                    attrs.append("只读")
                if e.attr & ATTR_SYSTEM:
                    attrs.append("系统")
                if e.attr & ATTR_NORMAL:
                    attrs.append("普通")
                attr_str = ",".join(attrs) if attrs else "-"

                size = f"{e.length}块" if e.is_directory() else f"{e.length}块"

                lines.append(f"{name:<15} {file_type:<8} {attr_str:<10} {size:<8}")

            lines.append("-" * 50)
            lines.append(f"共 {len(entries)} 个项目")
            result = "\n".join(lines)

        return (True, result)

    def cd(self, path: str = None) -> Tuple[bool, str]:
        """
        改变当前目录

        Args:
            path: 目标目录路径

        Returns:
            (成功标志, 消息)
        """
        if not path or path == ".":
            return (True, f"当前目录: {self.dir_mgr.get_current_dir()}")

        if self.dir_mgr.change_dir(path):
            return (True, f"当前目录: {self.dir_mgr.get_current_dir()}")
        else:
            return (False, f"目录不存在: {path}")
