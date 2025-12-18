# gui/dialogs/console_dialog.py
"""
命令行控制台弹窗
独立窗口版本的控制台
"""

import tkinter as tk
from typing import Callable

try:
    import customtkinter as ctk
except ImportError:
    ctk = None


class ConsoleDialog:
    """
    控制台弹窗
    提供命令输入框和输出区域
    """

    def __init__(self, parent, on_command: Callable[[str], str]):
        """
        初始化控制台弹窗

        Args:
            parent: 父窗口
            on_command: 命令执行回调
        """
        self.parent = parent
        self.on_command = on_command

        self._create_window()

    def _create_window(self):
        """创建窗口"""
        if ctk:
            self.window = ctk.CTkToplevel(self.parent)
        else:
            self.window = tk.Toplevel(self.parent)

        self.window.title("命令控制台")
        self.window.geometry("600x400")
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
        self.entry.bind("<Return>", self._execute_command)
        self.entry.focus_set()

        if ctk:
            ctk.CTkButton(input_frame, text="执行", width=80, command=self._execute_command).pack(side="right", padx=5)
            ctk.CTkButton(input_frame, text="清空", width=60, command=self.clear, fg_color="#7f8c8d").pack(side="right", padx=5)
        else:
            tk.Button(input_frame, text="执行", command=self._execute_command).pack(side="right", padx=5)
            tk.Button(input_frame, text="清空", command=self.clear).pack(side="right", padx=5)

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
