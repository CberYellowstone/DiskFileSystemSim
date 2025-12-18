# gui/dialogs/properties.py
"""
文件属性对话框
查看和修改文件属性（只读、系统、普通）
"""

import tkinter as tk

try:
    import customtkinter as ctk
except ImportError:
    ctk = None

from core.constants import ATTR_DIRECTORY, ATTR_NORMAL, ATTR_READONLY, ATTR_SYSTEM


class PropertiesDialog:
    """
    文件属性对话框
    显示文件信息并允许修改属性
    """

    def __init__(self, parent, file_path: str, entry, file_ops, on_close=None):
        """
        初始化属性对话框

        Args:
            parent: 父窗口
            file_path: 文件路径
            entry: DirectoryEntry 对象
            file_ops: FileOperations 实例
            on_close: 关闭时的回调
        """
        self.parent = parent
        self.file_path = file_path
        self.entry = entry
        self.file_ops = file_ops
        self.on_close = on_close

        self._create_window()

    def _create_window(self):
        """创建属性窗口"""
        if ctk:
            self.window = ctk.CTkToplevel(self.parent)
        else:
            self.window = tk.Toplevel(self.parent)

        self.window.title(f"属性: {self.file_path}")
        self.window.geometry("350x400")
        self.window.transient(self.parent)
        self.window.resizable(False, False)

        # 文件信息区
        info_frame = ctk.CTkFrame(self.window) if ctk else tk.Frame(self.window, bg="#2b2b2b")
        info_frame.pack(fill="x", padx=15, pady=15)

        # 文件名
        self._add_info_row(info_frame, "文件名:", self.entry.get_full_name())
        self._add_info_row(info_frame, "路径:", self.file_path)
        self._add_info_row(info_frame, "起始块:", str(self.entry.start_block))
        self._add_info_row(info_frame, "大小:", f"{self.entry.length} 盘块")

        # 分隔线
        if ctk:
            ctk.CTkLabel(self.window, text="─" * 40, text_color="gray").pack(pady=5)
        else:
            tk.Label(self.window, text="─" * 40, fg="gray", bg="#2b2b2b").pack(pady=5)

        # 属性区
        attr_frame = ctk.CTkFrame(self.window) if ctk else tk.Frame(self.window, bg="#2b2b2b")
        attr_frame.pack(fill="x", padx=15, pady=10)

        if ctk:
            ctk.CTkLabel(attr_frame, text="文件属性:", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", pady=5)
        else:
            tk.Label(attr_frame, text="文件属性:", font=("Arial", 12, "bold"), bg="#2b2b2b", fg="white").pack(anchor="w", pady=5)

        # 属性复选框
        self.readonly_var = tk.BooleanVar(value=bool(self.entry.attr & ATTR_READONLY))
        self.system_var = tk.BooleanVar(value=bool(self.entry.attr & ATTR_SYSTEM))
        self.normal_var = tk.BooleanVar(value=bool(self.entry.attr & ATTR_NORMAL))

        if ctk:
            ctk.CTkCheckBox(attr_frame, text="只读 (Read-Only)", variable=self.readonly_var, font=ctk.CTkFont(size=13)).pack(
                anchor="w", pady=5, padx=10
            )
            ctk.CTkCheckBox(attr_frame, text="系统 (System)", variable=self.system_var, font=ctk.CTkFont(size=13)).pack(
                anchor="w", pady=5, padx=10
            )
            ctk.CTkCheckBox(attr_frame, text="普通 (Normal)", variable=self.normal_var, font=ctk.CTkFont(size=13)).pack(
                anchor="w", pady=5, padx=10
            )
        else:
            tk.Checkbutton(attr_frame, text="只读 (Read-Only)", variable=self.readonly_var).pack(anchor="w", pady=5)
            tk.Checkbutton(attr_frame, text="系统 (System)", variable=self.system_var).pack(anchor="w", pady=5)
            tk.Checkbutton(attr_frame, text="普通 (Normal)", variable=self.normal_var).pack(anchor="w", pady=5)

        # 目录属性（只显示，不可修改）
        if self.entry.is_directory():
            if ctk:
                ctk.CTkCheckBox(
                    attr_frame, text="目录 (Directory)", state="disabled", variable=tk.BooleanVar(value=True), font=ctk.CTkFont(size=13)
                ).pack(anchor="w", pady=5, padx=10)
            else:
                tk.Checkbutton(attr_frame, text="目录 (Directory)", state="disabled").pack(anchor="w", pady=5)

        # 按钮区
        btn_frame = ctk.CTkFrame(self.window) if ctk else tk.Frame(self.window, bg="#2b2b2b")
        btn_frame.pack(fill="x", padx=15, pady=20)

        if ctk:
            ctk.CTkButton(btn_frame, text="应用", width=100, command=self._apply_changes).pack(side="left", padx=10)
            ctk.CTkButton(btn_frame, text="取消", width=100, command=self._on_close, fg_color="gray").pack(side="right", padx=10)
        else:
            tk.Button(btn_frame, text="应用", command=self._apply_changes).pack(side="left", padx=10)
            tk.Button(btn_frame, text="取消", command=self._on_close).pack(side="right", padx=10)

        # 状态栏
        self.status_label = (
            ctk.CTkLabel(self.window, text="", font=ctk.CTkFont(size=11))
            if ctk
            else tk.Label(self.window, text="", bg="#2b2b2b", fg="white")
        )
        self.status_label.pack(fill="x", padx=15, pady=5)

        self.window.protocol("WM_DELETE_WINDOW", self._on_close)

    def _add_info_row(self, parent, label: str, value: str):
        """添加信息行"""
        row = ctk.CTkFrame(parent) if ctk else tk.Frame(parent, bg="#2b2b2b")
        row.pack(fill="x", pady=3)

        if ctk:
            ctk.CTkLabel(row, text=label, width=70, anchor="e", font=ctk.CTkFont(size=12)).pack(side="left", padx=5)
            ctk.CTkLabel(row, text=value, anchor="w", font=ctk.CTkFont(size=12)).pack(side="left", padx=5)
        else:
            tk.Label(row, text=label, width=10, anchor="e", bg="#2b2b2b", fg="white").pack(side="left", padx=5)
            tk.Label(row, text=value, anchor="w", bg="#2b2b2b", fg="white").pack(side="left", padx=5)

    def _apply_changes(self):
        """应用属性更改"""
        # 计算新属性值
        new_attr = 0
        if self.readonly_var.get():
            new_attr |= ATTR_READONLY
        if self.system_var.get():
            new_attr |= ATTR_SYSTEM
        if self.normal_var.get():
            new_attr |= ATTR_NORMAL
        if self.entry.is_directory():
            new_attr |= ATTR_DIRECTORY

        # 转换为属性字符串
        attr_str = ""
        if new_attr & ATTR_READONLY:
            attr_str = "r"
        elif new_attr & ATTR_SYSTEM:
            attr_str = "s"
        else:
            attr_str = "n"  # 默认普通

        success, msg = self.file_ops.change_attr(self.file_path, new_attr)
        if success:
            self._set_status("属性已更新")
        else:
            self._set_status(f"更新失败: {msg}")

    def _set_status(self, text: str):
        """设置状态栏文本"""
        if ctk:
            self.status_label.configure(text=text)
        else:
            self.status_label.config(text=text)

    def _on_close(self):
        """关闭窗口"""
        self.window.destroy()
        if self.on_close:
            self.on_close()
