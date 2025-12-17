# core/disk.py
"""
虚拟磁盘模拟模块
用文件模拟磁盘，提供块级读写操作
"""

import os

from .constants import (
    BLOCK_SIZE,
    DISK_SIZE,
    EMPTY_ENTRY_MARKER,
    ENTRIES_PER_BLOCK,
    ENTRY_SIZE,
    FAT_BAD_MAX,
    FAT_BLOCK_COUNT,
    FAT_END,
    FAT_FREE,
    FAT_START_BLOCK,
    ROOT_DIR_BLOCK,
    TOTAL_BLOCKS,
)


class VirtualDisk:
    """
    虚拟磁盘类
    模拟一个 128 块 × 64 字节的磁盘
    """

    def __init__(self, path: str = "virtual_disk.bin"):
        """
        初始化虚拟磁盘

        Args:
            path: 磁盘文件路径
        """
        self.path = path
        self.data = bytearray(DISK_SIZE)

        if os.path.exists(path):
            self._load()
        else:
            self.format()

    def _load(self) -> None:
        """从文件加载磁盘数据"""
        with open(self.path, "rb") as f:
            content = f.read()
            if len(content) == DISK_SIZE:
                self.data = bytearray(content)
            else:
                # 文件大小不对，重新格式化
                self.format()

    def save(self) -> None:
        """保存磁盘数据到文件"""
        with open(self.path, "wb") as f:
            f.write(self.data)

    def format(self) -> None:
        """
        格式化磁盘
        - 清空所有数据
        - 初始化 FAT 表
        - 初始化根目录
        """
        # 清空所有数据
        self.data = bytearray(DISK_SIZE)

        # 初始化 FAT 表 (块0和块1)
        # 块 0, 1 被 FAT 占用，标记为 FAT_END
        self.data[0] = FAT_END  # 块0
        self.data[1] = FAT_END  # 块1
        # 块 2 是根目录，标记为 FAT_END
        self.data[2] = FAT_END
        # 块 3-127 初始为空闲 (FAT_FREE = 0)，已经是0了

        # 标记坏块 (第23块和第49块)
        # 参见指导书: "假设实验中模拟磁盘的第23块和第49块已经损坏，
        # 则在文件分配表的第23项和第49项写入'254'表示该盘块损坏不能使用"
        self.data[23] = FAT_BAD_MAX  # 254
        self.data[49] = FAT_BAD_MAX  # 254

        # 初始化根目录 (块2)
        # 将所有目录项标记为空 (第一个字节设为 '$')
        root_offset = ROOT_DIR_BLOCK * BLOCK_SIZE
        for i in range(ENTRIES_PER_BLOCK):
            entry_offset = root_offset + i * ENTRY_SIZE
            self.data[entry_offset] = ord(EMPTY_ENTRY_MARKER)

        # 保存到文件
        self.save()

    def read_block(self, block_num: int) -> bytes:
        """
        读取指定块的数据

        Args:
            block_num: 块号 (0-127)

        Returns:
            64 字节的数据

        Raises:
            ValueError: 块号无效
        """
        if not 0 <= block_num < TOTAL_BLOCKS:
            raise ValueError(f"无效的块号: {block_num}")

        start = block_num * BLOCK_SIZE
        end = start + BLOCK_SIZE
        return bytes(self.data[start:end])

    def write_block(self, block_num: int, data: bytes) -> None:
        """
        写入数据到指定块

        Args:
            block_num: 块号 (0-127)
            data: 要写入的数据 (最多64字节，不足会用0填充)

        Raises:
            ValueError: 块号无效或数据过大
        """
        if not 0 <= block_num < TOTAL_BLOCKS:
            raise ValueError(f"无效的块号: {block_num}")

        if len(data) > BLOCK_SIZE:
            raise ValueError(f"数据过大: {len(data)} > {BLOCK_SIZE}")

        # 准备数据，不足部分用0填充
        padded_data = bytearray(BLOCK_SIZE)
        padded_data[: len(data)] = data

        start = block_num * BLOCK_SIZE
        self.data[start : start + BLOCK_SIZE] = padded_data

    def get_fat_entry(self, block_num: int) -> int:
        """
        获取 FAT 表项

        Args:
            block_num: 块号

        Returns:
            FAT 表项值
        """
        if not 0 <= block_num < TOTAL_BLOCKS:
            raise ValueError(f"无效的块号: {block_num}")
        return self.data[block_num]

    def set_fat_entry(self, block_num: int, value: int) -> None:
        """
        设置 FAT 表项

        Args:
            block_num: 块号
            value: FAT 表项值 (0-255)
        """
        if not 0 <= block_num < TOTAL_BLOCKS:
            raise ValueError(f"无效的块号: {block_num}")
        if not 0 <= value <= 255:
            raise ValueError(f"无效的 FAT 值: {value}")
        self.data[block_num] = value
