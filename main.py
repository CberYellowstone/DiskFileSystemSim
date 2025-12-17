# main.py
"""
模拟磁盘文件系统 - 主程序入口
支持命令行界面和图形界面
"""

import os
import sys

# 确保可以导入项目模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from commands.dir_cmds import DirCommands
from commands.file_cmds import FileCommands
from core.buffer import BufferManager
from core.directory import DirectoryManager
from core.disk import VirtualDisk
from core.fat import FAT
from core.file_ops import FileOperations
from core.open_file_table import OpenFileTable


class FileSystem:
    """
    文件系统主类
    整合所有核心模块和命令
    """

    def __init__(self, disk_path: str = "virtual_disk.bin"):
        """
        初始化文件系统

        Args:
            disk_path: 虚拟磁盘文件路径
        """
        # 初始化核心模块
        self.disk = VirtualDisk(disk_path)
        self.fat = FAT(self.disk)
        self.dir_mgr = DirectoryManager(self.disk, self.fat)
        self.oft = OpenFileTable()
        self.buffer = BufferManager()
        self.file_ops = FileOperations(self.disk, self.fat, self.dir_mgr, self.oft, self.buffer)

        # 初始化命令模块
        self.file_cmds = FileCommands(self.file_ops)
        self.dir_cmds = DirCommands(self.dir_mgr, self.disk)

    def execute_command(self, command_line: str) -> str:
        """
        执行命令

        Args:
            command_line: 命令行字符串

        Returns:
            执行结果字符串
        """
        parts = command_line.strip().split()
        if not parts:
            return ""

        cmd = parts[0].lower()
        args = parts[1:]

        try:
            # 目录命令
            if cmd == "md" or cmd == "mkdir":
                success, msg = self.dir_cmds.md(args[0] if args else "")
            elif cmd == "rd" or cmd == "rmdir":
                success, msg = self.dir_cmds.rd(args[0] if args else "")
            elif cmd == "dir" or cmd == "ls":
                success, msg = self.dir_cmds.dir(args[0] if args else None)
            elif cmd == "cd":
                success, msg = self.dir_cmds.cd(args[0] if args else None)

            # 文件命令
            elif cmd == "create":
                success, msg = self.file_cmds.create(args[0] if args else "")
            elif cmd == "delete" or cmd == "del" or cmd == "rm":
                success, msg = self.file_cmds.delete(args[0] if args else "")
            elif cmd == "open":
                path = args[0] if args else ""
                mode = args[1] if len(args) > 1 else "r"
                success, msg = self.file_cmds.open(path, mode)
            elif cmd == "close":
                success, msg = self.file_cmds.close(args[0] if args else "")
            elif cmd == "read":
                path = args[0] if args else ""
                length = int(args[1]) if len(args) > 1 else 64
                success, msg = self.file_cmds.read(path, length)
            elif cmd == "write":
                path = args[0] if args else ""
                data = " ".join(args[1:]) if len(args) > 1 else ""
                success, msg = self.file_cmds.write(path, data)
            elif cmd == "type" or cmd == "cat":
                success, msg = self.file_cmds.type(args[0] if args else "")
            elif cmd == "change" or cmd == "chmod":
                path = args[0] if args else ""
                attr = args[1] if len(args) > 1 else ""
                success, msg = self.file_cmds.change(path, attr)

            # 系统命令
            elif cmd == "format":
                self.disk.format()
                success, msg = True, "磁盘格式化完成"
            elif cmd == "pwd":
                success, msg = True, self.dir_mgr.get_current_dir()
            elif cmd == "help":
                success, msg = True, self._get_help()
            elif cmd == "exit" or cmd == "quit":
                return "EXIT"
            elif cmd == "info":
                success, msg = True, self._get_disk_info()
            elif cmd == "openfiles":
                success, msg = True, self._get_open_files()
            else:
                success, msg = False, f"未知命令: {cmd}，输入 help 查看帮助"

            return msg

        except IndexError:
            return f"命令 {cmd} 缺少参数"
        except Exception as e:
            return f"执行错误: {str(e)}"

    def _get_help(self) -> str:
        """获取帮助信息"""
        return """
========== 模拟磁盘文件系统 命令帮助 ==========

目录命令:
  md <path>           创建目录
  rd <path>           删除空目录  
  dir [path]          列出目录内容
  cd <path>           切换当前目录
  pwd                 显示当前目录

文件命令:
  create <path>       创建文件
  delete <path>       删除文件
  open <path> <r/w>   打开文件 (r=读, w=写)
  close <path>        关闭文件
  read <path> [len]   读取文件内容
  write <path> <data> 写入文件内容
  type <path>         显示文件内容
  change <path> <attr> 修改文件属性 (r/s/n 或数值)

系统命令:
  format              格式化磁盘
  info                显示磁盘信息
  openfiles           显示已打开文件
  help                显示帮助
  exit                退出程序

路径说明:
  /                   根目录
  .                   当前目录
  ..                  上级目录
  /a/b/c              绝对路径
  a/b                 相对路径
==============================================
"""

    def _get_disk_info(self) -> str:
        """获取磁盘信息"""
        free_blocks = self.fat.get_free_block_count()
        used_blocks = self.fat.get_used_block_count()
        total_data_blocks = 125  # 块3-127

        lines = [
            "========== 磁盘信息 ==========",
            f"磁盘文件: {self.disk.path}",
            f"总块数: 128 (0-127)",
            f"块大小: 64 字节",
            f"总容量: 8192 字节 (8KB)",
            "",
            f"FAT表: 块0-1 (已占用)",
            f"根目录: 块2 (已占用)",
            f"数据区: 块3-127 ({total_data_blocks}块)",
            "",
            f"空闲块: {free_blocks}",
            f"已用块: {used_blocks}",
            f"使用率: {used_blocks/(total_data_blocks)*100:.1f}%",
            "==============================",
        ]
        return "\n".join(lines)

    def _get_open_files(self) -> str:
        """获取已打开文件列表"""
        entries = self.oft.get_all_entries()
        if not entries:
            return "没有打开的文件"

        lines = ["========== 已打开文件 =========="]
        for fd, entry in entries:
            mode = "读" if entry.mode == 0 else "写"
            lines.append(f"[fd={fd}] {entry.path} (模式:{mode}, 长度:{entry.length}字节)")
        lines.append("================================")
        return "\n".join(lines)


def run_cli():
    """运行命令行界面"""
    print("=" * 50)
    print("  模拟磁盘文件系统 v1.0")
    print("  输入 help 查看命令帮助，输入 exit 退出")
    print("=" * 50)

    fs = FileSystem()

    while True:
        try:
            prompt = f"{fs.dir_mgr.get_current_dir()}> "
            command = input(prompt)

            if not command.strip():
                continue

            result = fs.execute_command(command)

            if result == "EXIT":
                print("再见!")
                break

            if result:
                print(result)

        except KeyboardInterrupt:
            print("\n使用 exit 命令退出")
        except EOFError:
            break


def run_gui():
    """运行图形界面"""
    try:
        from gui.main_window import MainWindow

        app = MainWindow()
        app.mainloop()
    except ImportError as e:
        print(f"无法启动图形界面: {e}")
        print("请确保已安装 customtkinter: pip install customtkinter")
        print("启动命令行界面...")
        run_cli()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        run_cli()
    else:
        # 默认尝试启动图形界面，失败则使用命令行
        run_gui()
