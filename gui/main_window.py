# gui/main_window.py
"""
主窗口 - 模拟磁盘文件系统 GUI
"""

import os
import sys
import tkinter as tk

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
    DATA_START_BLOCK,
    FAT_BAD_MAX,
    FAT_BAD_MIN,
    FAT_END,
    FAT_FREE,
    ROOT_DIR_BLOCK,
    TOTAL_BLOCKS,
)
from core.directory import DirectoryManager
from core.disk import VirtualDisk
from core.fat import FAT
from core.file_ops import FileOperations
from core.open_file_table import OpenFileTable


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
            self.menu_frame, text="模拟坏块", width=90, command=self._show_badblock_dialog, fg_color="#e74c3c", hover_color="#c0392b"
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

        ctk.CTkLabel(self.left_panel, text="目录结构", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)

        self.tree_text = ctk.CTkTextbox(self.left_panel, width=230)
        self.tree_text.pack(fill="both", expand=True, padx=5, pady=5)

        # 右侧容器
        self.right_container = ctk.CTkFrame(self.main_container)
        self.right_container.pack(side="right", fill="both", expand=True, padx=5, pady=5)

        # 上半部分：磁盘视图 + 已打开文件表
        self.top_panel = ctk.CTkFrame(self.right_container)
        self.top_panel.pack(fill="both", expand=True, padx=5, pady=5)

        # 磁盘视图
        self.disk_frame = ctk.CTkFrame(self.top_panel)
        self.disk_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        ctk.CTkLabel(self.disk_frame, text="磁盘块视图 (16×8)", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=5)

        # 使用标准 tkinter Canvas，设置为自动扩展填充可用空间
        self.disk_canvas = tk.Canvas(self.disk_frame, bg="#2b2b2b", highlightthickness=0)
        self.disk_canvas.pack(fill="both", expand=True, padx=10, pady=10)
        # 绑定 Canvas 大小变化事件，以便在窗口调整时重新绘制
        self.disk_canvas.bind("<Configure>", lambda e: self._draw_disk_view())

        # 图例
        self.legend_frame = ctk.CTkFrame(self.disk_frame)
        self.legend_frame.pack(pady=5)

        legends = [("FAT/根目录", "#3498db"), ("已用", "#2ecc71"), ("空闲", "#7f8c8d"), ("坏块", "#e74c3c")]
        for text, color in legends:
            f = ctk.CTkFrame(self.legend_frame)
            f.pack(side="left", padx=10)
            legend_canvas = tk.Canvas(f, width=20, height=20, bg="#2b2b2b", highlightthickness=0)
            legend_canvas.create_rectangle(2, 2, 18, 18, fill=color, outline="")
            legend_canvas.pack(side="left")
            ctk.CTkLabel(f, text=text, font=ctk.CTkFont(size=12)).pack(side="left", padx=5)

        # 已打开文件表
        self.open_files_frame = ctk.CTkFrame(self.top_panel, width=300)
        self.open_files_frame.pack(side="right", fill="y", padx=5, pady=5)
        self.open_files_frame.pack_propagate(False)

        ctk.CTkLabel(self.open_files_frame, text="已打开文件", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10)

        self.open_files_text = ctk.CTkTextbox(self.open_files_frame, width=280, height=200)
        self.open_files_text.pack(fill="both", expand=True, padx=5, pady=5)

        # 下半部分：命令行控制台
        self.console_frame = ctk.CTkFrame(self.right_container, height=200)
        self.console_frame.pack(fill="x", padx=5, pady=5)
        self.console_frame.pack_propagate(False)

        ctk.CTkLabel(self.console_frame, text="命令控制台", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=5)

        # 输出区域
        self.console_output = ctk.CTkTextbox(self.console_frame, height=120)
        self.console_output.pack(fill="x", padx=10, pady=5)
        self.console_output.configure(state="disabled")

        # 输入区域
        self.input_frame = ctk.CTkFrame(self.console_frame)
        self.input_frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(self.input_frame, text=">").pack(side="left", padx=5)

        self.command_entry = ctk.CTkEntry(self.input_frame, width=500)
        self.command_entry.pack(side="left", fill="x", expand=True, padx=5)
        self.command_entry.bind("<Return>", self._execute_command)

        ctk.CTkButton(self.input_frame, text="执行", width=80, command=self._execute_command).pack(side="right", padx=5)

    def _draw_disk_view(self):
        """绘制磁盘块视图"""
        self.disk_canvas.delete("all")

        cols = 16
        rows = 8
        padding = 5

        # 获取 Canvas 的实际可用大小
        canvas_width = self.disk_canvas.winfo_width()
        canvas_height = self.disk_canvas.winfo_height()

        # 如果 Canvas 尚未完成布局，使用默认值
        if canvas_width <= 1 or canvas_height <= 1:
            return

        # 计算每个块的大小，使其能够填满可用空间
        available_width = canvas_width - 20  # 左右各留 10 像素边距
        available_height = canvas_height - 20  # 上下各留 10 像素边距

        block_with_padding_w = available_width / cols
        block_with_padding_h = available_height / rows

        # 为保持正方形块，取较小值
        block_with_padding = min(block_with_padding_w, block_with_padding_h)
        block_size = max(block_with_padding - padding, 10)  # 确保块至少有 10 像素

        # 计算起始偏移量，使网格居中
        total_width = cols * (block_size + padding)
        total_height = rows * (block_size + padding)
        offset_x = (canvas_width - total_width) / 2
        offset_y = (canvas_height - total_height) / 2

        # 根据块大小动态设置字体
        font_size = max(int(block_size / 3.5), 6)

        for i in range(TOTAL_BLOCKS):
            row = i // cols
            col = i % cols

            x1 = col * (block_size + padding) + offset_x
            y1 = row * (block_size + padding) + offset_y
            x2 = x1 + block_size
            y2 = y1 + block_size

            # 确定颜色
            fat_value = self.disk.get_fat_entry(i)

            if i <= 2:  # FAT 和根目录
                color = "#3498db"
            elif FAT_BAD_MIN <= fat_value <= FAT_BAD_MAX:
                color = "#e74c3c"
            elif fat_value == FAT_FREE:
                color = "#7f8c8d"
            else:
                color = "#2ecc71"

            # 绑定点击事件用于右键菜单
            tag_id = f"block_{i}"
            self.disk_canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="#444", tags=(tag_id,))
            self.disk_canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=str(i), fill="white", font=("Arial", font_size), tags=(tag_id,))

            # 绑定右键事件（Windows上通常是Button-3）
            self.disk_canvas.tag_bind(tag_id, "<Button-3>", lambda e, b=i: self._show_context_menu(e, b))

    def _show_context_menu(self, event, block_num):
        """显示右键菜单"""
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(
            label=f"块 {block_num} 信息", command=lambda: self._append_output(f"块 {block_num}: FAT={self.disk.get_fat_entry(block_num)}")
        )
        menu.add_separator()

        if self.fat.is_free(block_num):
            menu.add_command(label="标记为坏块", command=lambda: self._mark_bad_block(block_num))
        elif self.fat.is_bad(block_num):
            menu.add_command(label="清除坏块标记", command=lambda: self._clear_bad_block(block_num))

        menu.post(event.x_root, event.y_root)

    def _mark_bad_block(self, block_num):
        if 3 <= block_num < 128:
            self.fat.mark_bad(block_num)
            self.disk.save()
            self._append_output(f"块 {block_num} 已标记为坏块")
            self._refresh_all()

    def _clear_bad_block(self, block_num):
        if 3 <= block_num < 128:
            self.disk.set_fat_entry(block_num, 0)
            self.disk.save()
            self._append_output(f"块 {block_num} 已恢复为空闲")
            self._refresh_all()

    def _refresh_tree(self):
        """刷新目录树"""
        self.tree_text.configure(state="normal")
        self.tree_text.delete("1.0", "end")

        def build_tree(path, indent=0):
            lines = []
            entries = self.dir_mgr.list_dir(path)

            for entry in entries:
                prefix = "  " * indent
                icon = "📁" if entry.is_directory() else "📄"
                name = entry.get_full_name()
                lines.append(f"{prefix}{icon} {name}")

                if entry.is_directory():
                    subpath = f"{path}/{name}".replace("//", "/")
                    lines.extend(build_tree(subpath, indent + 1))

            return lines

        lines = ["📁 / (根目录)"]
        lines.extend(build_tree("/"))

        self.tree_text.insert("1.0", "\n".join(lines))
        self.tree_text.configure(state="disabled")

    def _refresh_open_files(self):
        """刷新已打开文件列表"""
        self.open_files_text.configure(state="normal")
        self.open_files_text.delete("1.0", "end")

        entries = self.oft.get_all_entries()
        if not entries:
            self.open_files_text.insert("1.0", "无打开的文件")
        else:
            for fd, entry in entries:
                mode = "读" if entry.mode == 0 else "写"
                line = f"[fd={fd}] {entry.path}\n  模式:{mode}, 长度:{entry.length}字节\n\n"
                self.open_files_text.insert("end", line)

        self.open_files_text.configure(state="disabled")

    def _refresh_all(self):
        """刷新所有视图"""
        self._draw_disk_view()
        self._refresh_tree()
        self._refresh_open_files()
        self.current_dir_label.configure(text=f"当前目录: {self.dir_mgr.get_current_dir()}")

    def _append_output(self, text):
        """添加输出到控制台"""
        self.console_output.configure(state="normal")
        self.console_output.insert("end", text + "\n")
        self.console_output.see("end")
        self.console_output.configure(state="disabled")

    def _execute_command(self, event=None):
        """执行命令"""
        command = self.command_entry.get().strip()
        if not command:
            return

        self.command_entry.delete(0, "end")
        self._append_output(f"> {command}")

        # 解析并执行命令
        result = self._run_command(command)
        if result:
            self._append_output(result)

        self._refresh_all()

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
                self.console_output.configure(state="normal")
                self.console_output.delete("1.0", "end")
                self.console_output.configure(state="disabled")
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

            return msg

        except IndexError:
            return f"命令 {cmd} 缺少参数"
        except Exception as e:
            return f"执行错误: {str(e)}"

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
                # 清除坏块
                try:
                    block_num = int(result[6:])
                    if 3 <= block_num < 128:
                        self.disk.set_fat_entry(block_num, 0)  # 设为空闲
                        self.disk.save()
                        self._append_output(f"块 {block_num} 已从坏块恢复为空闲")
                    else:
                        self._append_output("块号必须在 3-127 范围内")
                except ValueError:
                    self._append_output("无效的块号")
            else:
                # 标记坏块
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
