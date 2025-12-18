# core/fat.py
"""
文件分配表 (FAT) 管理模块
采用显式链接方式管理磁盘块
"""

from typing import List, Optional

from .constants import DATA_START_BLOCK, FAT_BAD_MAX, FAT_BAD_MIN, FAT_END, FAT_FREE, TOTAL_BLOCKS


class FAT:
    """
    文件分配表管理类
    负责磁盘块的分配、释放和链表管理
    """

    def __init__(self, disk):
        """
        初始化 FAT 管理器

        Args:
            disk: VirtualDisk 实例
        """
        self.disk = disk

    def get_next_block(self, block_num: int) -> int:
        """获取下一个块号"""
        return self.disk.get_fat_entry(block_num)

    def is_free(self, block_num: int) -> bool:
        """检查块是否空闲"""
        return self.disk.get_fat_entry(block_num) == FAT_FREE

    def is_end(self, block_num: int) -> bool:
        """检查块是否为链表末尾"""
        return self.disk.get_fat_entry(block_num) == FAT_END

    def is_bad(self, block_num: int) -> bool:
        """检查块是否为坏块"""
        value = self.disk.get_fat_entry(block_num)
        return FAT_BAD_MIN <= value <= FAT_BAD_MAX

    def alloc(self) -> Optional[int]:
        """
        分配一个空闲块

        Returns:
            分配的块号，如果没有空闲块则返回 None
        """
        # 从数据区开始查找空闲块
        for block_num in range(DATA_START_BLOCK, TOTAL_BLOCKS):
            if self.is_free(block_num):
                # 标记为文件结束 (单块文件)
                self.disk.set_fat_entry(block_num, FAT_END)
                return block_num
        return None

    def free(self, start_block: int) -> None:
        """
        释放从 start_block 开始的整个块链

        Args:
            start_block: 起始块号
        """
        if start_block < DATA_START_BLOCK:
            return  # 不能释放系统块

        current = start_block
        while current != FAT_END and current != FAT_FREE:
            if current < 0 or current >= TOTAL_BLOCKS:
                break
            next_block = self.disk.get_fat_entry(current)
            self.disk.set_fat_entry(current, FAT_FREE)
            # 清空块内容
            self.disk.write_block(current, bytes(64))
            current = next_block

    def get_chain(self, start_block: int) -> List[int]:
        """
        获取从 start_block 开始的完整块链

        Args:
            start_block: 起始块号

        Returns:
            块号列表
        """
        chain = []
        current = start_block
        visited = set()  # 防止循环

        while current != FAT_END and current != FAT_FREE:
            if current < 0 or current >= TOTAL_BLOCKS:
                break
            if current in visited:
                break  # 检测到循环
            visited.add(current)
            chain.append(current)
            current = self.disk.get_fat_entry(current)

        return chain

    def append(self, start_block: int) -> Optional[int]:
        """
        在块链末尾追加一个新块

        Args:
            start_block: 起始块号

        Returns:
            新分配的块号，失败返回 None
        """
        # 分配新块
        new_block = self.alloc()
        if new_block is None:
            return None

        # 找到链表末尾
        chain = self.get_chain(start_block)
        if chain:
            last_block = chain[-1]
            # 将原末尾块指向新块
            self.disk.set_fat_entry(last_block, new_block)

        return new_block

    def get_block_count(self, start_block: int) -> int:
        """
        获取块链的块数

        Args:
            start_block: 起始块号

        Returns:
            块数量
        """
        return len(self.get_chain(start_block))

    def get_free_block_count(self) -> int:
        """
        获取空闲块数量

        Returns:
            空闲块数量
        """
        count = 0
        for block_num in range(DATA_START_BLOCK, TOTAL_BLOCKS):
            if self.is_free(block_num):
                count += 1
        return count

    def get_used_block_count(self) -> int:
        """
        获取已使用块数量

        Returns:
            已使用块数量
        """
        count = 0
        for block_num in range(DATA_START_BLOCK, TOTAL_BLOCKS):
            if not self.is_free(block_num) and not self.is_bad(block_num):
                count += 1
        return count

    def mark_bad(self, block_num: int) -> None:
        """
        标记块为坏块

        Args:
            block_num: 块号
        """
        if block_num >= DATA_START_BLOCK:
            self.disk.set_fat_entry(block_num, FAT_BAD_MAX)
