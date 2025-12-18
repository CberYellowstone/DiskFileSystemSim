# gui/dialogs/block_inspector.py
"""
磁盘块检查器对话框
用于查看磁盘块的原始数据和 FAT 信息
"""

import struct
import tkinter as tk
from tkinter import ttk

try:
    import customtkinter as ctk
except ImportError:
    ctk = None


class BlockInspectorDialog:
    """
    磁盘块检查器
    显示: Hex View, ASCII View, FAT Info, Directory Entry Decode
    """

    def __init__(self, parent, disk, fat, block_num: int):
        """
        初始化

        Args:
            parent: 父窗口
            disk: VirtualDisk 实例
            fat: FAT 实例
            block_num: 块号
        """
        self.parent = parent
        self.disk = disk
        self.fat = fat
        self.block_num = block_num

        self._create_window()
        self._load_data()

    def _create_window(self):
        """创建窗口"""
        if ctk:
            self.window = ctk.CTkToplevel(self.parent)
        else:
            self.window = tk.Toplevel(self.parent)

        self.window.title(f"块检查器 - Block {self.block_num}")
        self.window.geometry("700x500")
        self.window.transient(self.parent)

        # 头部信息
        header_frame = ctk.CTkFrame(self.window) if ctk else tk.Frame(self.window, bg="#2b2b2b")
        header_frame.pack(fill="x", padx=10, pady=10)

        # 获取 FAT 信息
        fat_val = self.fat.get_next_block(self.block_num)

        info_text = f"块号: {self.block_num} | "
        if self.block_num < 2:
            info_text += "类型: 系统保留 (FAT)"
        elif self.block_num == 2:
            info_text += "类型: 根目录"
        elif fat_val == 0:
            info_text += "类型: 空闲"
        elif fat_val == 255:  # EOF
            info_text += "类型: 文件 (结束块)"
        elif fat_val == 254:  # BAD
            info_text += "类型: 坏块"
        else:
            info_text += f"类型: 文件 (Next: {fat_val})"

        if ctk:
            ctk.CTkLabel(header_frame, text=info_text, font=ctk.CTkFont(size=14, weight="bold")).pack(side="left", padx=10)
            ctk.CTkLabel(header_frame, text=f"FAT 表值: {fat_val}", font=ctk.CTkFont(size=12)).pack(side="right", padx=10)
        else:
            tk.Label(header_frame, text=info_text, bg="#2b2b2b", fg="white", font=("Arial", 12, "bold")).pack(side="left", padx=10)
            tk.Label(header_frame, text=f"FAT 表值: {fat_val}", bg="#2b2b2b", fg="white").pack(side="right", padx=10)

        # 内容区域
        content_frame = ctk.CTkFrame(self.window) if ctk else tk.Frame(self.window, bg="#2b2b2b")
        content_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # Hex 视图
        if ctk:
            ctk.CTkLabel(content_frame, text="原始数据 (Hex + ASCII)", font=ctk.CTkFont(size=12, weight="bold")).pack(
                anchor="w", pady=(0, 5)
            )
            self.hex_text = ctk.CTkTextbox(content_frame, font=ctk.CTkFont(family="Consolas", size=12), height=150)
        else:
            tk.Label(content_frame, text="原始数据 (Hex + ASCII)", bg="#2b2b2b", fg="white").pack(anchor="w", pady=(0, 5))
            self.hex_text = tk.Text(content_frame, font=("Consolas", 11), height=10, bg="#1e1e1e", fg="white")

        self.hex_text.pack(fill="x", padx=5, pady=5)

        # 解码视图 (如果它是目录块)
        if ctk:
            ctk.CTkLabel(content_frame, text="目录项解码 (仅参考)", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", pady=(10, 5))
            self.decode_text = ctk.CTkTextbox(content_frame, font=ctk.CTkFont(family="Consolas", size=12))
        else:
            tk.Label(content_frame, text="目录项解码 (仅参考)", bg="#2b2b2b", fg="white").pack(anchor="w", pady=(10, 5))
            self.decode_text = tk.Text(content_frame, font=("Consolas", 11), bg="#1e1e1e", fg="white")

        self.decode_text.pack(fill="both", expand=True, padx=5, pady=5)

        # 导航按钮
        nav_frame = ctk.CTkFrame(self.window, fg_color="transparent") if ctk else tk.Frame(self.window)
        nav_frame.pack(fill="x", padx=10, pady=10)

        # 获取 FAT 值判断是否可导航
        fat_val = self.fat.get_next_block(self.block_num)
        can_follow = fat_val not in (0, 255, 254) and 0 < fat_val < 128

        if ctk:
            self.follow_btn = ctk.CTkButton(
                nav_frame,
                text=f"➡️ 跳转到下一块 [Block {fat_val}]" if can_follow else "🚫 无后续块 (EOF/Free/Bad)",
                command=self._follow_chain,
                state="normal" if can_follow else "disabled",
                fg_color="#27ae60" if can_follow else "#7f8c8d",
            )
        else:
            self.follow_btn = tk.Button(
                nav_frame,
                text=f"➡️ 跳转到下一块 [Block {fat_val}]" if can_follow else "🚫 无后续块",
                command=self._follow_chain,
                state="normal" if can_follow else "disabled",
            )
        self.follow_btn.pack(side="left", padx=10)

        if ctk:
            ctk.CTkButton(nav_frame, text="关闭", command=self.window.destroy, width=80).pack(side="right", padx=10)
        else:
            tk.Button(nav_frame, text="关闭", command=self.window.destroy).pack(side="right", padx=10)

    def _load_data(self):
        """加载与显示数据"""
        data = self.disk.read_block(self.block_num)

        # 1. 显示 Hex + ASCII
        hex_display = ""
        for i in range(0, len(data), 16):
            chunk = data[i : i + 16]
            # Hex 部分
            hex_part = " ".join(f"{b:02X}" for b in chunk)
            # ASCII 部分
            ascii_part = "".join((chr(b) if 32 <= b <= 126 else ".") for b in chunk)

            hex_display += f"{i:02X}:  {hex_part:<48}  |{ascii_part}|\n"

        self.hex_text.insert("1.0", hex_display)
        self.hex_text.configure(state="disabled")

        # 2. 尝试作为目录解码
        decode_display = "Idx | Name  | Ext | Attr | Start | Len\n"
        decode_display += "-" * 50 + "\n"

        entry_size = 8
        for i in range(0, len(data), entry_size):
            entry_bytes = data[i : i + entry_size]

            # 跳过空条目 ($ 或 \0)
            if entry_bytes[0] == 0 or entry_bytes[0] == ord("$"):
                continue

            try:
                name = entry_bytes[0:3].decode("utf-8").strip()
                ext = entry_bytes[3:5].decode("utf-8").strip()
                attr = entry_bytes[5]
                start = entry_bytes[6]
                length = entry_bytes[7]

                # 属性解码
                attr_str = ""
                if attr & 0x08:
                    attr_str += "D"  # Dir
                if attr & 0x04:
                    attr_str += "N"  # Normal
                if attr & 0x02:
                    attr_str += "S"  # System
                if attr & 0x01:
                    attr_str += "R"  # ReadOnly

                decode_display += f"{i//8:<3} | {name:<5} | {ext:<3} | {attr_str:<4} | {start:<5} | {length:<3}\n"
            except:
                pass

        self.decode_text.insert("1.0", decode_display)
        self.decode_text.configure(state="disabled")

    def _follow_chain(self):
        """跳转到 FAT 链的下一个块"""
        next_block = self.fat.get_next_block(self.block_num)
        if next_block not in (0, 255, 254) and 0 < next_block < 128:
            # 关闭当前窗口，打开下一个块的检查器
            self.window.destroy()
            BlockInspectorDialog(parent=self.parent, disk=self.disk, fat=self.fat, block_num=next_block)
