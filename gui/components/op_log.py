# gui/components/op_log.py
"""
操作日志组件
用于显示文件系统操作的详细步骤日志
"""

import tkinter as tk
from datetime import datetime
from tkinter import ttk
from typing import List

try:
    import customtkinter as ctk
except ImportError:
    ctk = None


class OpLogComponent:
    """
    操作日志面板
    显示每个操作的详细步骤，支持缩进和分类
    """
    
    # 日志级别对应的颜色和符号
    LEVEL_STYLES = {
        "info": ("ℹ️", "#3498db"),
        "success": ("✅", "#2ecc71"),
        "warning": ("⚠️", "#f39c12"),
        "error": ("❌", "#e74c3c"),
        "step": ("├─", "#95a5a6"),
        "step_last": ("└─", "#95a5a6"),
        "header": ("📋", "#9b59b6"),
    }
    
    def __init__(self, parent):
        self.parent = parent
        self.logs: List[str] = []
        
        self.frame = ctk.CTkFrame(self.parent) if ctk else tk.Frame(self.parent)
        self.frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        self._create_widgets()
        
    def _create_widgets(self):
        # 标题栏
        header = ctk.CTkFrame(self.frame, fg_color="transparent") if ctk else tk.Frame(self.frame)
        header.pack(fill="x", padx=5, pady=2)
        
        if ctk:
            title = ctk.CTkLabel(header, text="📋 操作日志 (Op Log)", font=ctk.CTkFont(size=12, weight="bold"))
        else:
            title = tk.Label(header, text="📋 操作日志 (Op Log)", font=("Arial", 11, "bold"))
        title.pack(side="left", padx=5)
        
        # 清除按钮
        if ctk:
            clear_btn = ctk.CTkButton(header, text="清空", width=50, height=24, command=self.clear)
        else:
            clear_btn = tk.Button(header, text="清空", command=self.clear)
        clear_btn.pack(side="right", padx=5)
        
        # 日志文本框
        if ctk:
            self.log_text = ctk.CTkTextbox(self.frame, font=ctk.CTkFont(family="Consolas", size=11), height=120)
        else:
            self.log_text = tk.Text(self.frame, font=("Consolas", 10), height=8, bg="#1e1e1e", fg="white")
        self.log_text.pack(fill="both", expand=True, padx=5, pady=5)
        self.log_text.configure(state="disabled")
        
    def log(self, message: str, level: str = "info", indent: int = 0):
        """
        添加日志条目
        
        Args:
            message: 日志消息
            level: 日志级别 (info, success, warning, error, step, step_last, header)
            indent: 缩进级别
        """
        symbol, color = self.LEVEL_STYLES.get(level, ("", "#ffffff"))
        
        # 构建缩进
        indent_str = "  " * indent
        
        # 构建完整日志行
        timestamp = datetime.now().strftime("%H:%M:%S")
        if level == "header":
            log_line = f"\n[{timestamp}] {symbol} {message}\n"
        elif level in ("step", "step_last"):
            log_line = f"  {indent_str}{symbol} {message}\n"
        else:
            log_line = f"[{timestamp}] {symbol} {message}\n"
        
        self.logs.append(log_line)
        
        # 更新显示
        self.log_text.configure(state="normal")
        self.log_text.insert("end", log_line)
        self.log_text.see("end")  # 滚动到底部
        self.log_text.configure(state="disabled")
        
    def log_operation(self, op_name: str, steps: List[str], success: bool = True):
        """
        记录一个完整操作及其步骤
        
        Args:
            op_name: 操作名称
            steps: 步骤列表
            success: 是否成功
        """
        self.log(op_name, "header")
        for i, step in enumerate(steps):
            is_last = (i == len(steps) - 1)
            self.log(step, "step_last" if is_last else "step")
        
        if success:
            self.log("操作完成", "success", indent=0)
        else:
            self.log("操作失败", "error", indent=0)
            
    def clear(self):
        """清空日志"""
        self.logs = []
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
