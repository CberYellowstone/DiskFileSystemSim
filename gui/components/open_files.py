# gui/components/open_files.py
"""
已打开文件表组件
交互式显示已打开的文件，支持右键操作
"""

import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional

try:
    import customtkinter as ctk
except ImportError:
    ctk = None


class OpenFilesComponent:
    """
    已打开文件表组件
    显示 FD, 路径, 模式, 读写指针
    """

    def __init__(
        self,
        parent: tk.Widget,
        on_close_file: Callable[[int], None],
        on_read_file: Callable[[int], None],
    ):
        """
        初始化组件

        Args:
            parent: 父容器
            on_close_file: 关闭文件回调 (fd)
            on_read_file: 读取文件回调 (fd)
        """
        self.parent = parent
        self.on_close_file = on_close_file
        self.on_read_file = on_read_file

        self._create_widgets()
        self._setup_style()
        self._bind_events()

    def _create_widgets(self):
        """创建组件"""
        # 主框架
        self.frame = ctk.CTkFrame(self.parent) if ctk else tk.Frame(self.parent, bg="#2b2b2b")
        self.frame.pack(fill="both", expand=True, padx=5, pady=5)

        # 标题
        if ctk:
            ctk.CTkLabel(self.frame, text="已打开文件 (OFT)", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=5)
        else:
            tk.Label(self.frame, text="已打开文件 (OFT)", bg="#2b2b2b", fg="white", font=("Arial", 12, "bold")).pack(pady=5)

        # 树视图容器
        tree_container = tk.Frame(self.frame, bg="#2b2b2b")
        tree_container.pack(fill="both", expand=True, padx=5, pady=5)

        # 滚动条
        scrollbar = ttk.Scrollbar(tree_container)
        scrollbar.pack(side="right", fill="y")

        # 树视图
        columns = ("fd", "path", "mode", "rw_ptr")
        self.tree = ttk.Treeview(tree_container, columns=columns, show="headings", yscrollcommand=scrollbar.set, height=8)

        self.tree.heading("fd", text="FD")
        self.tree.heading("path", text="路径")
        self.tree.heading("mode", text="模式")
        self.tree.heading("rw_ptr", text="指针(R/W)")

        self.tree.column("fd", width=40, anchor="center")
        self.tree.column("path", width=120)
        self.tree.column("mode", width=50, anchor="center")
        self.tree.column("rw_ptr", width=100, anchor="center")

        self.tree.pack(fill="both", expand=True)
        scrollbar.config(command=self.tree.yview)

    def _setup_style(self):
        """设置样式"""
        style = ttk.Style()
        # 复用 Treeview 样式
        style.configure("Treeview", rowheight=25)

    def _bind_events(self):
        """绑定事件"""
        self.tree.bind("<Button-3>", self._on_right_click)

    def _on_right_click(self, event):
        """右键菜单"""
        item = self.tree.identify_row(event.y)
        if not item:
            return

        self.tree.selection_set(item)
        values = self.tree.item(item, "values")
        if not values:
            return

        fd = int(values[0])

        menu = tk.Menu(self.tree, tearoff=0, font=("Segoe UI", 12))
        menu.add_command(label=f"❌ 强制关闭 (FD={fd})", command=lambda: self.on_close_file(fd))
        menu.add_command(label=f"📖 读取... (FD={fd})", command=lambda: self.on_read_file(fd))

        menu.post(event.x_root, event.y_root)

    def update(self, entries):
        """
        更新列表
        
        Args:
            entries: List of (fd, OpenFileEntry)
        """
        for item in self.tree.get_children():
            self.tree.delete(item)

        for fd, entry in entries:
            mode_str = "读" if entry.mode == 0 else "写"
            # 更详细的指针格式：Block:Offset (进度%)
            r_progress = int((entry.read_bnum / 64) * 100) if entry.read_dnum >= 0 else 0
            w_progress = int((entry.write_bnum / 64) * 100) if entry.write_dnum >= 0 else 0
            ptr_str = f"R[{entry.read_dnum}:{entry.read_bnum}] W[{entry.write_dnum}:{entry.write_bnum}]"

            self.tree.insert("", "end", values=(fd, entry.path, mode_str, ptr_str))

    def get_frame(self):
        """返回主框架用于外部布局"""
        return self.frame
