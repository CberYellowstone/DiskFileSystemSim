# gui/components/console.py
"""
命令行控制台组件
提供命令输入和输出显示
"""

import tkinter as tk
from typing import Callable

try:
    import customtkinter as ctk
except ImportError:
    ctk = None


class ConsoleComponent:
    """
    控制台组件
    提供命令输入框和输出区域
    """

    def __init__(self, parent: tk.Widget, on_command: Callable[[str], str]):
        """
        初始化控制台组件

        Args:
            parent: 父容器
            on_command: 命令执行回调，接收命令字符串，返回结果字符串
        """
        self.parent = parent
        self.on_command = on_command

        self._create_widgets()

    def _create_widgets(self):
        """创建组件"""
        # 主框架
        self.frame = ctk.CTkFrame(self.parent, height=200) if ctk else tk.Frame(self.parent, bg="#2b2b2b", height=200)
        self.frame.pack(fill="x", padx=5, pady=5)
        self.frame.pack_propagate(False)

        # 标题
        if ctk:
            ctk.CTkLabel(self.frame, text="命令控制台", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=5)
        else:
            tk.Label(self.frame, text="命令控制台", bg="#2b2b2b", fg="white", font=("Arial", 12, "bold")).pack(pady=5)

        # 输出区域
        if ctk:
            self.output = ctk.CTkTextbox(self.frame, height=120)
        else:
            self.output = tk.Text(self.frame, height=8, bg="#1e1e1e", fg="white", font=("Consolas", 10))
        self.output.pack(fill="x", padx=10, pady=5)
        if ctk:
            self.output.configure(state="disabled")
        else:
            self.output.config(state="disabled")

        # 输入区域
        input_frame = ctk.CTkFrame(self.frame) if ctk else tk.Frame(self.frame, bg="#2b2b2b")
        input_frame.pack(fill="x", padx=10, pady=5)

        if ctk:
            ctk.CTkLabel(input_frame, text=">").pack(side="left", padx=5)
            self.entry = ctk.CTkEntry(input_frame, width=500)
        else:
            tk.Label(input_frame, text=">", bg="#2b2b2b", fg="white").pack(side="left", padx=5)
            self.entry = tk.Entry(input_frame, bg="#1e1e1e", fg="white", font=("Consolas", 10))
        self.entry.pack(side="left", fill="x", expand=True, padx=5)
        self.entry.bind("<Return>", self._execute_command)

        if ctk:
            ctk.CTkButton(input_frame, text="执行", width=80, command=self._execute_command).pack(side="right", padx=5)
        else:
            tk.Button(input_frame, text="执行", command=self._execute_command).pack(side="right", padx=5)

    def _execute_command(self, event=None):
        """执行命令"""
        command = self.entry.get().strip()
        if not command:
            return

        self.entry.delete(0, "end")
        self.append_output(f"> {command}")

        result = self.on_command(command)
        if result:
            self.append_output(result)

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
