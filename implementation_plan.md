# 模拟磁盘文件系统 - 详细实现方案

## 一、项目概述

### 1.1 项目目标

实现一个支持多级树型目录、相对路径、子目录任意长的模拟磁盘文件系统。

### 1.2 技术选型

- **语言**：Python 3.10+
- **GUI 框架**：customtkinter（现代深色主题）
- **附加库**：无需其他外部依赖

### 1.3 核心特性

| 特性         | 说明                       |
| ------------ | -------------------------- |
| 多级目录     | 支持任意深度的目录嵌套     |
| 路径支持     | 同时支持绝对路径和相对路径 |
| 子目录任意长 | 目录可跨多个磁盘块存储     |
| FAT 分配     | 使用显式链接的文件分配表   |
| 图形界面     | 可视化磁盘状态和目录树     |

### 1.4 项目结构

```
DiskFileSystemSim/
├── main.py                 # 程序入口
├── core/                   # 核心模块
│   ├── __init__.py
│   ├── disk.py             # 磁盘模拟
│   ├── fat.py              # 文件分配表
│   ├── directory.py        # 目录管理
│   ├── file_ops.py         # 文件操作
│   ├── open_file_table.py  # 已打开文件表
│   └── buffer.py           # 缓冲区
├── commands/               # 命令实现
│   ├── __init__.py
│   ├── file_cmds.py        # 文件命令
│   └── dir_cmds.py         # 目录命令
├── gui/                    # 图形界面
│   ├── __init__.py
│   ├── main_window.py      # 主窗口
│   ├── disk_view.py        # 磁盘视图
│   ├── tree_view.py        # 目录树
│   └── console.py          # 命令控制台
├── tests/                  # 测试用例
│   └── test_all.py
└── virtual_disk.bin        # 虚拟磁盘文件（运行时生成）
```

---

## 二、磁盘规格定义

### 2.1 物理参数

```python
BLOCK_SIZE = 64         # 每个磁盘块 64 字节
TOTAL_BLOCKS = 128      # 共 128 个磁盘块
DISK_SIZE = 8192        # 总容量 8KB (128 × 64)
```

### 2.2 磁盘布局

| 块号  | 用途   | 说明                      |
| ----- | ------ | ------------------------- |
| 0-1   | FAT 表 | 128 项 × 1 字节，占 2 块  |
| 2     | 根目录 | 固定位置，最多 8 个目录项 |
| 3-127 | 数据区 | 子目录和文件内容          |

### 2.3 FAT 表特殊值

```python
FAT_FREE = 0         # 空闲块
FAT_END = 255        # 文件/目录结束
FAT_BAD_MIN = 128    # 坏块范围：128~254
FAT_BAD_MAX = 254
```

---

## 三、数据结构定义

### 3.1 目录项结构（8 字节）

```python
@dataclass
class DirectoryEntry:
    name: str           # 文件名，3字节
    ext: str            # 扩展名，2字节
    attr: int           # 属性，1字节
    start_block: int    # 起始块号，1字节
    length: int         # 长度（盘块数），1字节
```

### 3.2 属性位定义

| 位    | 含义 | 值   |
| ----- | ---- | ---- |
| bit 0 | 只读 | 0x01 |
| bit 1 | 系统 | 0x02 |
| bit 2 | 普通 | 0x04 |
| bit 3 | 目录 | 0x08 |

### 3.3 特殊标记

- `$` 开头表示空目录项
- `.` 分隔文件名和扩展名
- `/` 作为路径分隔符

---

### 3.4 已打开文件表

```python
MAX_OPEN_FILES = 5   # 系统最多同时打开5个文件

@dataclass
class OpenFileEntry:
    path: str           # 文件绝对路径（最长20字节）
    attr: int           # 文件属性
    start_block: int    # 起始块号
    length: int         # 文件长度（字节数）
    mode: int           # 0=读，1=写
    read_pos: tuple     # (块号, 块内偏移)
    write_pos: tuple    # (块号, 块内偏移)
```

> **注**：目录项中的 length 单位是盘块数，已打开文件表中的 length 是字节数。

### 3.5 缓冲区定义

```python
BUFFER_SIZE = 64        # 与块大小相同
buffer1 = bytearray(BUFFER_SIZE)  # 读缓冲
buffer2 = bytearray(BUFFER_SIZE)  # 写缓冲
```

**缓冲规则**：

- 读操作：先将盘块读入 `buffer1`，再从缓冲区取数据
- 写操作：先写入 `buffer2`，**写满后**才刷入磁盘

---

## 四、核心模块接口

### 4.1 disk.py - 磁盘模拟

```python
class VirtualDisk:
    def __init__(self, path: str)     # 加载或创建虚拟磁盘
    def read_block(self, n: int) -> bytes
    def write_block(self, n: int, data: bytes)
    def format(self)                   # 格式化磁盘
    def save(self)                     # 保存到文件
```

### 4.2 fat.py - 文件分配表

```python
class FAT:
    def __init__(self, disk: VirtualDisk)
    def alloc(self) -> int             # 分配空闲块
    def free(self, start: int)         # 释放块链
    def get_chain(self, start: int) -> list  # 获取块链
    def append(self, start: int) -> int      # 追加块
```

### 4.3 directory.py - 目录管理

```python
class DirectoryManager:
    def __init__(self, disk, fat)
    def list_dir(self, path: str) -> list
    def create_entry(self, path: str, is_dir: bool)
    def delete_entry(self, path: str)
    def find_entry(self, path: str) -> DirectoryEntry
    def resolve_path(self, path: str) -> str  # 相对→绝对
```

---

### 4.4 file_ops.py - 文件操作

```python
class FileOperations:
    def create(self, path: str) -> bool
    def delete(self, path: str) -> bool
    def open(self, path: str, mode: int) -> int  # 返回fd
    def close(self, fd: int) -> bool
    def read(self, fd: int, length: int) -> bytes
    def write(self, fd: int, data: bytes) -> int
    def type_file(self, path: str) -> str  # 显示内容
    def change_attr(self, path: str, attr: int)
```

---

## 五、命令清单

| 命令   | 格式                   | 说明       |
| ------ | ---------------------- | ---------- |
| md     | `md <path>`            | 创建目录   |
| rd     | `rd <path>`            | 删除空目录 |
| dir    | `dir [path]`           | 列出目录   |
| cd     | `cd <path>`            | 切换目录   |
| create | `create <path>`        | 创建文件   |
| delete | `delete <path>`        | 删除文件   |
| open   | `open <path> <r/w>`    | 打开文件   |
| close  | `close <path>`         | 关闭文件   |
| read   | `read <path> <len>`    | 读文件     |
| write  | `write <path> <data>`  | 写文件     |
| type   | `type <path>`          | 显示内容   |
| change | `change <path> <attr>` | 改属性     |

---

## 六、GUI 设计

### 6.1 主窗口布局

```
┌─────────────────────────────────────────────┐
│  菜单栏：文件 | 磁盘 | 帮助                   │
├──────────────┬──────────────────────────────┤
│  目录树      │  磁盘块可视化（16×8网格）      │
│  (左侧)      │  不同颜色表示状态              │
│              ├──────────────────────────────┤
│              │  已打开文件表                  │
├──────────────┴──────────────────────────────┤
│  命令行控制台（输入命令 + 输出日志）           │
└─────────────────────────────────────────────┘
```

### 6.2 磁盘块颜色

| 颜色 | 含义       |
| ---- | ---------- |
| 灰色 | 空闲       |
| 蓝色 | FAT/根目录 |
| 绿色 | 已用       |
| 红色 | 坏块       |

---

## 七、实现步骤

1. **环境准备**：安装 customtkinter
2. **磁盘模块**：实现 VirtualDisk 类
3. **FAT 模块**：实现 FAT 类
4. **目录模块**：实现 DirectoryManager
5. **文件操作**：实现 FileOperations
6. **命令解析**：实现命令分发器
7. **GUI 开发**：主窗口和各组件
8. **集成测试**：完整功能验证

---

## 八、验证计划

### 8.1 功能测试

- 格式化磁盘 → 根目录可用
- 创建/删除目录（多级）
- 创建/读写/删除文件
- 相对路径 `.` 和 `..` 正确解析
- 子目录跨块存储

### 8.2 边界测试

- 磁盘满时创建文件
- 文件名过长处理
- 打开已打开的文件
- 删除非空目录

### 8.3 运行确认

```bash
pip install customtkinter
python main.py
```
