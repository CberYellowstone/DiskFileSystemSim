# commands/file_cmds.py
"""
文件命令实现
"""

from typing import Tuple

from core.constants import ATTR_NORMAL, ATTR_READONLY, ATTR_SYSTEM


class FileCommands:
    """
    文件相关命令
    """

    def __init__(self, file_operations):
        """
        初始化

        Args:
            file_operations: FileOperations 实例
        """
        self.file_ops = file_operations

    def create(self, path: str) -> Tuple[bool, str]:
        """
        创建文件

        Args:
            path: 文件路径

        Returns:
            (成功标志, 消息)
        """
        if not path:
            return (False, "请指定文件路径")
        return self.file_ops.create(path)

    def delete(self, path: str) -> Tuple[bool, str]:
        """
        删除文件

        Args:
            path: 文件路径

        Returns:
            (成功标志, 消息)
        """
        if not path:
            return (False, "请指定文件路径")
        return self.file_ops.delete(path)

    def open(self, path: str, mode: str = "r") -> Tuple[bool, str]:
        """
        打开文件

        Args:
            path: 文件路径
            mode: 打开模式 (r/w)

        Returns:
            (成功标志, 消息)
        """
        if not path:
            return (False, "请指定文件路径")
        if mode not in ("r", "w"):
            return (False, "打开模式必须是 r(读) 或 w(写)")
        return self.file_ops.open_file(path, mode)

    def close(self, path: str) -> Tuple[bool, str]:
        """
        关闭文件

        Args:
            path: 文件路径

        Returns:
            (成功标志, 消息)
        """
        if not path:
            return (False, "请指定文件路径")
        return self.file_ops.close_file(path)

    def read(self, path: str, length: int = 64) -> Tuple[bool, str]:
        """
        读取文件

        Args:
            path: 文件路径
            length: 读取长度

        Returns:
            (成功标志, 内容或消息)
        """
        if not path:
            return (False, "请指定文件路径")
        try:
            length = int(length)
        except:
            length = 64
        return self.file_ops.read_file(path, length)

    def write(self, path: str, data: str) -> Tuple[bool, str]:
        """
        写入文件

        Args:
            path: 文件路径
            data: 要写入的数据

        Returns:
            (成功标志, 消息)
        """
        if not path:
            return (False, "请指定文件路径")
        if not data:
            return (False, "请指定要写入的内容")
        return self.file_ops.write_file(path, data)

    def type(self, path: str) -> Tuple[bool, str]:
        """
        显示文件内容

        Args:
            path: 文件路径

        Returns:
            (成功标志, 内容或消息)
        """
        if not path:
            return (False, "请指定文件路径")
        return self.file_ops.type_file(path)

    def change(self, path: str, attr_str: str) -> Tuple[bool, str]:
        """
        改变文件属性

        Args:
            path: 文件路径
            attr_str: 属性字符串 (readonly/system/normal 或数值)

        Returns:
            (成功标志, 消息)
        """
        if not path:
            return (False, "请指定文件路径")
        if not attr_str:
            return (False, "请指定属性值")

        # 解析属性
        attr_map = {
            "readonly": ATTR_READONLY,
            "system": ATTR_SYSTEM,
            "normal": ATTR_NORMAL,
            "r": ATTR_READONLY,
            "s": ATTR_SYSTEM,
            "n": ATTR_NORMAL,
        }

        if attr_str.lower() in attr_map:
            attr = attr_map[attr_str.lower()]
        else:
            try:
                attr = int(attr_str)
            except:
                return (False, f"无效的属性值: {attr_str}")

        return self.file_ops.change_attr(path, attr)
