# core/buffer.py
"""
缓冲区管理模块
实现读写缓冲区，遵循"写满后才刷入磁盘"的规则
"""

from .constants import BUFFER_SIZE


class BufferManager:
    """
    缓冲区管理器
    - buffer1: 读缓冲区
    - buffer2: 写缓冲区
    """

    def __init__(self):
        """初始化两个缓冲区"""
        self.buffer1 = bytearray(BUFFER_SIZE)  # 读缓冲
        self.buffer2 = bytearray(BUFFER_SIZE)  # 写缓冲

        # 读缓冲区状态
        self.read_block_num = -1  # 当前缓冲的块号，-1表示无效
        self.read_valid = False  # 缓冲区是否有效

        # 写缓冲区状态
        self.write_block_num = -1  # 当前写入的块号
        self.write_pos = 0  # 写缓冲区当前位置
        self.write_dirty = False  # 是否有未写入的数据

    def read_from_buffer(self, disk, block_num: int) -> bytes:
        """
        从缓冲区读取块数据
        如果缓冲区中不是目标块，则从磁盘读入

        Args:
            disk: VirtualDisk 实例
            block_num: 块号

        Returns:
            块数据
        """
        if self.read_block_num != block_num or not self.read_valid:
            # 需要从磁盘读取
            data = disk.read_block(block_num)
            self.buffer1[:] = data
            self.read_block_num = block_num
            self.read_valid = True

        return bytes(self.buffer1)

    def write_to_buffer(self, disk, block_num: int, data: bytes, offset: int = 0) -> None:
        """
        写入数据到缓冲区
        当缓冲区满时自动刷入磁盘

        Args:
            disk: VirtualDisk 实例
            block_num: 块号
            data: 要写入的数据
            offset: 块内偏移
        """
        # 如果目标块不同，先刷新当前缓冲区
        if self.write_block_num != block_num and self.write_dirty:
            self.flush(disk)

        # 如果是新块，先从磁盘读取原内容
        if self.write_block_num != block_num:
            existing_data = disk.read_block(block_num)
            self.buffer2[:] = existing_data
            self.write_block_num = block_num

        # 写入数据
        end_pos = offset + len(data)
        if end_pos <= BUFFER_SIZE:
            self.buffer2[offset:end_pos] = data
            self.write_dirty = True
            self.write_pos = max(self.write_pos, end_pos)

        # 如果缓冲区满，刷新到磁盘
        if self.write_pos >= BUFFER_SIZE:
            self.flush(disk)

    def flush(self, disk) -> None:
        """
        将写缓冲区的内容刷入磁盘

        Args:
            disk: VirtualDisk 实例
        """
        if self.write_dirty and self.write_block_num >= 0:
            disk.write_block(self.write_block_num, bytes(self.buffer2))
            self.write_dirty = False
            self.write_pos = 0
            # 使读缓冲区失效（如果是同一块）
            if self.read_block_num == self.write_block_num:
                self.read_valid = False

    def invalidate_read_cache(self) -> None:
        """使读缓冲区失效"""
        self.read_valid = False
        self.read_block_num = -1

    def clear(self) -> None:
        """清空所有缓冲区"""
        self.buffer1[:] = bytes(BUFFER_SIZE)
        self.buffer2[:] = bytes(BUFFER_SIZE)
        self.read_block_num = -1
        self.read_valid = False
        self.write_block_num = -1
        self.write_pos = 0
        self.write_dirty = False
