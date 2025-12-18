# gui/dialogs/console_dialog.py
"""
命令行控制台弹窗
支持: Tab 补全, 上下历史, 智能帮助
"""

import tkinter as tk
from typing import Callable, List, Optional

try:
    import customtkinter as ctk
except ImportError:
    ctk = None


# 命令定义: (命令名, 简短说明, 详细用法)
# 根据《操作系统分析与设计实习》指导书 - 题目五
COMMAND_DEFINITIONS = {
    # === 目录操作命令 (3个) ===
    "md": ("建立目录", "md <目录名>\n  在当前目录下创建新目录\n  示例: md subdir"),
    "dir": ("显示目录内容", "dir [路径]\n  不带参数: 列出当前目录\n  带参数: 列出指定目录\n  示例: dir, dir /subdir"),
    "rd": ("删除空目录", "rd <目录名>\n  删除空目录\n  示例: rd subdir"),
    "cd": ("切换目录", "cd [路径]\n  不带参数: 切换到根目录 /\n  带参数: 切换到指定路径\n  示例: cd /subdir, cd .., cd"),
    # === 文件操作命令 (8个) ===
    "create": (
        "建立文件",
        "create <文件名>\n  在当前目录下创建新文件\n  文件名格式: 名称.扩展名 (最多3+2字符)\n  创建后自动打开 (加入 OFT)\n  示例: create test.tx",
    ),
    "open": (
        "打开文件",
        "open <文件名> [模式]\n  模式: r=读 (默认), w=写\n  打开后加入已打开文件表 (OFT)\n  示例: open test.tx, open test.tx w",
    ),
    "read": ("读文件", "read <文件名> [长度]\n  从读指针位置读取指定字节 (默认 64)\n  文件需先以 r 模式打开\n  示例: read test.tx 10"),
    "write": ("写文件", "write <文件名> <内容>\n  将内容写入文件\n  文件需先以 w 模式打开\n  示例: write test.tx HelloWorld"),
    "close": ("关闭文件", "close <文件名>\n  关闭已打开的文件, 从 OFT 移除\n  写模式时会自动追加 EOF 标记 '#'\n  示例: close test.tx"),
    "delete": ("删除文件", "delete <文件名>\n  删除指定文件 (文件不能处于打开状态)\n  示例: delete test.tx"),
    "typefile": ("显示文件内容", "typefile <文件名>\n  显示文件的全部内容\n  示例: typefile test.tx"),
    "change": ("改变文件属性", "change <文件名> <属性>\n  属性值: r=只读, s=系统, n=普通\n  示例: change test.tx r"),
    # === 系统命令 ===
    "format": ("格式化磁盘", "format\n  警告: 将清除所有数据!\n  重新初始化 FAT 表和根目录"),
    "markbad": ("标记坏块", "markbad <块号>\n  将指定块标记为坏块\n  块号范围: 3-127, 且必须是空闲块\n  示例: markbad 50"),
    "clearbad": ("清除坏块标记", "clearbad <块号>\n  将坏块恢复为空闲块\n  块号范围: 3-127\n  示例: clearbad 50"),
    # === 控制台命令 ===
    "help": ("显示帮助信息", "help [命令名]\n  不带参数: 显示所有命令列表\n  带参数: 显示指定命令的详细用法\n  示例: help, help create"),
    "clear": ("清空输出", "clear\n  清空控制台输出区域"),
    "exit": ("退出控制台", "exit\n  关闭控制台窗口"),
}

COMMANDS = list(COMMAND_DEFINITIONS.keys())


class ConsoleDialog:
    """
    控制台弹窗
    支持 Tab 补全, 上下历史
    """

    def __init__(self, parent, on_command: Callable[[str], str], dir_mgr=None):
        """
        初始化控制台弹窗

        Args:
            parent: 父窗口
            on_command: 命令执行回调
            dir_mgr: 目录管理器 (用于路径补全)
        """
        self.parent = parent
        self.on_command = on_command
        self.dir_mgr = dir_mgr

        # 命令历史
        self.history: List[str] = []
        self.history_index: int = -1

        self._create_window()

    def _create_window(self):
        """创建窗口"""
        if ctk:
            self.window = ctk.CTkToplevel(self.parent)
        else:
            self.window = tk.Toplevel(self.parent)

        self.window.title("命令控制台 (Tab=补全, ↑↓=历史)")
        self.window.geometry("700x450")
        self.window.transient(self.parent)

        # 输出区域
        if ctk:
            self.output = ctk.CTkTextbox(self.window, font=ctk.CTkFont(family="Consolas", size=12))
        else:
            self.output = tk.Text(self.window, bg="#1e1e1e", fg="white", font=("Consolas", 11))
        self.output.pack(fill="both", expand=True, padx=10, pady=10)
        if ctk:
            self.output.configure(state="disabled")
        else:
            self.output.config(state="disabled")

        # 输入区域
        input_frame = ctk.CTkFrame(self.window) if ctk else tk.Frame(self.window, bg="#2b2b2b")
        input_frame.pack(fill="x", padx=10, pady=10)

        if ctk:
            ctk.CTkLabel(input_frame, text=">", font=ctk.CTkFont(size=14)).pack(side="left", padx=5)
            self.entry = ctk.CTkEntry(input_frame, font=ctk.CTkFont(family="Consolas", size=13))
        else:
            tk.Label(input_frame, text=">", bg="#2b2b2b", fg="white").pack(side="left", padx=5)
            self.entry = tk.Entry(input_frame, bg="#1e1e1e", fg="white", font=("Consolas", 12))
        self.entry.pack(side="left", fill="x", expand=True, padx=5)

        # 绑定事件
        self.entry.bind("<Return>", self._execute_command)
        self.entry.bind("<Tab>", self._on_tab)
        self.entry.bind("<Up>", self._on_up)
        self.entry.bind("<Down>", self._on_down)
        self.entry.focus_set()

        if ctk:
            ctk.CTkButton(input_frame, text="执行", width=80, command=self._execute_command).pack(side="right", padx=5)
            ctk.CTkButton(input_frame, text="清空", width=60, command=self.clear, fg_color="#7f8c8d").pack(side="right", padx=5)
        else:
            tk.Button(input_frame, text="执行", command=self._execute_command).pack(side="right", padx=5)
            tk.Button(input_frame, text="清空", command=self.clear).pack(side="right", padx=5)

        # 显示欢迎信息
        self.append_output("欢迎使用命令控制台! 输入 help 查看命令列表.")
        self.append_output("提示: Tab=补全命令, ↑↓=切换历史记录\n")

    def _on_tab(self, event):
        """Tab 补全"""
        current = self.entry.get().strip()
        if not current:
            return "break"

        parts = current.split()
        if len(parts) == 1:
            # 补全命令名
            matches = [cmd for cmd in COMMANDS if cmd.startswith(parts[0])]
            if len(matches) == 1:
                self.entry.delete(0, "end")
                self.entry.insert(0, matches[0] + " ")
            elif len(matches) > 1:
                self.append_output(f"可选: {', '.join(matches)}")

        return "break"  # 阻止默认 Tab 行为

    def _on_up(self, event):
        """上箭头: 上一条历史"""
        if not self.history:
            return "break"

        if self.history_index == -1:
            self.history_index = len(self.history) - 1
        elif self.history_index > 0:
            self.history_index -= 1

        self.entry.delete(0, "end")
        self.entry.insert(0, self.history[self.history_index])
        return "break"

    def _on_down(self, event):
        """下箭头: 下一条历史"""
        if not self.history:
            return "break"

        if self.history_index == -1:
            return "break"
        elif self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.entry.delete(0, "end")
            self.entry.insert(0, self.history[self.history_index])
        else:
            self.history_index = -1
            self.entry.delete(0, "end")
        return "break"

    def _execute_command(self, event=None):
        """执行命令"""
        command = self.entry.get().strip()
        if not command:
            return

        # 添加到历史
        if not self.history or self.history[-1] != command:
            self.history.append(command)
        self.history_index = -1

        self.entry.delete(0, "end")
        self.append_output(f"> {command}")

        # 内置命令处理
        parts = command.split()
        cmd = parts[0].lower()

        if cmd == "help":
            self._handle_help(parts[1] if len(parts) > 1 else None)
            return
        elif cmd == "exit":
            self.window.destroy()
            return
        elif cmd == "clear":
            self.clear()
            return

        result = self.on_command(command)
        if result:
            self.append_output(result)

    def _handle_help(self, cmd_name: Optional[str]):
        """处理 help 命令"""
        if cmd_name is None:
            # 显示所有命令
            self.append_output("\n=== 可用命令 ===")
            for cmd, (desc, _) in COMMAND_DEFINITIONS.items():
                self.append_output(f"  {cmd:<10} - {desc}")
            self.append_output("\n输入 help <命令> 查看详细用法\n")
        else:
            # 显示指定命令的详细帮助
            cmd_name = cmd_name.lower()
            if cmd_name in COMMAND_DEFINITIONS:
                desc, usage = COMMAND_DEFINITIONS[cmd_name]
                self.append_output(f"\n=== {cmd_name} ===")
                self.append_output(f"说明: {desc}")
                self.append_output(f"用法:\n{usage}\n")
            else:
                self.append_output(f"未知命令: {cmd_name}")

    def append_output(self, text: str):
        """添加输出"""
        if ctk:
            self.output.configure(state="normal")
            self.output.insert("end", text + "\n")
            self.output.see("end")
            self.output.configure(state="disabled")
        else:
            self.output.config(state="normal")
            self.output.insert("end", text + "\n")
            self.output.see("end")
            self.output.config(state="disabled")

    def clear(self):
        """清空输出"""
        if ctk:
            self.output.configure(state="normal")
            self.output.delete("1.0", "end")
            self.output.configure(state="disabled")
        else:
            self.output.config(state="normal")
            self.output.delete("1.0", "end")
            self.output.config(state="disabled")
