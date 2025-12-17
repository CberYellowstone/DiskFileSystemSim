# core/directory.py
"""
目录管理模块
支持多级目录、绝对路径和相对路径
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple

from .constants import (
    ATTR_DIRECTORY,
    ATTR_NORMAL,
    BLOCK_SIZE,
    DATA_START_BLOCK,
    EMPTY_ENTRY_MARKER,
    ENTRIES_PER_BLOCK,
    ENTRY_SIZE,
    EXT_LENGTH,
    FAT_END,
    NAME_EXT_SEPARATOR,
    NAME_LENGTH,
    PATH_SEPARATOR,
    ROOT_DIR_BLOCK,
)


@dataclass
class DirectoryEntry:
    """
    目录项结构（8字节）
    """

    name: str  # 文件名，3字节
    ext: str  # 扩展名，2字节
    attr: int  # 属性，1字节
    start_block: int  # 起始块号，1字节
    length: int  # 长度（盘块数），1字节

    def is_empty(self) -> bool:
        """检查是否为空目录项"""
        return self.name.startswith(EMPTY_ENTRY_MARKER)

    def is_directory(self) -> bool:
        """检查是否为目录"""
        return bool(self.attr & ATTR_DIRECTORY)

    def get_full_name(self) -> str:
        """获取完整文件名（含扩展名）"""
        name = self.name.rstrip("\x00").rstrip()
        ext = self.ext.rstrip("\x00").rstrip()
        if ext:
            return f"{name}{NAME_EXT_SEPARATOR}{ext}"
        return name

    def to_bytes(self) -> bytes:
        """转换为8字节的目录项数据"""
        data = bytearray(ENTRY_SIZE)

        # 文件名 (3字节)
        name_bytes = self.name.encode("ascii", errors="replace")[:NAME_LENGTH]
        data[0 : len(name_bytes)] = name_bytes

        # 扩展名 (2字节)
        ext_bytes = self.ext.encode("ascii", errors="replace")[:EXT_LENGTH]
        data[3 : 3 + len(ext_bytes)] = ext_bytes

        # 属性 (1字节)
        data[5] = self.attr & 0xFF

        # 起始块号 (1字节)
        data[6] = self.start_block & 0xFF

        # 长度 (1字节)
        data[7] = self.length & 0xFF

        return bytes(data)

    @classmethod
    def from_bytes(cls, data: bytes) -> "DirectoryEntry":
        """从8字节数据解析目录项"""
        if len(data) < ENTRY_SIZE:
            data = data + bytes(ENTRY_SIZE - len(data))

        name = data[0:3].decode("ascii", errors="replace").rstrip("\x00")
        ext = data[3:5].decode("ascii", errors="replace").rstrip("\x00")
        attr = data[5]
        start_block = data[6]
        length = data[7]

        return cls(name=name, ext=ext, attr=attr, start_block=start_block, length=length)


class DirectoryManager:
    """
    目录管理器
    负责目录的创建、删除、遍历和路径解析
    """

    def __init__(self, disk, fat):
        """
        初始化目录管理器

        Args:
            disk: VirtualDisk 实例
            fat: FAT 实例
        """
        self.disk = disk
        self.fat = fat
        self.current_dir = "/"  # 当前工作目录

    def resolve_path(self, path: str) -> str:
        """
        将相对路径转换为绝对路径
        支持 . 和 ..

        Args:
            path: 输入路径（可以是相对或绝对路径）

        Returns:
            绝对路径
        """
        if not path:
            return self.current_dir

        # 如果是绝对路径
        if path.startswith(PATH_SEPARATOR):
            work_path = path
        else:
            # 相对路径，基于当前目录
            work_path = self.current_dir + PATH_SEPARATOR + path

        # 分割路径
        parts = work_path.split(PATH_SEPARATOR)
        stack = []

        for part in parts:
            if part == "" or part == ".":
                continue
            elif part == "..":
                if stack:
                    stack.pop()
            else:
                stack.append(part)

        result = PATH_SEPARATOR + PATH_SEPARATOR.join(stack)
        return result if result else PATH_SEPARATOR

    def _parse_name(self, filename: str) -> Tuple[str, str]:
        """
        解析文件名和扩展名

        Args:
            filename: 文件名（可能含扩展名）

        Returns:
            (name, ext) 元组
        """
        if NAME_EXT_SEPARATOR in filename:
            parts = filename.rsplit(NAME_EXT_SEPARATOR, 1)
            name = parts[0][:NAME_LENGTH]
            ext = parts[1][:EXT_LENGTH] if len(parts) > 1 else ""
        else:
            name = filename[:NAME_LENGTH]
            ext = ""
        return (name, ext)

    def _is_valid_name(self, filename: str) -> bool:
        """
        检查文件名是否合法
        合法字符：除 '$', '.', '/' 以外的所有字符
        """
        # 严格按照指导书要求：仅禁止 '$', '.', '/'
        forbidden_chars = {"$", ".", "/"}
        for char in filename:
            if char in forbidden_chars:
                return False
        return len(filename) > 0

    def _get_parent_and_name(self, path: str) -> Tuple[str, str]:
        """
        从路径中获取父目录路径和文件/目录名

        Args:
            path: 绝对路径

        Returns:
            (parent_path, name) 元组
        """
        path = path.rstrip(PATH_SEPARATOR)
        if path == "" or path == PATH_SEPARATOR:
            return (PATH_SEPARATOR, "")

        last_sep = path.rfind(PATH_SEPARATOR)
        if last_sep == 0:
            return (PATH_SEPARATOR, path[1:])
        elif last_sep > 0:
            return (path[:last_sep], path[last_sep + 1 :])
        else:
            return (PATH_SEPARATOR, path)

    def _read_directory_entries(self, start_block: int) -> List[DirectoryEntry]:
        """
        读取目录的所有目录项（支持跨块目录）

        Args:
            start_block: 目录起始块号

        Returns:
            目录项列表
        """
        entries = []
        chain = self.fat.get_chain(start_block)

        for block_num in chain:
            block_data = self.disk.read_block(block_num)
            for i in range(ENTRIES_PER_BLOCK):
                offset = i * ENTRY_SIZE
                entry_data = block_data[offset : offset + ENTRY_SIZE]
                entry = DirectoryEntry.from_bytes(entry_data)
                entries.append(entry)

        return entries

    def _write_directory_entry(self, dir_block: int, index: int, entry: DirectoryEntry) -> bool:
        """
        写入目录项到指定位置

        Args:
            dir_block: 目录起始块号
            index: 目录项索引
            entry: 目录项

        Returns:
            是否成功
        """
        chain = self.fat.get_chain(dir_block)
        block_index = index // ENTRIES_PER_BLOCK
        entry_index = index % ENTRIES_PER_BLOCK

        if block_index >= len(chain):
            return False

        block_num = chain[block_index]
        block_data = bytearray(self.disk.read_block(block_num))

        offset = entry_index * ENTRY_SIZE
        block_data[offset : offset + ENTRY_SIZE] = entry.to_bytes()

        self.disk.write_block(block_num, bytes(block_data))
        return True

    def _find_empty_entry_index(self, dir_block: int) -> Optional[int]:
        """
        在目录中找到空闲目录项的索引

        Args:
            dir_block: 目录起始块号

        Returns:
            空闲目录项索引，如果没有则返回 None
        """
        entries = self._read_directory_entries(dir_block)
        for i, entry in enumerate(entries):
            if entry.is_empty():
                return i
        return None

    def list_dir(self, path: str = None) -> List[DirectoryEntry]:
        """
        列出目录内容

        Args:
            path: 目录路径（如果为 None，使用当前目录）

        Returns:
            非空目录项列表
        """
        if path is None:
            path = self.current_dir

        abs_path = self.resolve_path(path)

        # 获取目录的起始块
        if abs_path == PATH_SEPARATOR:
            dir_block = ROOT_DIR_BLOCK
        else:
            entry = self.find_entry(abs_path)
            if entry is None or not entry.is_directory():
                return []
            dir_block = entry.start_block

        entries = self._read_directory_entries(dir_block)
        return [e for e in entries if not e.is_empty()]

    def find_entry(self, path: str) -> Optional[DirectoryEntry]:
        """
        查找指定路径的目录项

        Args:
            path: 绝对路径

        Returns:
            DirectoryEntry 或 None
        """
        abs_path = self.resolve_path(path)

        if abs_path == PATH_SEPARATOR:
            # 根目录特殊处理
            return DirectoryEntry(name="/", ext="", attr=ATTR_DIRECTORY, start_block=ROOT_DIR_BLOCK, length=1)

        parts = abs_path.strip(PATH_SEPARATOR).split(PATH_SEPARATOR)
        current_block = ROOT_DIR_BLOCK

        for part in parts:
            name, ext = self._parse_name(part)
            found = False

            entries = self._read_directory_entries(current_block)
            for entry in entries:
                if entry.is_empty():
                    continue
                if entry.name.rstrip() == name and entry.ext.rstrip() == ext:
                    found = True
                    if entry.is_directory():
                        current_block = entry.start_block
                    # 返回找到的项（如果是最后一个部分）
                    if part == parts[-1]:
                        return entry
                    break

            if not found:
                return None

        return None

    def create_entry(self, path: str, is_dir: bool = False, attr: Optional[int] = None) -> bool:
        """
        创建文件或目录

        Args:
            path: 绝对路径
            is_dir: 是否为目录
            attr: 可选，指定文件属性（如果为 None，则根据 is_dir 自动设置）

        Returns:
            是否创建成功
        """
        abs_path = self.resolve_path(path)
        parent_path, name = self._get_parent_and_name(abs_path)

        if not name:
            return False

        # 校验文件名
        if not self._is_valid_name(name):
            print(f"无效文件名: {name} (只能包含字母和数字)")
            return False

        # 检查是否已存在
        if self.find_entry(abs_path) is not None:
            return False

        # 获取父目录
        if parent_path == PATH_SEPARATOR:
            parent_block = ROOT_DIR_BLOCK
        else:
            parent_entry = self.find_entry(parent_path)
            if parent_entry is None or not parent_entry.is_directory():
                return False
            parent_block = parent_entry.start_block

        # 找到空闲目录项
        empty_index = self._find_empty_entry_index(parent_block)
        if empty_index is None:
            # 尝试扩展目录（进阶功能：子目录任意长）
            new_block = self.fat.append(parent_block)
            if new_block is None:
                return False
            # 初始化新块
            new_block_data = bytearray(BLOCK_SIZE)
            for i in range(ENTRIES_PER_BLOCK):
                new_block_data[i * ENTRY_SIZE] = ord(EMPTY_ENTRY_MARKER)
            self.disk.write_block(new_block, bytes(new_block_data))
            empty_index = len(self._read_directory_entries(parent_block)) - ENTRIES_PER_BLOCK

        # 分配新块
        new_block = self.fat.alloc()
        if new_block is None:
            return False

        # 如果是目录，初始化目录块
        if is_dir:
            dir_data = bytearray(BLOCK_SIZE)
            for i in range(ENTRIES_PER_BLOCK):
                dir_data[i * ENTRY_SIZE] = ord(EMPTY_ENTRY_MARKER)
            self.disk.write_block(new_block, bytes(dir_data))

        # 创建目录项
        parsed_name, parsed_ext = self._parse_name(name)
        # 如果没有指定属性，根据 is_dir 自动设置
        if attr is None:
            attr = ATTR_DIRECTORY if is_dir else ATTR_NORMAL

        # 目录和文件初始长度均为 1（分配了一个盘块）
        # 严格按照指导书要求："文件长度...单位为盘块"
        new_entry = DirectoryEntry(name=parsed_name, ext=parsed_ext, attr=attr, start_block=new_block, length=1)

        # 写入目录项
        self._write_directory_entry(parent_block, empty_index, new_entry)
        self.disk.save()

        return True

    def delete_entry(self, path: str) -> bool:
        """
        删除文件或空目录

        Args:
            path: 绝对路径

        Returns:
            是否删除成功
        """
        abs_path = self.resolve_path(path)

        if abs_path == PATH_SEPARATOR:
            return False  # 不能删除根目录

        entry = self.find_entry(abs_path)
        if entry is None:
            return False

        # 如果是目录，检查是否为空
        if entry.is_directory():
            contents = self.list_dir(abs_path)
            if contents:
                return False  # 目录非空

        # 获取父目录
        parent_path, name = self._get_parent_and_name(abs_path)
        if parent_path == PATH_SEPARATOR:
            parent_block = ROOT_DIR_BLOCK
        else:
            parent_entry = self.find_entry(parent_path)
            if parent_entry is None:
                return False
            parent_block = parent_entry.start_block

        # 找到并删除目录项
        parsed_name, parsed_ext = self._parse_name(name)
        entries = self._read_directory_entries(parent_block)

        for i, e in enumerate(entries):
            if e.name.rstrip() == parsed_name and e.ext.rstrip() == parsed_ext and not e.is_empty():
                # 标记为空
                empty_entry = DirectoryEntry(name=EMPTY_ENTRY_MARKER, ext="", attr=0, start_block=0, length=0)
                self._write_directory_entry(parent_block, i, empty_entry)

                # 释放块
                self.fat.free(entry.start_block)
                self.disk.save()
                return True

        return False

    def change_dir(self, path: str) -> bool:
        """
        改变当前工作目录

        Args:
            path: 目标路径

        Returns:
            是否成功
        """
        abs_path = self.resolve_path(path)

        if abs_path == PATH_SEPARATOR:
            self.current_dir = PATH_SEPARATOR
            return True

        entry = self.find_entry(abs_path)
        if entry is not None and entry.is_directory():
            self.current_dir = abs_path
            return True

        return False

    def get_current_dir(self) -> str:
        """获取当前工作目录"""
        return self.current_dir
