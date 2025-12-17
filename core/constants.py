# core/constants.py
"""
系统常量定义 - 严格按照题目要求
"""

# ==================== 磁盘物理参数 ====================
BLOCK_SIZE = 64          # 每个磁盘块 64 字节
TOTAL_BLOCKS = 128       # 共 128 个磁盘块
DISK_SIZE = BLOCK_SIZE * TOTAL_BLOCKS  # 总容量 8192 字节 (8KB)

# ==================== 磁盘布局 ====================
FAT_START_BLOCK = 0      # FAT表起始块
FAT_BLOCK_COUNT = 2      # FAT表占用 2 块 (块0和块1)
ROOT_DIR_BLOCK = 2       # 根目录固定在第2块
DATA_START_BLOCK = 3     # 数据区从第3块开始

# ==================== FAT 表特殊值 ====================
# FAT 表每项占用 1 字节（无符号，范围 0-255）
# 文档中使用 -1 表示文件结束（便于理解），实际存储用 255 代替
# 参见指导书："若一个盘块是某个文件的最后一块，填写"-1"表示文件结束（在此实验中采用 255 代替 -1）"
FAT_FREE = 0  # 空闲块 (文档中为 0)
FAT_END = 255  # 文件/目录结束标记 (文档中为 -1，255 = 0xFF = -1 的无符号形式)
FAT_BAD_MIN = 128        # 坏块范围下限
FAT_BAD_MAX = 254  # 坏块范围上限 (文档要求 128~254 表示坏块)

# ==================== 目录项结构 ====================
ENTRY_SIZE = 8           # 每个目录项 8 字节
ENTRIES_PER_BLOCK = BLOCK_SIZE // ENTRY_SIZE  # 每块可存放 8 个目录项

# 目录项各字段偏移和长度
NAME_OFFSET = 0
NAME_LENGTH = 3          # 文件名 3 字节
EXT_OFFSET = 3
EXT_LENGTH = 2           # 扩展名 2 字节
ATTR_OFFSET = 5
ATTR_LENGTH = 1          # 属性 1 字节
START_BLOCK_OFFSET = 6
START_BLOCK_LENGTH = 1   # 起始块号 1 字节
FILE_LENGTH_OFFSET = 7
FILE_LENGTH_LENGTH = 1   # 文件长度 1 字节 (单位: 盘块数)

# ==================== 文件属性位 ====================
ATTR_READONLY = 0x01     # bit 0: 只读文件
ATTR_SYSTEM = 0x02       # bit 1: 系统文件
ATTR_NORMAL = 0x04       # bit 2: 普通文件 (可读写)
ATTR_DIRECTORY = 0x08    # bit 3: 目录

# ==================== 特殊标记 ====================
EMPTY_ENTRY_MARKER = '$' # 空目录项标记
PATH_SEPARATOR = '/'     # 路径分隔符
NAME_EXT_SEPARATOR = '.' # 文件名和扩展名分隔符
FILE_EOF_MARKER = "#"  # 文件结束符 (实验要求使用 "#")

# ==================== 已打开文件表 ====================
MAX_OPEN_FILES = 5       # 系统最多同时打开 5 个文件
MAX_PATH_LENGTH = 20     # 文件路径最大长度

# 打开模式
OPEN_MODE_READ = 0       # 读模式
OPEN_MODE_WRITE = 1      # 写模式

# ==================== 缓冲区 ====================
BUFFER_SIZE = BLOCK_SIZE  # 缓冲区大小与块大小相同
