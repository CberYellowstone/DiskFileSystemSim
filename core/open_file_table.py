# core/open_file_table.py
"""
已打开文件表管理模块
记录所有打开的文件信息
"""

from dataclasses import dataclass
from typing import Dict, Optional

from .constants import MAX_OPEN_FILES, MAX_PATH_LENGTH, OPEN_MODE_READ, OPEN_MODE_WRITE


@dataclass
class OpenFileEntry:
    """
    已打开文件表项
    按照题目要求的结构定义
    """

    path: str  # 文件绝对路径（最长20字节）
    attr: int  # 文件属性
    start_block: int  # 起始块号
    length: int  # 文件长度（字节数）
    mode: int  # 0=读，1=写
    read_dnum: int  # 读指针-磁盘块号
    read_bnum: int  # 读指针-块内字节偏移
    write_dnum: int  # 写指针-磁盘块号
    write_bnum: int  # 写指针-块内字节偏移


class OpenFileTable:
    """
    已打开文件表
    最多同时打开 5 个文件
    """

    def __init__(self):
        """初始化已打开文件表"""
        self.files: Dict[int, OpenFileEntry] = {}  # fd -> OpenFileEntry
        self.next_fd = 0  # 下一个可用的文件描述符

    @property
    def length(self) -> int:
        """返回已打开文件数量"""
        return len(self.files)

    def is_full(self) -> bool:
        """检查是否已满"""
        return len(self.files) >= MAX_OPEN_FILES

    def is_open(self, path: str) -> bool:
        """检查文件是否已打开"""
        for entry in self.files.values():
            if entry.path == path:
                return True
        return False

    def get_by_path(self, path: str) -> Optional[tuple]:
        """
        根据路径获取文件描述符和表项

        Returns:
            (fd, OpenFileEntry) 或 None
        """
        for fd, entry in self.files.items():
            if entry.path == path:
                return (fd, entry)
        return None

    def open(
        self,
        path: str,
        attr: int,
        start_block: int,
        length: int,
        mode: int,
        write_dnum: Optional[int] = None,
        write_bnum: Optional[int] = None,
    ) -> Optional[int]:
        """
        打开文件，添加到表中

        Args:
            path: 文件绝对路径
            attr: 文件属性
            start_block: 起始块号
            length: 文件长度（字节数）
            mode: 打开模式 (0=读, 1=写)
            write_dnum: 写指针块号（可选，默认为起始块号）
            write_bnum: 写指针块内偏移（可选，默认为0）

        Returns:
            文件描述符，如果表满则返回 None
        """
        if self.is_full():
            return None

        if self.is_open(path):
            return None  # 文件已打开

        # 截断路径
        if len(path) > MAX_PATH_LENGTH:
            path = path[:MAX_PATH_LENGTH]

        fd = self.next_fd
        self.next_fd += 1

        # 写指针默认值：起始块号和偏移0
        if write_dnum is None:
            write_dnum = start_block
        if write_bnum is None:
            write_bnum = 0

        entry = OpenFileEntry(
            path=path,
            attr=attr,
            start_block=start_block,
            length=length,
            mode=mode,
            read_dnum=start_block,
            read_bnum=0,
            write_dnum=write_dnum,
            write_bnum=write_bnum,
        )

        self.files[fd] = entry
        return fd

    def close(self, fd: int) -> bool:
        """
        关闭文件

        Args:
            fd: 文件描述符

        Returns:
            是否成功关闭
        """
        if fd in self.files:
            del self.files[fd]
            return True
        return False

    def get(self, fd: int) -> Optional[OpenFileEntry]:
        """
        获取文件表项

        Args:
            fd: 文件描述符

        Returns:
            OpenFileEntry 或 None
        """
        return self.files.get(fd)

    def update_read_pos(self, fd: int, dnum: int, bnum: int) -> None:
        """更新读指针"""
        if fd in self.files:
            self.files[fd].read_dnum = dnum
            self.files[fd].read_bnum = bnum

    def update_write_pos(self, fd: int, dnum: int, bnum: int) -> None:
        """更新写指针"""
        if fd in self.files:
            self.files[fd].write_dnum = dnum
            self.files[fd].write_bnum = bnum

    def update_length(self, fd: int, length: int) -> None:
        """更新文件长度"""
        if fd in self.files:
            self.files[fd].length = length

    def get_all_entries(self):
        """获取所有打开的文件信息"""
        return list(self.files.items())

    def clear(self) -> None:
        """清空所有打开的文件"""
        self.files.clear()
