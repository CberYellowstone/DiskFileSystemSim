# gui/components/io_monitor.py
"""
IO 监控组件
用于实时显示读写缓冲区 (BufferManager) 的状态和内容
"""

import tkinter as tk
from tkinter import ttk
from typing import Optional

try:
    import customtkinter as ctk
except ImportError:
    ctk = None


class IOMonitorComponent:
    """
    IO 监控器组件
    显示内存中的读/写缓冲区细节
    """

    def __init__(self, parent, buffer_mgr):
        self.parent = parent
        self.buffer = buffer_mgr

        self.frame = ctk.CTkFrame(self.parent) if ctk else tk.Frame(self.parent)
        self.frame.pack(fill="both", expand=True, padx=5, pady=5)

        self._create_widgets()

    def _create_widgets(self):
        # 标题
        if ctk:
            title = ctk.CTkLabel(self.frame, text="💻 系统 IO 监控 (内核缓冲区)", font=ctk.CTkFont(size=14, weight="bold"))
        else:
            title = tk.Label(self.frame, text="💻 系统 IO 监控 (内核缓冲区)", font=("Arial", 11, "bold"))
        title.pack(anchor="w", padx=10, pady=5)

        # 左右分栏容器
        split_frame = ctk.CTkFrame(self.frame, fg_color="transparent") if ctk else tk.Frame(self.frame)
        split_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # --- 读缓冲区 (左) ---
        self.read_frame = ctk.CTkFrame(split_frame) if ctk else tk.Frame(split_frame, bg="#2d2d2d")
        self.read_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        self.read_title = (
            ctk.CTkLabel(self.read_frame, text="[ 读缓冲区 ]", font=ctk.CTkFont(size=12, weight="bold"))
            if ctk
            else tk.Label(self.read_frame, text="[ 读缓冲区 ]")
        )
        self.read_title.pack(anchor="w", padx=10, pady=2)

        self.read_info = ctk.CTkLabel(self.read_frame, text="状态: 无效") if ctk else tk.Label(self.read_frame, text="状态: 无效")
        self.read_info.pack(anchor="w", padx=10)

        self.read_hex = (
            ctk.CTkTextbox(self.read_frame, font=ctk.CTkFont(family="Consolas", size=11), height=80)
            if ctk
            else tk.Text(self.read_frame, height=5, font=("Consolas", 10))
        )
        self.read_hex.pack(fill="both", expand=True, padx=5, pady=5)

        # --- 写缓冲区 (右) ---
        self.write_frame = ctk.CTkFrame(split_frame) if ctk else tk.Frame(split_frame, bg="#2d2d2d")
        self.write_frame.pack(side="right", fill="both", expand=True, padx=5, pady=5)

        self.write_title = (
            ctk.CTkLabel(self.write_frame, text="[ 写缓冲区 ]", font=ctk.CTkFont(size=12, weight="bold"))
            if ctk
            else tk.Label(self.write_frame, text="[ 写缓冲区 ]")
        )
        self.write_title.pack(anchor="w", padx=10, pady=2)

        self.write_info = ctk.CTkLabel(self.write_frame, text="状态: 空闲") if ctk else tk.Label(self.write_frame, text="状态: 空闲")
        self.write_info.pack(anchor="w", padx=10)

        self.write_hex = (
            ctk.CTkTextbox(self.write_frame, font=ctk.CTkFont(family="Consolas", size=11), height=80)
            if ctk
            else tk.Text(self.write_frame, height=5, font=("Consolas", 10))
        )
        self.write_hex.pack(fill="both", expand=True, padx=5, pady=5)

    def refresh(self):
        """同步 BufferManager 状态并更新显示"""
        # 1. 更新读缓存
        r_status = f"块号: {self.buffer.read_block_num} | 有效: {'是' if self.buffer.read_valid else '否'}"
        self.read_info.configure(text=r_status)

        self.read_hex.configure(state="normal")
        self.read_hex.delete("1.0", "end")
        if self.buffer.read_valid:
            self.read_hex.insert("1.0", self._format_hex(self.buffer.buffer1))
            if ctk:
                self.read_frame.configure(fg_color="#1a3a3a")  # 浅暗绿表示活跃
        else:
            if ctk:
                self.read_frame.configure(fg_color="transparent")

        self.read_hex.configure(state="disabled")

        # 2. 更新写缓存
        w_status = f"块号: {self.buffer.write_block_num} | Dirty: {'!!! 是 !!!' if self.buffer.write_dirty else '否'}"
        self.write_info.configure(text=w_status)

        self.write_hex.configure(state="normal")
        self.write_hex.delete("1.0", "end")
        if self.buffer.write_block_num != -1:
            self.write_hex.insert("1.0", self._format_hex(self.buffer.buffer2))
            # 如果是 Dirty 状态，变红提醒刷盘
            if self.buffer.write_dirty:
                if ctk:
                    self.write_frame.configure(fg_color="#4a1a1a")  # 暗红
            else:
                if ctk:
                    self.write_frame.configure(fg_color="#1a3a1a")  # 暗绿（已刷盘或干净）
        else:
            if ctk:
                self.write_frame.configure(fg_color="transparent")

        self.write_hex.configure(state="disabled")

    def _format_hex(self, data: bytearray) -> str:
        """简化的 Hex 格式化用于小面板"""
        res = ""
        for i in range(0, len(data), 16):
            chunk = data[i : i + 16]
            hex_part = " ".join(f"{b:02X}" for b in chunk)
            res += f"{hex_part}\n"
        return res
