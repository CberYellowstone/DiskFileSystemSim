# gui/components/disk_view.py
"""
磁盘块视图组件
显示 16x8 的磁盘块网格，支持右键菜单
"""

import tkinter as tk
from typing import Callable, List, Optional, Set

try:
    import customtkinter as ctk
except ImportError:
    ctk = None

from core.constants import FAT_BAD_MAX, FAT_BAD_MIN, FAT_FREE, TOTAL_BLOCKS


class DiskViewComponent:
    """
    磁盘视图组件
    显示 128 个磁盘块的状态
    """

    def __init__(
        self,
        parent: tk.Widget,
        disk,
        fat,
        on_mark_bad: Callable[[int], None],
        on_clear_bad: Callable[[int], None],
        on_output: Callable[[str], None],
        on_block_click: Optional[Callable[[int], None]] = None,
    ):
        """
        初始化磁盘视图组件

        Args:
            parent: 父容器
            disk: VirtualDisk 实例
            fat: FAT 实例
            on_mark_bad: 标记坏块回调
            on_clear_bad: 清除坏块回调
            on_output: 输出消息回调
            on_block_click: 块点击回调 (Block Inspector)
        """
        self.parent = parent
        self.disk = disk
        self.fat = fat
        self.on_mark_bad = on_mark_bad
        self.on_clear_bad = on_clear_bad
        self.on_output = on_output
        self.on_block_click = on_block_click

        self.highlighted_blocks: set[int] = set()

        self._create_widgets()

    def _create_widgets(self):
        """创建组件"""
        # 主框架
        self.frame = ctk.CTkFrame(self.parent) if ctk else tk.Frame(self.parent, bg="#2b2b2b")
        self.frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        # 标题
        if ctk:
            ctk.CTkLabel(self.frame, text="磁盘块视图 (16×8)", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=5)
        else:
            tk.Label(self.frame, text="磁盘块视图 (16×8)", bg="#2b2b2b", fg="white", font=("Arial", 12, "bold")).pack(pady=5)

        # Canvas
        self.canvas = tk.Canvas(self.frame, bg="#2b2b2b", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=10)
        self.canvas.bind("<Configure>", self._on_configure)

        # 图例
        self._create_legend()

    def _create_legend(self):
        """创建图例"""
        legend_frame = ctk.CTkFrame(self.frame) if ctk else tk.Frame(self.frame, bg="#2b2b2b")
        legend_frame.pack(pady=5)

        legends = [("FAT/根目录", "#3498db"), ("已用", "#2ecc71"), ("空闲", "#7f8c8d"), ("坏块", "#e74c3c")]
        for text, color in legends:
            f = ctk.CTkFrame(legend_frame) if ctk else tk.Frame(legend_frame, bg="#2b2b2b")
            f.pack(side="left", padx=10)
            legend_canvas = tk.Canvas(f, width=20, height=20, bg="#2b2b2b", highlightthickness=0)
            legend_canvas.create_rectangle(2, 2, 18, 18, fill=color, outline="")
            legend_canvas.pack(side="left")
            if ctk:
                ctk.CTkLabel(f, text=text, font=ctk.CTkFont(size=12)).pack(side="left", padx=5)
            else:
                tk.Label(f, text=text, bg="#2b2b2b", fg="white", font=("Arial", 10)).pack(side="left", padx=5)

    def _on_configure(self, event):
        """Canvas 大小变化时重新绘制"""
        self.refresh()

    def refresh(self):
        """刷新磁盘视图"""
        self.canvas.delete("all")

        cols = 16
        rows = 8
        padding = 5

        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        if canvas_width <= 1 or canvas_height <= 1:
            return

        available_width = canvas_width - 20
        available_height = canvas_height - 20

        block_with_padding_w = available_width / cols
        block_with_padding_h = available_height / rows

        block_with_padding = min(block_with_padding_w, block_with_padding_h)
        block_size = max(block_with_padding - padding, 10)

        total_width = cols * (block_size + padding)
        total_height = rows * (block_size + padding)
        offset_x = (canvas_width - total_width) / 2
        offset_y = (canvas_height - total_height) / 2

        font_size = max(int(block_size / 3.5), 6)

        for i in range(TOTAL_BLOCKS):
            row = i // cols
            col = i % cols

            x1 = col * (block_size + padding) + offset_x
            y1 = row * (block_size + padding) + offset_y
            x2 = x1 + block_size
            y2 = y1 + block_size

            fat_value = self.disk.get_fat_entry(i)

            if i <= 2:
                color = "#3498db"
            elif FAT_BAD_MIN <= fat_value <= FAT_BAD_MAX:
                color = "#e74c3c"
            elif fat_value == FAT_FREE:
                color = "#7f8c8d"
            else:
                color = "#2ecc71"

            tag_id = f"block_{i}"
            self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="#444", tags=(tag_id,))

            # 高亮显示
            if i in self.highlighted_blocks:
                self.canvas.create_rectangle(x1, y1, x2, y2, fill="", outline="#f1c40f", width=3, tags=(tag_id,))

            self.canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=str(i), fill="white", font=("Arial", font_size), tags=(tag_id,))

            self.canvas.tag_bind(tag_id, "<Button-3>", lambda e=None, b=i: self._show_context_menu(e, b))

            # 绑定左键点击 (Block Inspector)
            self.canvas.tag_bind(tag_id, "<Button-1>", lambda e=None, b=i: self._on_left_click(b))

    def highlight_blocks(self, blocks):
        """设定高亮块并刷新"""
        self.highlighted_blocks = set(blocks)
        self.refresh()

    def _on_left_click(self, block_num: int):
        """左键点击回调"""
        if self.on_block_click is not None:
            self.on_block_click(block_num)

    def _show_context_menu(self, event, block_num: int):
        """显示右键菜单 (带安全检查)"""
        try:
            menu = tk.Menu(self.canvas, tearoff=0, font=("Segoe UI", 12))
            menu.add_command(
                label=f"块 {block_num} 信息",
                command=lambda: self.on_output(f"块 {block_num}: FAT={self.disk.get_fat_entry(block_num)}"),
            )
            menu.add_separator()

            if self.fat.is_free(block_num):
                menu.add_command(label="标记为坏块", command=lambda: self.on_mark_bad(block_num))
            elif self.fat.is_bad(block_num):
                menu.add_command(label="清除坏块标记", command=lambda: self.on_clear_bad(block_num))

            # 彻底防御 None 或缺少属性的 event 对象
            if event and hasattr(event, "x_root") and hasattr(event, "y_root"):
                menu.post(event.x_root, event.y_root)
            else:
                # 回退方案：使用当前鼠标指针位置
                menu.post(self.canvas.winfo_pointerx(), self.canvas.winfo_pointery())
        except Exception as e:
            self.on_output(f"显示磁盘块菜单失败: {e}")
