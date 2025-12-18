# gui/dialogs/editor.py
"""
文件编辑器对话框
支持查看 (Read-only) 和 编辑 (Write) 模式
"""

import tkinter as tk

try:
    import customtkinter as ctk
except ImportError:
    ctk = None


class FileEditorDialog:
    """
    文件编辑器对话框
    提供文件内容的查看和编辑功能
    """

    def __init__(self, parent, file_path: str, file_ops, mode: str = "view", on_close=None):
        """
        初始化文件编辑器

        Args:
            parent: 父窗口
            file_path: 文件路径
            file_ops: FileOperations 实例
            mode: 模式 ("view" 或 "edit")
            on_close: 关闭时的回调
        """
        self.parent = parent
        self.file_path = file_path
        self.file_ops = file_ops
        self.mode = mode
        self.on_close = on_close
        self.is_file_open = False

        self._create_window()
        self._load_and_setup()

    def _create_window(self):
        """创建编辑器窗口"""
        if ctk:
            self.window = ctk.CTkToplevel(self.parent)
        else:
            self.window = tk.Toplevel(self.parent)

        self.window.title(f"{'编辑' if self.mode == 'edit' else '查看'}: {self.file_path}")
        self.window.geometry("600x450")
        self.window.transient(self.parent)

        # 工具栏
        toolbar = ctk.CTkFrame(self.window) if ctk else tk.Frame(self.window, bg="#2b2b2b")
        toolbar.pack(fill="x", padx=5, pady=5)

        if ctk:
            ctk.CTkLabel(toolbar, text=f"文件: {self.file_path}", font=ctk.CTkFont(size=12)).pack(side="left", padx=10)
            self.save_btn = ctk.CTkButton(toolbar, text="保存", width=80, command=self._save_content)
            self.save_btn.pack(side="right", padx=5)
            ctk.CTkButton(toolbar, text="重新加载", width=100, command=self._load_and_setup).pack(side="right", padx=5)
        else:
            tk.Label(toolbar, text=f"文件: {self.file_path}", bg="#2b2b2b", fg="white").pack(side="left", padx=10)
            self.save_btn = tk.Button(toolbar, text="保存", command=self._save_content)
            self.save_btn.pack(side="right", padx=5)
            tk.Button(toolbar, text="重新加载", command=self._load_and_setup).pack(side="right", padx=5)

        # 编辑区域
        if ctk:
            self.textbox = ctk.CTkTextbox(self.window, font=ctk.CTkFont(family="Consolas", size=12))
        else:
            self.textbox = tk.Text(self.window, bg="#1e1e1e", fg="white", font=("Consolas", 11))
        self.textbox.pack(fill="both", expand=True, padx=10, pady=10)

        # 状态栏
        self.status_label = (
            ctk.CTkLabel(self.window, text="就绪", font=ctk.CTkFont(size=11))
            if ctk
            else tk.Label(self.window, text="就绪", bg="#2b2b2b", fg="white")
        )
        self.status_label.pack(fill="x", padx=10, pady=5)

        # 绑定关闭事件
        self.window.protocol("WM_DELETE_WINDOW", self._on_close)

    def _load_and_setup(self):
        """根据模式加载内容并设置 UI 状态"""
        self.textbox.configure(state="normal")
        self.textbox.delete("1.0", "end")

        if self.mode == "edit":
            # 编辑模式：打开文件使其在 OFT 中显示
            if not self.is_file_open:
                success, msg = self.file_ops.open_file(self.file_path, mode="w")
                if success or "已打开" in msg:
                    self.is_file_open = True
                    self._set_status("编辑模式 (已打开)")
                    if self.on_close:
                        self.on_close()  # 刷新主界面列表
                else:
                    self._set_status(f"打开失败: {msg}")

            # 读取内容显示 (由于 type_file 不支持已打开文件，直接读磁盘)
            content = self._read_content_directly()
            self.textbox.insert("1.0", content)
            self.save_btn.pack(side="right", padx=5)  # 确保保存按钮可见
        else:
            # 查看模式：使用 type_file
            success, content = self.file_ops.type_file(self.file_path)
            if success:
                # 过滤 '#'
                eof_pos = content.find("#")
                if eof_pos != -1:
                    content = content[:eof_pos]
                self.textbox.insert("1.0", content)
                self._set_status("查看模式 (只读)")
            else:
                self._set_status(f"读取失败: {content}")

            self.textbox.configure(state="disabled")
            self.save_btn.pack_forget()  # 隐藏保存按钮

    def _read_content_directly(self) -> str:
        """从磁盘直接读取文件内容 (绕过 OFT 检查)"""
        try:
            entry = self.file_ops.dir_mgr.find_entry(self.file_path)
            if not entry:
                return ""
            chain = self.file_ops.fat.get_chain(entry.start_block)
            data = bytearray()
            for b in chain:
                data.extend(self.file_ops.disk.read_block(b))
            content = data.rstrip(b"\x00").decode("utf-8", errors="replace")
            eof_pos = content.find("#")
            if eof_pos != -1:
                content = content[:eof_pos]
            return content
        except:
            return ""

    def _save_content(self):
        """保存文件内容"""
        if self.mode != "edit":
            return

        content = self.textbox.get("1.0", "end").rstrip("\n")

        # 写入内容
        success, msg = self.file_ops.write_file(self.file_path, content)
        if success:
            self._set_status("保存成功")
        else:
            self._set_status(f"保存失败: {msg}")

    def _set_status(self, text: str):
        """设置状态栏文本"""
        if ctk:
            self.status_label.configure(text=text)
        else:
            self.status_label.config(text=text)

    def _on_close(self):
        """关闭窗口"""
        if self.is_file_open:
            self.file_ops.close_file(self.file_path)
        self.window.destroy()
        if self.on_close:
            self.on_close()
