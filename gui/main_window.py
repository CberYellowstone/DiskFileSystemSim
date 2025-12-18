# gui/main_window.py
"""
主窗口 - 模拟磁盘文件系统 GUI
重构版：使用模块化组件架构
"""

import os
import sys
import tkinter as tk
from tkinter import ttk

# 确保可以导入项目模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import customtkinter as ctk
except ImportError:
    print("请安装 customtkinter: pip install customtkinter")
    sys.exit(1)

from commands.dir_cmds import DirCommands
from commands.file_cmds import FileCommands
from core.buffer import BufferManager
from core.constants import (
    ATTR_DIRECTORY,
    ATTR_NORMAL,
    ATTR_READONLY,
    ATTR_SYSTEM,
    BLOCK_SIZE,
    ROOT_DIR_BLOCK,
)
from core.directory import DirectoryManager
from core.disk import VirtualDisk
from core.fat import FAT
from core.file_ops import FileOperations
from core.open_file_table import OpenFileTable
from gui.components.console import ConsoleComponent
from gui.components.disk_view import DiskViewComponent
from gui.components.file_tree import FileTreeComponent
from gui.components.io_monitor import IOMonitorComponent
from gui.components.op_log import OpLogComponent
from gui.components.open_files import OpenFilesComponent
from gui.dialogs.block_inspector import BlockInspectorDialog
from gui.dialogs.console_dialog import ConsoleDialog
from gui.dialogs.editor import FileEditorDialog
from gui.dialogs.properties import PropertiesDialog


class MainWindow(ctk.CTk):
    """主窗口类"""

    def __init__(self):
        super().__init__()

        # 设置主题
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # 窗口设置
        self.title("模拟磁盘文件系统")
        self.geometry("1200x800")
        self.minsize(1000, 600)

        # 初始化文件系统
        self._init_filesystem()

        # 创建界面
        self._create_menu()
        self._create_layout()

        # 初始刷新
        self._refresh_all()

    def _init_filesystem(self):
        """初始化文件系统"""
        self.disk = VirtualDisk("virtual_disk.bin")
        self.fat = FAT(self.disk)
        self.dir_mgr = DirectoryManager(self.disk, self.fat)
        self.oft = OpenFileTable()
        self.buffer = BufferManager()
        self.file_ops = FileOperations(self.disk, self.fat, self.dir_mgr, self.oft, self.buffer)
        self.file_cmds = FileCommands(self.file_ops)
        self.dir_cmds = DirCommands(self.dir_mgr, self.disk)

    def _create_menu(self):
        """创建菜单栏"""
        self.menu_frame = ctk.CTkFrame(self, height=40)
        self.menu_frame.pack(fill="x", padx=5, pady=5)

        # 文件菜单
        ctk.CTkButton(self.menu_frame, text="格式化磁盘", width=100, command=self._format_disk).pack(side="left", padx=5)
        ctk.CTkButton(self.menu_frame, text="刷新", width=80, command=self._refresh_all).pack(side="left", padx=5)
        ctk.CTkButton(self.menu_frame, text="保存", width=80, command=self._save_disk).pack(side="left", padx=5)

        # 坏块管理
        ctk.CTkButton(
            self.menu_frame,
            text="模拟坏块",
            width=90,
            command=self._show_badblock_dialog,
            fg_color="#e74c3c",
            hover_color="#c0392b",
        ).pack(side="left", padx=5)

        # 当前目录显示
        self.current_dir_label = ctk.CTkLabel(self.menu_frame, text="当前目录: /", font=ctk.CTkFont(size=14))
        self.current_dir_label.pack(side="right", padx=20)

    def _create_layout(self):
        """创建主布局"""
        # 主容器
        self.main_container = ctk.CTkFrame(self)
        self.main_container.pack(fill="both", expand=True, padx=5, pady=5)

        # 左侧：目录树
        self.left_panel = ctk.CTkFrame(self.main_container, width=250)
        self.left_panel.pack(side="left", fill="y", padx=5, pady=5)
        self.left_panel.pack_propagate(False)

        # 文件树组件
        self.file_tree = FileTreeComponent(
            parent=self.left_panel,
            dir_mgr=self.dir_mgr,
            on_dir_change=self._on_dir_change,
            on_file_open=self._on_file_open,
            on_file_delete=self._on_file_delete,
            on_file_view=self._on_file_view,
            on_new_file=self._on_new_file,
            on_new_dir=self._on_new_dir,
            on_refresh=self._refresh_all,
            on_properties=self._on_properties,
            on_copy=self._on_copy,
            on_dir_delete=self._on_dir_delete,
            on_selection_change=self._on_tree_selection_change,
            on_file_open_only=self._on_file_open_only,
        )

        # 右侧容器
        self.right_container = ctk.CTkFrame(self.main_container)
        self.right_container.pack(side="right", fill="both", expand=True, padx=5, pady=5)

        # 上半部分：磁盘视图 + 已打开文件表
        self.top_panel = ctk.CTkFrame(self.right_container)
        self.top_panel.pack(fill="both", expand=True, padx=5, pady=5)

        # 磁盘视图组件（左侧）
        self.disk_view = DiskViewComponent(
            parent=self.top_panel,
            disk=self.disk,
            fat=self.fat,
            on_mark_bad=self._mark_bad_block,
            on_clear_bad=self._clear_bad_block,
            on_output=self._append_output,
            on_block_click=self._on_block_click,
        )

        # 已打开文件表（右侧）
        self.open_files_frame = ctk.CTkFrame(self.top_panel, width=350)
        self.open_files_frame.pack(side="right", fill="y", padx=5, pady=5)
        self.open_files_frame.pack_propagate(False)

        self.open_files_list = OpenFilesComponent(
            parent=self.open_files_frame, on_close_file=self._on_close_file, on_read_file=self._on_read_file
        )

        # 下半部分容器 (监控与控制)
        self.bottom_container = ctk.CTkFrame(self.right_container)
        self.bottom_container.pack(fill="both", expand=True, padx=5, pady=5)

        # IO 监控组件
        self.io_monitor = IOMonitorComponent(parent=self.bottom_container, buffer_mgr=self.buffer)

        # FAT 链显示 (带水平滚动条)
        self.chain_frame = ctk.CTkFrame(self.bottom_container, height=50)
        self.chain_frame.pack(fill="x", padx=10, pady=(0, 5))

        self.chain_title = ctk.CTkLabel(self.chain_frame, text="🔗 FAT 逻辑链条:", font=ctk.CTkFont(size=14, weight="bold"))
        self.chain_title.pack(side="left", padx=10)

        # 滚动容器
        chain_scroll_container = tk.Frame(self.chain_frame, bg="#1e1e1e")
        chain_scroll_container.pack(side="left", fill="x", expand=True, padx=10)

        # 水平滚动条
        self.chain_scrollbar = ttk.Scrollbar(chain_scroll_container, orient="horizontal")
        self.chain_scrollbar.pack(side="bottom", fill="x")

        # 文本框 (单行，带滚动) - 增大字体
        self.fat_chain_text = tk.Text(
            chain_scroll_container,
            height=2,
            wrap="none",
            font=("Consolas", 16),
            bg="#1e1e1e",
            fg="#3498db",
            insertbackground="white",
            xscrollcommand=self.chain_scrollbar.set,
        )
        self.fat_chain_text.pack(side="top", fill="x")
        self.fat_chain_text.insert("1.0", "请选择文件...")
        self.fat_chain_text.configure(state="disabled")

        self.chain_scrollbar.config(command=self.fat_chain_text.xview)

        # 操作日志面板
        self.op_log = OpLogComponent(parent=self.bottom_container)

        # 命令控制台按钮 (弹窗模式)
        self.console_btn_frame = ctk.CTkFrame(self.bottom_container, fg_color="transparent")
        self.console_btn_frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkButton(
            self.console_btn_frame, text="💻 打开命令控制台", command=self._open_console, width=200, font=ctk.CTkFont(size=13)
        ).pack(side="left")

        self.console_dialog = None

    # ==================== 事件回调 ====================

    def _on_dir_change(self, path: str):
        """目录改变回调"""
        success, msg = self.dir_cmds.cd(path)
        if success:
            self._append_output(f"cd {path}")
        else:
            self._append_output(f"cd 失败: {msg}")
        self._refresh_all()

    def _on_tree_selection_change(self, path: str):
        """文件选择改变：高亮显示文件占用的盘块"""
        self.disk_view.highlight_blocks([])  # 清除高亮
        self._update_fat_chain("请选择文件...")

        entry = self.dir_mgr.find_entry(path)
        if entry and not entry.is_directory():
            chain = self.fat.get_chain(entry.start_block)
            self.disk_view.highlight_blocks(chain)

            # 显示逻辑链条
            chain_str = " -> ".join(f"[{b}]" for b in chain) + " -> [END]"
            self._update_fat_chain(chain_str)

    def _on_file_open(self, path: str):
        """文件编辑回调 (进入编辑模式)"""
        FileEditorDialog(
            parent=self,
            file_path=path,
            file_ops=self.file_ops,
            mode="edit",
            on_close=self._refresh_all,
        )

    def _on_file_open_only(self, path: str):
        """后台打开文件"""
        self.op_log.log(f"OPEN {path}", "header")
        self.op_log.log("解析路径为绝对路径", "step")

        success, msg = self.file_cmds.open(path, mode="r")  # 默认为读模式

        if success:
            entry = self.dir_mgr.find_entry(path)
            if entry:
                self.op_log.log(f"定位文件起始块: Block {entry.start_block}", "step")
            self.op_log.log("初始化读写指针 (r=0, w=EOF)", "step")
            self.op_log.log("添加到 OFT", "step_last")
            self.op_log.log("文件已打开", "success")
        else:
            self.op_log.log(msg, "error")

        self._append_output(msg)
        self._refresh_all()

    def _on_close_file(self, fd: int):
        """从 OFT 关闭文件"""
        entries = self.oft.get_all_entries()
        for f, entry in entries:
            if f == fd:
                success, msg = self.file_cmds.close(entry.path)
                self._append_output(f"{msg} (FD={fd})")
                self._refresh_all()
                return

    def _on_read_file(self, fd: int):
        """从 OFT 读取文件"""
        entries = self.oft.get_all_entries()
        for f, entry in entries:
            if f == fd:
                dialog = ctk.CTkInputDialog(text=f"读取 {entry.path}\n长度:", title="读取文件")
                length_str = dialog.get_input()
                if length_str:
                    try:
                        length = int(length_str)

                        self.op_log.log(f"READ {entry.path} ({length} bytes)", "header")
                        self.op_log.log(f"当前读指针: Block {entry.read_dnum}, Offset {entry.read_bnum}", "step")

                        success, msg = self.file_cmds.read(entry.path, length)

                        # 获取更新后的指针
                        new_entries = self.oft.get_all_entries()
                        for nf, nentry in new_entries:
                            if nf == fd:
                                self.op_log.log(f"从缓冲区读取 {length} 字节", "step")
                                self.op_log.log(f"更新读指针: Block {nentry.read_dnum}, Offset {nentry.read_bnum}", "step_last")
                                break

                        self.op_log.log("读取完成", "success")
                        self._append_output(msg)
                    except ValueError:
                        self._append_output("无效长度")
                self._refresh_all()
                return

    def _on_file_view(self, path: str):
        """文件查看回调 (只读模式，不占用已打开文件表)"""
        FileEditorDialog(
            parent=self,
            file_path=path,
            file_ops=self.file_ops,
            mode="view",
            on_close=self._refresh_all,
        )

    def _on_file_delete(self, path: str):
        """文件删除回调"""
        success, msg = self.file_cmds.delete(path)
        self._append_output(msg)
        self._refresh_all()

    def _on_dir_delete(self, path: str):
        """目录删除回调 (使用 rd 命令)"""
        success, msg = self.dir_cmds.rd(path)
        self._append_output(msg)
        self._refresh_all()

    def _on_new_file(self, parent_path: str):
        """新建文件回调"""
        dialog = ctk.CTkInputDialog(text=f"在 {parent_path} 中新建文件\n文件名 (格式: 名.类型, 如 abc.tx):", title="新建文件")
        name = dialog.get_input()
        if name:
            full_path = f"{parent_path}/{name}".replace("//", "/")

            self.op_log.log(f"CREATE {full_path}", "header")
            self.op_log.log("检查目录项是否重名", "step")

            # 检查坏块 (用于演示)
            bad_blocks = [b for b in range(3, 128) if self.fat.is_bad(b)]
            if bad_blocks:
                self.op_log.log(f"坏块列表 (分配时跳过): {bad_blocks}", "warning")

            self.op_log.log("从 FAT 分配空闲块", "step")

            success, msg = self.file_cmds.create(full_path)

            if success:
                entry = self.dir_mgr.find_entry(full_path)
                if entry:
                    self.op_log.log(f"分配到 Block {entry.start_block}", "step")
                self.op_log.log("写入目录项 (FCB)", "step")
                self.op_log.log("自动打开文件 (加入 OFT)", "step_last")
                self.op_log.log("文件创建成功", "success")
            else:
                self.op_log.log(msg, "error")

            self._append_output(msg)
            self._refresh_all()

    def _on_new_dir(self, parent_path: str):
        """新建目录回调"""
        dialog = ctk.CTkInputDialog(text=f"在 {parent_path} 中新建目录\n目录名 (最多3字符):", title="新建目录")
        name = dialog.get_input()
        if name:
            full_path = f"{parent_path}/{name}".replace("//", "/")
            success, msg = self.dir_cmds.md(full_path)
            self._append_output(msg)
            self._refresh_all()

    def _on_properties(self, path: str):
        """显示属性对话框"""
        entry = self.dir_mgr.find_entry(path)
        if entry:
            PropertiesDialog(
                parent=self,
                file_path=path,
                entry=entry,
                file_ops=self.file_ops,
                on_close=self._refresh_all,
            )
        else:
            self._append_output(f"找不到: {path}")

    def _on_copy(self, source_path: str):
        """复制文件回调"""
        dialog = ctk.CTkInputDialog(text=f"复制 {source_path} 到:\n输入目标路径:", title="复制文件")
        dest_path = dialog.get_input()
        if dest_path:
            success, msg = self.file_cmds.copy(source_path, dest_path)
            self._append_output(msg)
            self._refresh_all()

    def _update_fat_chain(self, text: str):
        """更新 FAT 链条显示"""
        self.fat_chain_text.configure(state="normal")
        self.fat_chain_text.delete("1.0", "end")
        self.fat_chain_text.insert("1.0", text)
        self.fat_chain_text.configure(state="disabled")

    def _mark_bad_block(self, block_num: int):
        """标记坏块"""
        if 3 <= block_num < 128 and self.fat.is_free(block_num):
            self.fat.mark_bad(block_num)
            self.disk.save()
            self._append_output(f"块 {block_num} 已标记为坏块")
            self._refresh_all()

    def _clear_bad_block(self, block_num: int):
        """清除坏块"""
        if 3 <= block_num < 128:
            self.disk.set_fat_entry(block_num, 0)
            self.disk.save()
            self._append_output(f"块 {block_num} 已恢复为空闲")
            self._refresh_all()

    def _on_block_click(self, block_num: int):
        """块点击回调 (打开块检查器)"""
        if block_num is None:
            return

        BlockInspectorDialog(parent=self, disk=self.disk, fat=self.fat, block_num=block_num)

    # ==================== 刷新逻辑 ====================

    def _refresh_open_files(self):
        """刷新已打开文件列表"""
        entries = self.oft.get_all_entries()
        self.open_files_list.update(entries)

    def _refresh_all(self):
        """刷新所有视图"""
        self.disk_view.refresh()
        self.file_tree.refresh()
        self._refresh_open_files()
        self.io_monitor.refresh()
        try:
            self.current_dir_label.configure(text=f"当前目录: {self.dir_mgr.get_current_dir()}")
        except:
            pass  # 忽略初始化时的错误

    def _append_output(self, text: str):
        """添加输出到操作日志"""
        self.op_log.log(text, "info")

    def _open_console(self):
        """打开命令控制台弹窗"""
        if self.console_dialog is None or not self.console_dialog.window.winfo_exists():
            self.console_dialog = ConsoleDialog(parent=self, on_command=self._run_command)

    # ==================== 命令执行 ====================
    # (Rest of the file remains same, methods _run_command approx line 294 onwards)

    # ==================== 命令执行 ====================

    def _run_command(self, command_line: str) -> str:
        """运行命令"""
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
                self._format_disk()
                return ""
            elif cmd == "pwd":
                success, msg = True, self.dir_mgr.get_current_dir()
            elif cmd == "help":
                success, msg = True, "md rd dir cd create delete open close read write type change format markbad clearbad pwd help"
            elif cmd == "clear":
                self.console.clear()
                return ""
            # 坏块管理命令
            elif cmd == "markbad":
                if args:
                    try:
                        block_num = int(args[0])
                        if 3 <= block_num < 128:
                            if self.fat.is_free(block_num):
                                self.fat.mark_bad(block_num)
                                self.disk.save()
                                success, msg = True, f"块 {block_num} 已标记为坏块"
                            else:
                                success, msg = False, f"块 {block_num} 不是空闲块"
                        else:
                            success, msg = False, "块号必须在 3-127 范围内"
                    except ValueError:
                        success, msg = False, "无效的块号"
                else:
                    success, msg = False, "用法: markbad <块号>"
            elif cmd == "clearbad":
                if args:
                    try:
                        block_num = int(args[0])
                        if 3 <= block_num < 128:
                            self.disk.set_fat_entry(block_num, 0)
                            self.disk.save()
                            success, msg = True, f"块 {block_num} 已恢复为空闲"
                        else:
                            success, msg = False, "块号必须在 3-127 范围内"
                    except ValueError:
                        success, msg = False, "无效的块号"
                else:
                    success, msg = False, "用法: clearbad <块号>"
            else:
                success, msg = False, f"未知命令: {cmd}"

            self._refresh_all()
            return msg

        except IndexError:
            return f"命令 {cmd} 缺少参数"
        except Exception as e:
            return f"执行错误: {str(e)}"

    # ==================== 系统操作 ====================

    def _format_disk(self):
        """格式化磁盘"""
        self.disk.format()
        self.oft.clear()
        self.buffer.clear()
        self._append_output("磁盘已格式化")
        self._refresh_all()

    def _save_disk(self):
        """保存磁盘"""
        self.disk.save()
        self._append_output("磁盘已保存")

    def _show_badblock_dialog(self):
        """显示坏块管理对话框"""
        dialog = ctk.CTkInputDialog(text="输入要标记为坏块的块号 (3-127):\n(输入块号标记坏块，输入 clear:块号 清除坏块)", title="坏块管理")
        result = dialog.get_input()
        if result:
            result = result.strip()
            if result.startswith("clear:"):
                try:
                    block_num = int(result[6:])
                    if 3 <= block_num < 128:
                        self.disk.set_fat_entry(block_num, 0)
                        self.disk.save()
                        self._append_output(f"块 {block_num} 已从坏块恢复为空闲")
                    else:
                        self._append_output("块号必须在 3-127 范围内")
                except ValueError:
                    self._append_output("无效的块号")
            else:
                try:
                    block_num = int(result)
                    if 3 <= block_num < 128:
                        if self.fat.is_free(block_num):
                            self.fat.mark_bad(block_num)
                            self.disk.save()
                            self._append_output(f"块 {block_num} 已标记为坏块")
                        else:
                            self._append_output(f"块 {block_num} 不是空闲块，无法标记为坏块")
                    else:
                        self._append_output("块号必须在 3-127 范围内")
                except ValueError:
                    self._append_output("无效的块号")
        self._refresh_all()


if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
