# core/file_ops.py
"""
文件操作模块
实现文件的创建、打开、读写、关闭、删除等操作
"""

from typing import Optional, Tuple

from .constants import (
    ATTR_NORMAL,
    ATTR_READONLY,
    BLOCK_SIZE,
    EMPTY_ENTRY_MARKER,
    ENTRIES_PER_BLOCK,
    ENTRY_SIZE,
    EXT_LENGTH,
    FAT_END,
    NAME_EXT_SEPARATOR,
    NAME_LENGTH,
    OPEN_MODE_READ,
    OPEN_MODE_WRITE,
    PATH_SEPARATOR,
)
from .directory import DirectoryEntry


class FileOperations:
    """
    文件操作类
    负责文件的创建、打开、读写、关闭、删除等操作
    """

    def __init__(self, disk, fat, directory_manager, open_file_table, buffer_manager):
        """
        初始化文件操作类

        Args:
            disk: VirtualDisk 实例
            fat: FAT 实例
            directory_manager: DirectoryManager 实例
            open_file_table: OpenFileTable 实例
            buffer_manager: BufferManager 实例
        """
        self.disk = disk
        self.fat = fat
        self.dir_mgr = directory_manager
        self.oft = open_file_table
        self.buffer = buffer_manager

    def create(self, path: str, attr: int = ATTR_NORMAL) -> Tuple[bool, str]:
        """
        创建文件

        Args:
            path: 文件路径
            attr: 文件属性 (默认为普通文件)

        Returns:
            (成功标志, 消息)
        """
        # 检查属性：只读文件不能建立 (题目要求)
        if attr & ATTR_READONLY:
            return (False, "不能创建只读文件")

        abs_path = self.dir_mgr.resolve_path(path)
        parent_path, name = self.dir_mgr._get_parent_and_name(abs_path)

        # 检查文件名长度
        is_valid, err_msg = self.dir_mgr.validate_name(name)
        if not is_valid:
            return (False, err_msg)

        # 检查是否已存在
        if self.dir_mgr.find_entry(abs_path) is not None:
            return (False, f"文件已存在: {abs_path}")

        # 创建文件 (使用指定属性)
        success, msg = self.dir_mgr.create_entry(abs_path, is_dir=False, attr=attr)
        if success:
            # 题目要求：建立文件后自动填写已打开文件表
            entry = self.dir_mgr.find_entry(abs_path)
            if entry:
                # 新创建的文件，写指针在起始位置
                self.oft.open(
                    path=abs_path,
                    attr=entry.attr,
                    start_block=entry.start_block,
                    length=0,
                    mode=OPEN_MODE_WRITE,
                    write_dnum=entry.start_block,
                    write_bnum=0,
                )
            return (True, f"文件创建成功并已打开: {abs_path}")
        else:
            return (False, msg)

    def delete(self, path: str) -> Tuple[bool, str]:
        """
        删除文件

        Args:
            path: 文件路径

        Returns:
            (成功标志, 消息)
        """
        abs_path = self.dir_mgr.resolve_path(path)

        # 检查文件是否存在
        entry = self.dir_mgr.find_entry(abs_path)
        if entry is None:
            return (False, f"文件不存在: {abs_path}")

        if entry.is_directory():
            return (False, "不能使用 delete 删除目录，请使用 rd")

        # 检查文件是否已打开
        if self.oft.is_open(abs_path):
            return (False, "文件已打开，无法删除")

        # 删除文件
        if self.dir_mgr.delete_entry(abs_path):
            return (True, f"文件删除成功: {abs_path}")
        else:
            return (False, "删除文件失败")

    def open_file(self, path: str, mode: str = "r") -> Tuple[bool, str]:
        """
        打开文件

        Args:
            path: 文件路径
            mode: 打开模式 ("r" 或 "w")

        Returns:
            (成功标志, 消息)
        """
        abs_path = self.dir_mgr.resolve_path(path)

        # 检查文件是否存在
        entry = self.dir_mgr.find_entry(abs_path)
        if entry is None:
            return (False, f"文件不存在: {abs_path}")

        if entry.is_directory():
            return (False, "不能打开目录")

        # 检查是否已打开 (题目要求：若文件已经打开则不需要填写已打开文件表，直接返回成功)
        if self.oft.is_open(abs_path):
            result = self.oft.get_by_path(abs_path)
            if result:
                fd, _ = result
                return (True, f"文件已打开 (fd={fd}): {abs_path}")
            return (True, f"文件已打开: {abs_path}")

        # 检查权限
        open_mode = OPEN_MODE_READ if mode == "r" else OPEN_MODE_WRITE
        if open_mode == OPEN_MODE_WRITE and (entry.attr & ATTR_READONLY):
            return (False, "文件是只读的，不能以写模式打开")

        # 计算文件长度（字节数）
        chain = self.fat.get_chain(entry.start_block)
        length_bytes = entry.length * BLOCK_SIZE  # entry.length 是块数

        # 计算写指针位置：定位到文件内容末尾以支持追加写入
        # 严格按照指导书要求，使用 '#' (FILE_EOF_MARKER) 作为文件结束符
        from .constants import FILE_EOF_MARKER

        write_dnum = entry.start_block
        write_bnum = 0

        if chain:
            # 扫描所有块，找到 '#' 的位置
            eof_found = False
            for block_num in chain:
                block_data = self.disk.read_block(block_num)
                eof_pos = block_data.find(FILE_EOF_MARKER.encode("utf-8"))
                if eof_pos != -1:
                    write_dnum = block_num
                    write_bnum = eof_pos
                    eof_found = True
                    break
            if not eof_found:
                # 未找到 '#'，写指针指向最后一块的末尾（假设刚创建或无标记）
                last_block = chain[-1]
                block_data = self.disk.read_block(last_block)
                # 查找第一个 \0 作为备用（兼容旧数据）
                zero_pos = block_data.find(b"\x00")
                if zero_pos == -1:
                    write_dnum = last_block
                    write_bnum = BLOCK_SIZE
                else:
                    write_dnum = last_block
                    write_bnum = zero_pos

        # 打开文件 (题目要求：无论读写模式，写指针都初始化到文件末尾)
        fd = self.oft.open(
            path=abs_path,
            attr=entry.attr,
            start_block=entry.start_block,
            length=length_bytes,
            mode=open_mode,
            write_dnum=write_dnum,
            write_bnum=write_bnum,
        )

        if fd is not None:
            return (True, f"文件打开成功 (fd={fd}): {abs_path}")
        else:
            return (False, "打开文件失败，可能已达到最大打开文件数")

    def close_file(self, path: str) -> Tuple[bool, str]:
        """
        关闭文件

        Args:
            path: 文件路径

        Returns:
            (成功标志, 消息)
        """
        abs_path = self.dir_mgr.resolve_path(path)

        result = self.oft.get_by_path(abs_path)
        if result is None:
            # 题目要求：如果没有打开，就不用关闭，当做成功
            return (True, f"文件未打开，无需关闭: {abs_path}")

        fd, entry = result

        # 如果是写模式，刷新缓冲区并更新目录项
        if entry.mode == OPEN_MODE_WRITE:
            # 严格按照指导书要求：关闭文件时追加 EOF 标记 '#'
            from .constants import FILE_EOF_MARKER

            # 总是在当前写指针位置写入 EOF 标记
            # 获取当前写指针位置
            current_dnum = entry.write_dnum
            current_bnum = entry.write_bnum

            # 直接在写指针位置写入 '#'
            if current_bnum < BLOCK_SIZE:
                self.buffer.write_to_buffer(
                    self.disk,
                    current_dnum,
                    FILE_EOF_MARKER.encode("utf-8"),
                    current_bnum,
                )
            else:
                # 当前块已满，需要分配新块写入 EOF
                new_block = self.fat.append(entry.start_block)
                if new_block is not None:
                    self.buffer.write_to_buffer(
                        self.disk,
                        new_block,
                        FILE_EOF_MARKER.encode("utf-8"),
                        0,
                    )

            self.buffer.flush(self.disk)
            # 更新目录项中的文件长度
            self._update_file_length(abs_path, entry.length)

        # 关闭文件
        if self.oft.close(fd):
            self.disk.save()
            return (True, f"文件关闭成功: {abs_path}")
        else:
            return (False, "关闭文件失败")

    def _update_file_length(self, path: str, length_bytes: int) -> None:
        """更新目录项中的文件长度"""
        # 计算块数
        length_blocks = (length_bytes + BLOCK_SIZE - 1) // BLOCK_SIZE
        if length_blocks == 0:
            length_blocks = 1

        # 找到文件目录项并更新
        abs_path = self.dir_mgr.resolve_path(path)
        parent_path, name = self.dir_mgr._get_parent_and_name(abs_path)

        from .constants import ROOT_DIR_BLOCK

        if parent_path == PATH_SEPARATOR:
            parent_block = ROOT_DIR_BLOCK
        else:
            parent_entry = self.dir_mgr.find_entry(parent_path)
            if parent_entry is None:
                return
            parent_block = parent_entry.start_block

        parsed_name, parsed_ext = self.dir_mgr._parse_name(name)
        entries = self.dir_mgr._read_directory_entries(parent_block)

        for i, e in enumerate(entries):
            if e.name.rstrip() == parsed_name and e.ext.rstrip() == parsed_ext and not e.is_empty():
                e.length = min(length_blocks, 255)
                self.dir_mgr._write_directory_entry(parent_block, i, e)
                break

    def read_file(self, path: str, length: int) -> Tuple[bool, str]:
        """
        读取文件内容

        Args:
            path: 文件路径
            length: 读取长度（字节）

        Returns:
            (成功标志, 读取的内容或错误消息)
        """
        abs_path = self.dir_mgr.resolve_path(path)

        result = self.oft.get_by_path(abs_path)
        if result is None:
            # 题目要求：如果文件未打开，则打开后再读
            open_result = self.open_file(path, mode="r")
            if not open_result[0]:
                return (False, f"无法打开文件: {open_result[1]}")
            result = self.oft.get_by_path(abs_path)
            if result is None:
                return (False, f"文件打开失败: {abs_path}")

        fd, entry = result

        if entry.mode != OPEN_MODE_READ:
            return (False, "文件不是以读模式打开的")

        # 获取文件块链
        chain = self.fat.get_chain(entry.start_block)
        if not chain:
            return (True, "")

        # 读取数据
        data = bytearray()
        current_dnum = entry.read_dnum
        current_bnum = entry.read_bnum
        bytes_read = 0

        while bytes_read < length:
            # 找到当前块在链中的位置
            try:
                block_index = chain.index(current_dnum)
            except ValueError:
                break

            # 从缓冲区读取块
            block_data = self.buffer.read_from_buffer(self.disk, current_dnum)

            # 计算本块可读取的字节数
            remaining_in_block = BLOCK_SIZE - current_bnum
            to_read = min(remaining_in_block, length - bytes_read)

            data.extend(block_data[current_bnum : current_bnum + to_read])
            bytes_read += to_read
            current_bnum += to_read

            # 移动到下一块
            if current_bnum >= BLOCK_SIZE:
                current_bnum = 0
                block_index += 1
                if block_index < len(chain):
                    current_dnum = chain[block_index]
                else:
                    break

        # 更新读指针
        self.oft.update_read_pos(fd, current_dnum, current_bnum)

        # 将字节转换为可显示的字符串
        try:
            from .constants import FILE_EOF_MARKER

            content = data.rstrip(b"\x00").decode("utf-8", errors="replace")
            # 在 '#' 处截断
            eof_pos = content.find(FILE_EOF_MARKER)
            if eof_pos != -1:
                content = content[:eof_pos]
        except:
            content = data.hex()

        return (True, content)

    def write_file(self, path: str, data: str) -> Tuple[bool, str]:
        """
        写入文件内容

        Args:
            path: 文件路径
            data: 要写入的数据

        Returns:
            (成功标志, 消息)
        """
        abs_path = self.dir_mgr.resolve_path(path)

        result = self.oft.get_by_path(abs_path)
        if result is None:
            # 题目要求：如果文件未打开，则打开后再写
            open_result = self.open_file(path, mode="w")
            if not open_result[0]:
                return (False, f"无法打开文件: {open_result[1]}")
            result = self.oft.get_by_path(abs_path)
            if result is None:
                return (False, f"文件打开失败: {abs_path}")

        fd, entry = result

        if entry.mode != OPEN_MODE_WRITE:
            return (False, "文件不是以写模式打开的")

        # 转换为字节
        data_bytes = data.encode("utf-8")

        # 获取或创建文件块链
        chain = self.fat.get_chain(entry.start_block)
        if not chain:
            return (False, "文件块链错误")

        current_dnum = entry.write_dnum
        current_bnum = entry.write_bnum
        bytes_written = 0

        while bytes_written < len(data_bytes):
            # 找到当前块在链中的位置
            try:
                block_index = chain.index(current_dnum)
            except ValueError:
                # 需要分配新块
                new_block = self.fat.append(entry.start_block)
                if new_block is None:
                    self.buffer.flush(self.disk)
                    return (False, f"磁盘空间不足，只写入了 {bytes_written} 字节")
                chain = self.fat.get_chain(entry.start_block)
                current_dnum = new_block
                block_index = len(chain) - 1

            # 计算本块可写入的字节数
            remaining_in_block = BLOCK_SIZE - current_bnum
            to_write = min(remaining_in_block, len(data_bytes) - bytes_written)

            # 写入缓冲区
            self.buffer.write_to_buffer(self.disk, current_dnum, data_bytes[bytes_written : bytes_written + to_write], current_bnum)

            bytes_written += to_write
            current_bnum += to_write

            # 移动到下一块
            if current_bnum >= BLOCK_SIZE:
                self.buffer.flush(self.disk)
                current_bnum = 0
                block_index += 1
                if block_index < len(chain):
                    current_dnum = chain[block_index]
                else:
                    # 需要分配新块
                    new_block = self.fat.append(entry.start_block)
                    if new_block is None:
                        break
                    chain = self.fat.get_chain(entry.start_block)
                    current_dnum = new_block

        # 更新写指针和文件长度
        self.oft.update_write_pos(fd, current_dnum, current_bnum)
        new_length = entry.length + bytes_written
        self.oft.update_length(fd, new_length)

        self.buffer.flush(self.disk)
        self.disk.save()

        return (True, f"写入成功: {bytes_written} 字节")

    def type_file(self, path: str) -> Tuple[bool, str]:
        """
        显示文件内容
        题目要求：若文件已打开则不能显示

        Args:
            path: 文件路径

        Returns:
            (成功标志, 文件内容或错误消息)
        """
        abs_path = self.dir_mgr.resolve_path(path)

        entry = self.dir_mgr.find_entry(abs_path)
        if entry is None:
            return (False, f"文件不存在: {abs_path}")

        if entry.is_directory():
            return (False, "不能显示目录内容，请使用 dir")

        # 题目要求：查看文件是否打开，打开则不能显示文件内容
        if self.oft.is_open(abs_path):
            return (False, f"文件已打开，无法显示内容: {abs_path}")

        # 读取整个文件
        chain = self.fat.get_chain(entry.start_block)
        data = bytearray()

        for block_num in chain:
            block_data = self.disk.read_block(block_num)
            data.extend(block_data)

        # 转换为字符串，遇到文件结束符 '#' 则停止
        from .constants import FILE_EOF_MARKER

        try:
            content_bytes = data.rstrip(b"\x00")
            content = content_bytes.decode("utf-8", errors="replace")
            # 在 '#' 处截断
            eof_pos = content.find(FILE_EOF_MARKER)
            if eof_pos != -1:
                content = content[:eof_pos]
        except:
            content = data.hex()

        return (True, content)

    def change_attr(self, path: str, attr: int) -> Tuple[bool, str]:
        """
        改变文件属性

        Args:
            path: 文件路径
            attr: 新属性值

        Returns:
            (成功标志, 消息)
        """
        abs_path = self.dir_mgr.resolve_path(path)

        entry = self.dir_mgr.find_entry(abs_path)
        if entry is None:
            return (False, f"文件不存在: {abs_path}")

        # 检查文件是否已打开
        if self.oft.is_open(abs_path):
            return (False, "文件已打开，无法修改属性")

        # 更新目录项
        parent_path, name = self.dir_mgr._get_parent_and_name(abs_path)

        from .constants import ROOT_DIR_BLOCK

        if parent_path == PATH_SEPARATOR:
            parent_block = ROOT_DIR_BLOCK
        else:
            parent_entry = self.dir_mgr.find_entry(parent_path)
            if parent_entry is None:
                return (False, "父目录不存在")
            parent_block = parent_entry.start_block

        parsed_name, parsed_ext = self.dir_mgr._parse_name(name)
        entries = self.dir_mgr._read_directory_entries(parent_block)

        for i, e in enumerate(entries):
            if e.name.rstrip() == parsed_name and e.ext.rstrip() == parsed_ext and not e.is_empty():
                e.attr = attr
                self.dir_mgr._write_directory_entry(parent_block, i, e)
                self.disk.save()
                return (True, f"属性修改成功: {abs_path}")

        return (False, "修改属性失败")
