# gui/components/file_tree.py
"""
交互式文件树组件
使用 ttk.Treeview 实现可点击的目录导航
"""

import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional

try:
    import customtkinter as ctk
except ImportError:
    ctk = None


class FileTreeComponent:
    """
    文件树组件
    支持双击导航、右键菜单（新建、删除、属性、复制）
    """

    def __init__(
        self,
        parent: tk.Widget,
        dir_mgr,
        on_dir_change: Callable[[str], None],
        on_file_open: Callable[[str], None],
        on_file_delete: Callable[[str], None],
        on_file_view: Callable[[str], None] = None,
        on_new_file: Callable[[str], None] = None,
        on_new_dir: Callable[[str], None] = None,
        on_refresh: Callable[[], None] = None,
        on_properties: Optional[Callable[[str], None]] = None,
        on_copy: Optional[Callable[[str], None]] = None,
        on_dir_delete: Optional[Callable[[str], None]] = None,
        on_selection_change: Optional[Callable[[str], None]] = None,
        on_file_open_only: Optional[Callable[[str], None]] = None,
    ):
        """
        初始化文件树组件

        Args:
            parent: 父容器
            dir_mgr: DirectoryManager 实例
            on_dir_change: 目录改变回调
            on_file_open: 文件打开回调 (编辑模式)
            on_file_delete: 文件删除回调
            on_file_view: 文件查看回调 (只读模式)
            on_new_file: 新建文件回调 (接收父目录路径)
            on_new_dir: 新建目录回调 (接收父目录路径)
            on_refresh: 刷新回调
            on_properties: 属性回调 (接收文件路径)
            on_copy: 复制回调 (接收文件路径)
            on_dir_delete: 删除目录回调 (接收目录路径)
            on_selection_change: 选择改变回调 (接收文件路径)
            on_file_open_only: 仅打开文件回调 (后台打开)
        """
        self.parent = parent
        self.dir_mgr = dir_mgr
        self.on_dir_change = on_dir_change
        self.on_file_open = on_file_open
        self.on_file_delete = on_file_delete
        self.on_file_view = on_file_view
        self.on_new_file = on_new_file
        self.on_new_dir = on_new_dir
        self.on_refresh = on_refresh
        self.on_properties = on_properties
        self.on_copy = on_copy
        self.on_dir_delete = on_dir_delete
        self.on_selection_change = on_selection_change
        self.on_file_open_only = on_file_open_only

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
            ctk.CTkLabel(self.frame, text="目录结构", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)
        else:
            tk.Label(self.frame, text="目录结构", bg="#2b2b2b", fg="white", font=("Arial", 14, "bold")).pack(pady=10)

        # 树视图容器
        tree_container = tk.Frame(self.frame, bg="#2b2b2b")
        tree_container.pack(fill="both", expand=True, padx=5, pady=5)

        # 滚动条
        scrollbar = ttk.Scrollbar(tree_container)
        scrollbar.pack(side="right", fill="y")

        # 树视图
        self.tree = ttk.Treeview(tree_container, show="tree", yscrollcommand=scrollbar.set)
        self.tree.pack(fill="both", expand=True)
        scrollbar.config(command=self.tree.yview)

    def _setup_style(self):
        """设置暗色主题样式"""
        style = ttk.Style()
        style.theme_use("clam")

        # 配置 Treeview 样式 (增大字体以适应高分屏)
        style.configure(
            "Treeview",
            background="#2b2b2b",
            foreground="white",
            fieldbackground="#2b2b2b",
            font=("Segoe UI", 14),
            rowheight=30,
        )
        style.configure("Treeview.Heading", background="#3b3b3b", foreground="white", font=("Segoe UI", 14, "bold"))
        style.map("Treeview", background=[("selected", "#3498db")], foreground=[("selected", "white")])

    def _bind_events(self):
        """绑定事件"""
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Button-3>", self._on_right_click)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _on_select(self, event):
        """选择改变事件"""
        if not self.on_selection_change:
            return

        item = self.tree.focus()
        if not item:
            return

        path = self.tree.item(item, "values")[0] if self.tree.item(item, "values") else ""
        if path:
            self.on_selection_change(path)

    def _on_double_click(self, event):
        """双击事件处理"""
        item = self.tree.focus()
        if not item:
            return

        # 获取节点信息
        tags = self.tree.item(item, "tags")
        path = self.tree.item(item, "values")[0] if self.tree.item(item, "values") else ""

        if "directory" in tags:
            # 双击目录：导航
            self.on_dir_change(path)
        elif "file" in tags:
            # 双击文件：默认进入查看模式 (不占用已打开文件表)
            if self.on_file_view:
                self.on_file_view(path)
            else:
                self.on_file_open(path)

    def _on_right_click(self, event):
        """右键菜单"""
        item = self.tree.identify_row(event.y)

        menu = tk.Menu(self.tree, tearoff=0, font=("Segoe UI", 12))

        if not item:
            # 空白处右键：新建操作
            self._add_create_menu(menu, "/")
            menu.add_separator()
            if self.on_refresh:
                menu.add_command(label="🔄 刷新", command=self.on_refresh)
        else:
            self.tree.selection_set(item)
            self.tree.focus(item)

            tags = self.tree.item(item, "tags")
            path = self.tree.item(item, "values")[0] if self.tree.item(item, "values") else ""

            if "directory" in tags:
                # 目录右键菜单
                menu.add_command(label="📂 进入目录", command=lambda: self.on_dir_change(path))
                menu.add_separator()
                self._add_create_menu(menu, path)
                menu.add_separator()
                if self.on_dir_delete:
                    menu.add_command(label="🗑️ 删除空目录", command=lambda: self.on_dir_delete(path))
                if self.on_properties:
                    menu.add_separator()
                    menu.add_command(label="📋 属性", command=lambda: self.on_properties(path))
            elif "file" in tags:
                # 文件右键菜单
                if self.on_file_open_only:
                    menu.add_command(label="🔓 打开 (后台)", command=lambda: self.on_file_open_only(path))
                if self.on_file_view:
                    menu.add_command(label="🔍 查看内容", command=lambda: self.on_file_view(path))
                menu.add_command(label="📝 编辑文本", command=lambda: self.on_file_open(path))
                menu.add_separator()
                if self.on_copy:
                    menu.add_command(label="📋 复制", command=lambda: self.on_copy(path))
                menu.add_command(label="🗑️ 删除", command=lambda: self.on_file_delete(path))
                if self.on_properties:
                    menu.add_separator()
                    menu.add_command(label="ℹ️ 属性", command=lambda: self.on_properties(path))

            menu.add_separator()
            if self.on_refresh:
                menu.add_command(label="🔄 刷新", command=self.on_refresh)

        menu.post(event.x_root, event.y_root)

    def _add_create_menu(self, menu: tk.Menu, parent_path: str):
        """添加新建菜单项"""
        if self.on_new_file is not None:
            menu.add_command(label="📄 新建文件", command=lambda: self.on_new_file(parent_path))
        if self.on_new_dir is not None:
            menu.add_command(label="📁 新建目录", command=lambda: self.on_new_dir(parent_path))

    def refresh(self):
        """刷新目录树"""
        # 清空现有项
        for item in self.tree.get_children():
            self.tree.delete(item)

        # 添加根目录
        root_id = self.tree.insert("", "end", text="📁 / (根目录)", values=("/",), tags=("directory",))

        # 递归构建树
        self._build_tree(root_id, "/")

        # 展开根目录
        self.tree.item(root_id, open=True)

    def _build_tree(self, parent_id: str, path: str):
        """递归构建目录树"""
        try:
            entries = self.dir_mgr.list_dir(path)
        except Exception:
            return

        for entry in entries:
            name = entry.get_full_name()
            full_path = f"{path}/{name}".replace("//", "/")

            if entry.is_directory():
                icon = "📁"
                tags = ("directory",)
                node_id = self.tree.insert(parent_id, "end", text=f"{icon} {name}", values=(full_path,), tags=tags)
                # 递归添加子目录
                self._build_tree(node_id, full_path)
            else:
                icon = "📄"
                tags = ("file",)
                self.tree.insert(parent_id, "end", text=f"{icon} {name}", values=(full_path,), tags=tags)
