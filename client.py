from bs4 import BeautifulSoup
import os 
import json
import tkinter as tk
from tkinter import messagebox, ttk
import requests

class RollCallClient:
    def __init__(self, root):
        self.root = root
        self.root.title("登录系统")
        self.root.geometry("300x200")
        self.server_url = "http://127.0.0.1:8000"
        self.access_token = None
        self.username = None
        self.user_type = None

        # 检查是否已有令牌，如有则直接登录
        self.load_token()
        if self.access_token:
            self.show_main_window()
        else:
            self.create_login_window()

    def create_login_window(self):
        # 清空当前窗口
        for widget in self.root.winfo_children():
            widget.destroy()

        # 调整窗口大小以适应新内容
        self.root.geometry("350x250")

        # 创建登录界面
        tk.Label(self.root, text="用户名:").grid(row=0, column=0, padx=10, pady=10, sticky="e")
        self.username_entry = tk.Entry(self.root)
        self.username_entry.grid(row=0, column=1, padx=10, pady=10)

        tk.Label(self.root, text="密码:").grid(row=1, column=0, padx=10, pady=10, sticky="e")
        self.password_entry = tk.Entry(self.root, show="*")
        self.password_entry.grid(row=1, column=1, padx=10, pady=10)

        # 用户类型下拉框
        self.user_type_var = tk.StringVar(value="student")
        tk.Label(self.root, text="用户类型:").grid(row=2, column=0, padx=10, pady=10, sticky="e")
        user_type_combobox = ttk.Combobox(
            self.root,
            textvariable=self.user_type_var,
            values=["student", "teacher", "class_teacher", "admin"],
            state="readonly",
            width=15
        )
        # 设置显示值与实际值的映射
        user_type_combobox.set("学生")
        user_type_combobox.bind("<<ComboboxSelected>>", self.on_user_type_select)
        user_type_combobox.grid(row=2, column=1, padx=10, pady=10, sticky="w")

        # 登录和注册按钮
        button_frame = tk.Frame(self.root)
        button_frame.grid(row=3, column=0, columnspan=2, pady=15)
        login_btn = tk.Button(button_frame, text="登录", command=self.login, width=10)
        login_btn.pack(side=tk.LEFT, padx=10)
        register_btn = tk.Button(button_frame, text="注册", command=self.open_register_window, width=10)
        register_btn.pack(side=tk.LEFT, padx=10)

    def on_user_type_select(self, event):
        # 处理下拉框选择事件，将显示文本转换为实际值
        display_to_value = {
            "学生": "student",
            "教师": "teacher",
            "班主任": "class_teacher",
            "教育管理员": "admin"
        }
        self.user_type_var.set(display_to_value[event.widget.get()])

    def open_register_window(self):
        # 打开注册窗口
        register_window = tk.Toplevel(self.root)
        register_window.title("用户注册")
        register_window.geometry("300x300")
        register_window.resizable(False, False)

        # 注册表单
        tk.Label(register_window, text="用户名:").grid(row=0, column=0, padx=10, pady=10, sticky="e")
        reg_username = tk.Entry(register_window)
        reg_username.grid(row=0, column=1, padx=10, pady=10)

        tk.Label(register_window, text="密码:").grid(row=1, column=0, padx=10, pady=10, sticky="e")
        reg_password = tk.Entry(register_window, show="*")
        reg_password.grid(row=1, column=1, padx=10, pady=10)

        tk.Label(register_window, text="确认密码:").grid(row=2, column=0, padx=10, pady=10, sticky="e")
        reg_confirm_password = tk.Entry(register_window, show="*")
        reg_confirm_password.grid(row=2, column=1, padx=10, pady=10)

        tk.Label(register_window, text="用户类型:").grid(row=3, column=0, padx=10, pady=10, sticky="e")
        reg_user_type = ttk.Combobox(
            register_window,
            values=["学生", "教师", "班主任", "教育管理员"],
            state="readonly",
            width=12
        )
        reg_user_type.set("学生")
        reg_user_type.grid(row=3, column=1, padx=10, pady=10, sticky="w")

        # 注册按钮
        def submit_register():
            # 注册逻辑处理
            username = reg_username.get()
            password = reg_password.get()
            confirm_password = reg_confirm_password.get()
            user_type = {
                "学生": "student",
                "教师": "teacher",
                "班主任": "class_teacher",
                "教育管理员": "admin"
            }[reg_user_type.get()]

            if not all([username, password, confirm_password]):
                messagebox.showerror("错误", "所有字段不能为空")
                return
            if password != confirm_password:
                messagebox.showerror("错误", "两次密码输入不一致")
                return

            # 发送注册请求到服务器
            try:
                response = requests.post(f"{self.server_url}/register/", data={
                    "username": username,
                    "password": password,
                    "user_type": user_type
                })
                response.raise_for_status()
                messagebox.showinfo("成功", "注册成功，请登录")
                register_window.destroy()
            except Exception as e:
                messagebox.showerror("注册失败", f"错误: {str(e)}")

        tk.Button(register_window, text="注册", command=submit_register).grid(row=4, column=0, columnspan=2, pady=20)

    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        user_type = self.user_type_var.get()

        if not username or not password:
            messagebox.showerror("错误", "用户名和密码不能为空")
            return

        # 发送登录请求
        try:
            response = requests.post(f"{self.server_url}/login/", data={
                "username": username,
                "password": password,
                "user_type": user_type
            })
            response.raise_for_status()
            data = response.json()

            if data.get("access_token"):
                self.save_token(data["access_token"])
                self.username = username
                self.user_type = user_type
                self.show_main_window()
            else:
                messagebox.showerror("登录失败", data.get("error", "未知错误"))
        except Exception as e:
            messagebox.showerror("错误", f"登录失败: {str(e)}")

    def show_main_window(self):
        # 清空当前窗口
        for widget in self.root.winfo_children():
            widget.destroy()

        # 显示欢迎信息和用户信息
        tk.Label(self.root, text=f"欢迎回来，{self.username}!").pack(pady=20)
        tk.Label(self.root, text=f"用户类型: {self.user_type}").pack(pady=10)

        # 退出登录按钮
        logout_btn = tk.Button(self.root, text="退出登录", command=self.logout)
        logout_btn.pack(pady=20)

    def logout(self):
        # 删除本地令牌
        if os.path.exists("token.json"):
            os.remove("token.json")
        self.access_token = None
        self.username = None
        self.user_type = None
        self.create_login_window()

    def load_token(self):
        "加载本地存储的令牌"
        token_path = "token.json"
        if os.path.exists(token_path):
            with open(token_path, 'r') as f:
                try:
                    data = json.load(f)
                    self.access_token = data.get('access_token')
                except:
                    pass

    def save_token(self, token):
        "保存令牌到本地"
        with open("token.json", 'w') as f:
            json.dump({'access_token': token}, f)
        self.access_token = token

if __name__ == "__main__":
    root = tk.Tk()
    app = RollCallClient(root)
    root.mainloop()
