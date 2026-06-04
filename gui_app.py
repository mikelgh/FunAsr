#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
有声书转文字 GUI 界面
基于 tkinter 实现，支持实时显示识别结果
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path
import json
import time
from datetime import datetime, timedelta

# 音频播放支持
try:
    import pygame
    HAS_PYGAME = True
except ImportError:
    HAS_PYGAME = False

# 获取音频时长
try:
    from pydub import AudioSegment
    HAS_PYDUB = True
except ImportError:
    HAS_PYDUB = False

# 导入主程序
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audiobook_transcriber import AudiobookTranscriber


class AudiobookTranscriberGUI:
    """有声书转文字 GUI 应用"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("有声书转文字工具 - FunASR")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # 变量
        self.audio_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.srt_path = tk.StringVar()  # SRT 文件路径
        self.output_format = tk.StringVar(value="txt")
        self.device = tk.StringVar(value="cpu")
        self.transcriber = None
        self.is_running = False
        
        # 播放器状态
        self.is_playing = False
        self.srt_data = []  # SRT 字幕数据
        self.current_subtitle = tk.StringVar(value="")
        self.playback_thread = None
        
        # 转录统计
        self.transcribe_start_time = None
        self.transcribe_end_time = None
        self.audio_duration_ms = 0  # 音频时长（毫秒）
        
        # 设置样式
        self.setup_style()
        
        # 构建界面
        self.build_ui()
        
    def setup_style(self):
        """设置界面样式"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # 配置颜色
        style.configure('Title.TLabel', font=('Microsoft YaHei UI', 16, 'bold'))
        style.configure('Section.TLabel', font=('Microsoft YaHei UI', 11, 'bold'))
        style.configure('Action.TButton', font=('Microsoft YaHei UI', 10))
        
    def build_ui(self):
        """构建用户界面"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(5, weight=1)  # 改为 5
        
        # 标题
        title_label = ttk.Label(main_frame, text="📚 有声书转文字工具", style='Title.TLabel')
        title_label.grid(row=0, column=0, pady=(0, 20))
        
        # ===== 文件选择区域 =====
        file_frame = ttk.LabelFrame(main_frame, text="📁 文件选择", padding="10")
        file_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        file_frame.columnconfigure(1, weight=1)
        
        # 音频文件
        ttk.Label(file_frame, text="音频文件:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Entry(file_frame, textvariable=self.audio_path, state='readonly').grid(
            row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 5), pady=5)
        ttk.Button(file_frame, text="浏览...", command=self.select_audio).grid(
            row=0, column=2, pady=5)
        
        # 输出文件
        ttk.Label(file_frame, text="输出文件:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(file_frame, textvariable=self.output_path, state='readonly').grid(
            row=1, column=1, sticky=(tk.W, tk.E), padx=(5, 5), pady=5)
        ttk.Button(file_frame, text="浏览...", command=self.select_output).grid(
            row=1, column=2, pady=5)
        
        # SRT 文件
        ttk.Label(file_frame, text="SRT文件:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(file_frame, textvariable=self.srt_path, state='readonly').grid(
            row=2, column=1, sticky=(tk.W, tk.E), padx=(5, 5), pady=5)
        ttk.Button(file_frame, text="浏览...", command=self.select_srt).grid(
            row=2, column=2, pady=5)
        ttk.Button(file_frame, text="加载字幕", command=self.load_srt_manual).grid(
            row=2, column=3, pady=5, padx=(5, 0))
        
        # ===== 配置区域 =====
        config_frame = ttk.LabelFrame(main_frame, text="⚙️ 配置选项", padding="10")
        config_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        config_frame.columnconfigure(1, weight=1)
        config_frame.columnconfigure(3, weight=1)
        
        # 输出格式
        ttk.Label(config_frame, text="输出格式:").grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        format_frame = ttk.Frame(config_frame)
        format_frame.grid(row=0, column=1, sticky=tk.W, pady=5)
        
        ttk.Radiobutton(format_frame, text="TXT", variable=self.output_format, value="txt").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(format_frame, text="SRT", variable=self.output_format, value="srt").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(format_frame, text="JSON", variable=self.output_format, value="json").pack(side=tk.LEFT, padx=5)
        
        # 设备选择
        ttk.Label(config_frame, text="运行设备:").grid(row=0, column=2, sticky=tk.W, pady=5, padx=(20, 10))
        device_frame = ttk.Frame(config_frame)
        device_frame.grid(row=0, column=3, sticky=tk.W, pady=5)
        
        ttk.Radiobutton(device_frame, text="CPU", variable=self.device, value="cpu").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(device_frame, text="GPU (CUDA)", variable=self.device, value="cuda").pack(side=tk.LEFT, padx=5)
        
        # ===== 控制按钮 =====
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, pady=10)
        
        self.start_button = ttk.Button(button_frame, text="🚀 开始转写", command=self.start_transcription, style='Action.TButton')
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="⏹️ 停止", command=self.stop_transcription, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="📂 打开输出文件夹", command=self.open_output_folder).pack(side=tk.LEFT, padx=5)
        
        # ===== 播放控制 =====
        play_frame = ttk.LabelFrame(main_frame, text="🎵 播放控制", padding="10")
        play_frame.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 检查 pygame 是否可用
        if not HAS_PYGAME:
            ttk.Label(play_frame, text="⚠️ 需要安装 pygame: pip install pygame", foreground='red').pack(pady=5)
        else:
            play_btn_frame = ttk.Frame(play_frame)
            play_btn_frame.pack(pady=5)
            
            self.play_button = ttk.Button(play_btn_frame, text="▶️ 播放", command=self.play_audio, state=tk.DISABLED)
            self.play_button.pack(side=tk.LEFT, padx=5)
            
            self.pause_button = ttk.Button(play_btn_frame, text="⏸️ 暂停", command=self.pause_audio, state=tk.DISABLED)
            self.pause_button.pack(side=tk.LEFT, padx=5)
            
            self.stop_play_button = ttk.Button(play_btn_frame, text="⏹️ 停止", command=self.stop_audio, state=tk.DISABLED)
            self.stop_play_button.pack(side=tk.LEFT, padx=5)
            
            # 音量控制
            vol_frame = ttk.Frame(play_frame)
            vol_frame.pack(pady=5)
            
            ttk.Label(vol_frame, text="音量:").pack(side=tk.LEFT, padx=5)
            self.volume_var = tk.DoubleVar(value=1.0)
            volume_scale = ttk.Scale(vol_frame, from_=0.0, to=1.0, variable=self.volume_var, 
                                    orient=tk.HORIZONTAL, command=self.set_volume)
            volume_scale.pack(side=tk.LEFT, padx=5)
        
        # ===== 实时文本显示区域 =====
        text_frame = ttk.LabelFrame(main_frame, text="📝 实时识别结果 / 字幕", padding="10")
        text_frame.grid(row=5, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)
        
        # 字幕显示区（大字）
        subtitle_frame = ttk.Frame(text_frame)
        subtitle_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.subtitle_label = tk.Label(
            subtitle_frame,
            textvariable=self.current_subtitle,
            font=('Microsoft YaHei UI', 14, 'bold'),
            bg='#1e1e1e',
            fg='#00ff00',
            wraplength=800,
            justify=tk.CENTER
        )
        self.subtitle_label.pack(fill=tk.X, padx=10, pady=10)
        
        # 创建带滚动条的文本框
        self.text_widget = scrolledtext.ScrolledText(
            text_frame,
            wrap=tk.WORD,
            font=('Consolas', 10),
            state=tk.DISABLED,
            bg='#1e1e1e',
            fg='#d4d4d4',
            insertbackground='white',
            height=10
        )
        self.text_widget.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # ===== 状态栏 =====
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # 进度条
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=7, column=0, sticky=(tk.W, tk.E))
        
        # ===== 效率统计面板 =====
        stats_frame = ttk.LabelFrame(main_frame, text="📊 转录效率统计", padding="10")
        stats_frame.grid(row=8, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.columnconfigure(1, weight=1)
        stats_frame.columnconfigure(2, weight=1)
        
        # 音频时长
        audio_dur_frame = ttk.Frame(stats_frame)
        audio_dur_frame.grid(row=0, column=0, padx=5, sticky=tk.W)
        ttk.Label(audio_dur_frame, text="音频时长:", font=('Microsoft YaHei UI', 9, 'bold')).pack(side=tk.LEFT, padx=2)
        self.audio_duration_var = tk.StringVar(value="--:--")
        ttk.Label(audio_dur_frame, textvariable=self.audio_duration_var, 
                 font=('Consolas', 10), foreground='#2196F3').pack(side=tk.LEFT, padx=2)
        
        # 转录耗时
        trans_time_frame = ttk.Frame(stats_frame)
        trans_time_frame.grid(row=0, column=1, padx=5, sticky=tk.W)
        ttk.Label(trans_time_frame, text="转录耗时:", font=('Microsoft YaHei UI', 9, 'bold')).pack(side=tk.LEFT, padx=2)
        self.transcribe_time_var = tk.StringVar(value="--:--")
        ttk.Label(trans_time_frame, textvariable=self.transcribe_time_var, 
                 font=('Consolas', 10), foreground='#FF9800').pack(side=tk.LEFT, padx=2)
        
        # 效率倍率
        efficiency_frame = ttk.Frame(stats_frame)
        efficiency_frame.grid(row=0, column=2, padx=5, sticky=tk.W)
        ttk.Label(efficiency_frame, text="处理效率:", font=('Microsoft YaHei UI', 9, 'bold')).pack(side=tk.LEFT, padx=2)
        self.efficiency_var = tk.StringVar(value="--x")
        self.efficiency_label = ttk.Label(efficiency_frame, textvariable=self.efficiency_var, 
                                         font=('Consolas', 12, 'bold'), foreground='#4CAF50')
        self.efficiency_label.pack(side=tk.LEFT, padx=2)
        
    def select_audio(self):
        """选择音频文件"""
        file_path = filedialog.askopenfilename(
            title="选择音频文件",
            filetypes=[
                ("音频文件", "*.mp3 *.wav *.m4a *.flac *.aac"),
                ("所有文件", "*.*")
            ]
        )
        if file_path:
            self.audio_path.set(file_path)
            # 自动生成输出文件名
            output_path = Path(file_path).with_suffix(f'.{self.output_format.get()}')
            self.output_path.set(str(output_path))
            
            # 获取音频时长
            self.get_audio_duration(file_path)
            
    def select_output(self):
        """选择输出文件"""
        format_ext = self.output_format.get()
        file_path = filedialog.asksaveasfilename(
            title="选择输出文件",
            defaultextension=f".{format_ext}",
            filetypes=[
                (f"{format_ext.upper()} 文件", f"*.{format_ext}"),
                ("所有文件", "*.*")
            ]
        )
        if file_path:
            self.output_path.set(file_path)
    
    def get_audio_duration(self, audio_path):
        """获取音频时长"""
        try:
            if HAS_PYDUB:
                audio = AudioSegment.from_file(audio_path)
                self.audio_duration_ms = len(audio)
                
                # 格式化显示
                total_seconds = self.audio_duration_ms // 1000
                hours = total_seconds // 3600
                minutes = (total_seconds % 3600) // 60
                seconds = total_seconds % 60
                
                if hours > 0:
                    duration_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                else:
                    duration_str = f"{minutes:02d}:{seconds:02d}"
                
                self.audio_duration_var.set(duration_str)
                self.status_var.set(f"音频时长: {duration_str}")
            else:
                self.audio_duration_var.set("N/A")
        except Exception as e:
            self.audio_duration_var.set("未知")
            self.status_var.set(f"无法获取音频时长: {str(e)}")
    
    def format_duration(self, seconds):
        """格式化时间（秒转为可读格式）"""
        if seconds < 60:
            return f"{seconds:.1f}秒"
        elif seconds < 3600:
            minutes = seconds / 60
            return f"{minutes:.1f}分钟"
        else:
            hours = seconds / 3600
            return f"{hours:.2f}小时"
    
    def update_efficiency_stats(self):
        """更新效率统计"""
        if self.transcribe_start_time and self.transcribe_end_time:
            # 计算转录耗时
            elapsed = self.transcribe_end_time - self.transcribe_start_time
            elapsed_seconds = elapsed.total_seconds()
            
            # 显示转录耗时
            self.transcribe_time_var.set(self.format_duration(elapsed_seconds))
            
            # 计算效率倍率
            if self.audio_duration_ms > 0 and elapsed_seconds > 0:
                audio_duration_seconds = self.audio_duration_ms / 1000
                efficiency = audio_duration_seconds / elapsed_seconds
                
                # 显示效率
                self.efficiency_var.set(f"{efficiency:.1f}x")
                
                # 根据效率设置颜色
                if efficiency >= 100:
                    self.efficiency_label.config(foreground='#4CAF50')  # 绿色（超快）
                elif efficiency >= 10:
                    self.efficiency_label.config(foreground='#8BC34A')  # 浅绿（很快）
                elif efficiency >= 1:
                    self.efficiency_label.config(foreground='#FF9800')  # 橙色（实时或更快）
                else:
                    self.efficiency_label.config(foreground='#F44336')  # 红色（慢于实时）
    
    def select_srt(self):
        """选择 SRT 字幕文件"""
        file_path = filedialog.askopenfilename(
            title="选择 SRT 字幕文件",
            filetypes=[
                ("SRT 文件", "*.srt"),
                ("所有文件", "*.*")
            ]
        )
        if file_path:
            self.srt_path.set(file_path)
            # 自动加载字幕
            self.load_srt_manual()
    
    def load_srt_manual(self):
        """手动加载 SRT 文件"""
        srt_file = self.srt_path.get()
        if not srt_file:
            messagebox.showwarning("警告", "请先选择 SRT 文件！")
            return
        
        if not Path(srt_file).exists():
            messagebox.showerror("错误", "SRT 文件不存在！")
            return
        
        if self.load_srt_file(srt_file):
            messagebox.showinfo("成功", f"字幕加载成功！\n\n共 {len(self.srt_data)} 条字幕")
            # 启用播放按钮
            if self.audio_path.get():
                self.play_button.config(state=tk.NORMAL)
        else:
            messagebox.showerror("错误", "字幕加载失败，请检查文件格式")
            
    def open_output_folder(self):
        """打开输出文件夹"""
        if self.output_path.get():
            output_dir = str(Path(self.output_path.get()).parent)
            os.startfile(output_dir)
        else:
            messagebox.showwarning("警告", "请先选择输出文件")
    
    def load_srt_file(self, srt_path):
        """加载 SRT 字幕文件"""
        try:
            self.srt_data = []
            with open(srt_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 解析 SRT 格式
            blocks = content.strip().split('\n\n')
            for block in blocks:
                lines = block.strip().split('\n')
                if len(lines) >= 3:
                    # 解析时间戳
                    time_line = lines[1]
                    if '-->' in time_line:
                        start_str, end_str = time_line.split('-->')
                        start_ms = self.srt_time_to_ms(start_str.strip())
                        end_ms = self.srt_time_to_ms(end_str.strip())
                        text = ' '.join(lines[2:])
                        self.srt_data.append({
                            'start': start_ms,
                            'end': end_ms,
                            'text': text
                        })
            
            self.status_var.set(f"已加载 {len(self.srt_data)} 条字幕")
            return True
        except Exception as e:
            self.status_var.set(f"加载字幕失败: {str(e)}")
            return False
    
    def srt_time_to_ms(self, time_str):
        """将 SRT 时间格式转换为毫秒"""
        try:
            # 格式: HH:MM:SS,mmm
            parts = time_str.replace(',', ':').split(':')
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = int(parts[2])
            millis = int(parts[3])
            return (hours * 3600 + minutes * 60 + seconds) * 1000 + millis
        except:
            return 0
    
    def update_subtitle(self, current_ms):
        """根据当前播放时间更新字幕"""
        for subtitle in self.srt_data:
            if subtitle['start'] <= current_ms <= subtitle['end']:
                self.current_subtitle.set(subtitle['text'])
                return
        self.current_subtitle.set("")
    
    def play_audio(self):
        """播放音频"""
        if not self.audio_path.get():
            messagebox.showwarning("警告", "请先选择音频文件！")
            return
        
        if not Path(self.audio_path.get()).exists():
            messagebox.showerror("错误", "音频文件不存在！")
            return
        
        try:
            # 初始化 pygame mixer
            pygame.mixer.init()
            
            # 加载音频
            pygame.mixer.music.load(self.audio_path.get())
            
            # 设置音量
            pygame.mixer.music.set_volume(self.volume_var.get())
            
            # 播放
            pygame.mixer.music.play()
            self.is_playing = True
            
            # 更新按钮状态
            self.play_button.config(state=tk.DISABLED)
            self.pause_button.config(state=tk.NORMAL)
            self.stop_play_button.config(state=tk.NORMAL)
            
            self.status_var.set("正在播放...")
            
            # 尝试加载 SRT 字幕
            srt_path = None
            
            # 优先使用手动选择的 SRT
            if self.srt_path.get() and Path(self.srt_path.get()).exists():
                srt_path = self.srt_path.get()
            # 否则尝试使用输出路径的 SRT
            elif self.output_path.get():
                srt_path = str(Path(self.output_path.get()).with_suffix('.srt'))
            
            if srt_path and Path(srt_path).exists():
                if self.load_srt_file(srt_path):
                    # 启动字幕更新线程
                    self.playback_thread = threading.Thread(target=self.subtitle_update_loop, daemon=True)
                    self.playback_thread.start()
            
        except Exception as e:
            messagebox.showerror("错误", f"播放失败: {str(e)}")
    
    def pause_audio(self):
        """暂停/继续播放"""
        if pygame.mixer.music.get_busy():
            if pygame.mixer.music.get_pos() > 0:
                pygame.mixer.music.pause()
                self.pause_button.config(text="▶️ 继续")
                self.status_var.set("已暂停")
            else:
                pygame.mixer.music.unpause()
                self.pause_button.config(text="⏸️ 暂停")
                self.status_var.set("正在播放...")
    
    def stop_audio(self):
        """停止播放"""
        pygame.mixer.music.stop()
        self.is_playing = False
        self.current_subtitle.set("")
        
        # 更新按钮状态
        self.play_button.config(state=tk.NORMAL)
        self.pause_button.config(state=tk.DISABLED)
        self.stop_play_button.config(state=tk.DISABLED)
        self.pause_button.config(text="⏸️ 暂停")
        
        self.status_var.set("已停止")
    
    def set_volume(self, value):
        """设置音量"""
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume(float(value))
    
    def subtitle_update_loop(self):
        """字幕更新循环（在后台线程运行）"""
        while self.is_playing and pygame.mixer.music.get_busy():
            try:
                # 获取当前播放位置（毫秒）
                current_ms = pygame.mixer.music.get_pos()
                if current_ms > 0:
                    self.root.after(0, self.update_subtitle, current_ms)
                time.sleep(0.05)  # 50ms 更新一次
            except:
                break
        
        # 播放结束
        self.root.after(0, self.stop_audio)
            
    def append_text(self, text):
        """追加文本到显示区域"""
        self.text_widget.config(state=tk.NORMAL)
        self.text_widget.insert(tk.END, text)
        self.text_widget.see(tk.END)
        self.text_widget.config(state=tk.DISABLED)
        self.root.update_idletasks()
        
    def clear_text(self):
        """清空文本显示"""
        self.text_widget.config(state=tk.NORMAL)
        self.text_widget.delete(1.0, tk.END)
        self.text_widget.config(state=tk.DISABLED)
        
    def start_transcription(self):
        """开始转写"""
        if not self.audio_path.get():
            messagebox.showerror("错误", "请先选择音频文件！")
            return
            
        if not Path(self.audio_path.get()).exists():
            messagebox.showerror("错误", "音频文件不存在！")
            return
            
        # 更新 UI 状态
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.is_running = True
        self.clear_text()
        self.progress.start()
        
        # 在后台线程中运行转写
        thread = threading.Thread(target=self.run_transcription, daemon=True)
        thread.start()
        
    def stop_transcription(self):
        """停止转写"""
        self.is_running = False
        self.status_var.set("正在停止...")
        
    def run_transcription(self):
        """执行转写（在后台线程中运行）"""
        try:
            # 记录开始时间
            self.transcribe_start_time = datetime.now()
            
            self.status_var.set("正在初始化模型...")
            self.append_text("=" * 60 + "\n")
            self.append_text("开始转写...\n")
            self.append_text("=" * 60 + "\n\n")
            
            # 创建转写器
            self.transcriber = AudiobookTranscriber()
            self.transcriber.config['model']['device'] = self.device.get()
            self.transcriber.config['output']['format'] = self.output_format.get()
            
            # 加载模型
            self.status_var.set("正在加载模型...")
            self.append_text("正在加载模型，请耐心等待...\n\n")
            self.transcriber.load_model()
            self.append_text("✓ 模型加载完成\n\n")
            
            # 转写音频
            self.status_var.set("正在转写音频...")
            self.append_text("开始转写音频...\n")
            self.append_text("-" * 60 + "\n")
            
            # 分割音频
            audio_path = Path(self.audio_path.get())
            chunks = self.transcriber.split_audio(audio_path)
            total_chunks = len(chunks)
            
            self.append_text(f"音频已分割为 {total_chunks} 个片段\n\n")
            
            # 转写每个片段
            results = []
            for i, chunk_info in enumerate(chunks, 1):
                if not self.is_running:
                    self.append_text("\n\n用户已停止转写\n")
                    break
                    
                self.status_var.set(f"正在转写: {i}/{total_chunks}")
                self.append_text(f"[{i}/{total_chunks}] 正在处理片段 {i}...\n")
                
                # 转写片段
                result = self.transcriber.transcribe_chunk(
                    chunk_info['audio'],
                    chunk_info['start_time']
                )
                result['start_time_ms'] = chunk_info['start_time']
                result['end_time_ms'] = chunk_info['end_time']
                results.append(result)
                
                # 实时显示结果
                start_min = result['start_time_ms'] // 60000
                start_sec = (result['start_time_ms'] % 60000) // 1000
                
                if self.output_format.get() == 'srt':
                    # SRT 格式
                    def ms_to_srt_time(ms):
                        hours = ms // 3600000
                        minutes = (ms % 3600000) // 60000
                        seconds = (ms % 60000) // 1000
                        millis = ms % 1000
                        return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"
                    
                    self.append_text(f"{i}\n")
                    self.append_text(f"{ms_to_srt_time(result['start_time_ms'])} --> {ms_to_srt_time(result['end_time_ms'])}\n")
                    self.append_text(f"{result['text']}\n\n")
                else:
                    # TXT/JSON 格式
                    self.append_text(f"[{start_min:02d}:{start_sec:02d}] ")
                    if self.transcriber.config['output'].get('include_speaker'):
                        self.append_text(f"[{result['speaker']}] ")
                    self.append_text(f"{result['text']}\n\n")
                
                self.root.update_idletasks()
            
            # 保存文件
            if results and self.is_running:
                self.append_text("\n" + "-" * 60 + "\n")
                self.append_text("正在保存结果...\n")
                self.transcriber._save_output(results, Path(self.output_path.get()))
                self.append_text(f"✓ 已保存到: {self.output_path.get()}\n")
                self.status_var.set(f"转写完成！输出: {self.output_path.get()}")
                
                # 显示统计信息
                self.append_text("\n" + "=" * 60 + "\n")
                self.append_text(f"✓ 转写完成！\n")
                self.append_text(f"共处理 {len(results)} 个片段\n")
                self.append_text(f"输出文件: {self.output_path.get()}\n")
                self.append_text("=" * 60 + "\n")
                
                messagebox.showinfo("成功", f"转写完成！\n\n输出文件:\n{self.output_path.get()}")
            
        except Exception as e:
            error_msg = f"错误: {str(e)}"
            self.append_text(f"\n\n❌ {error_msg}\n")
            self.status_var.set(error_msg)
            messagebox.showerror("错误", error_msg)
            
        finally:
            # 记录结束时间
            self.transcribe_end_time = datetime.now()
            
            # 更新效率统计
            self.root.after(0, self.update_efficiency_stats)
            
            # 恢复 UI 状态
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            self.is_running = False
            self.progress.stop()
            
    def run(self):
        """运行应用"""
        self.root.mainloop()


def main():
    """主函数"""
    app = AudiobookTranscriberGUI()
    app.run()


if __name__ == '__main__':
    main()
