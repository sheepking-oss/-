import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib
matplotlib.use('TkAgg')
from datetime import datetime
from typing import Optional, Dict, Any
import threading
import os

from data_processor import DataProcessor
from chart_plotter import ChartPlotter


class WeatherStationApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("气象站地面观测数据可视化工具")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 700)
        
        self.data_processor = DataProcessor()
        self.chart_plotter = ChartPlotter()
        
        self.current_filtered_df = None
        self.current_chart_canvas = None
        self.current_chart_fig = None
        self.auto_refresh = False
        self.refresh_interval = 5000
        
        self._setup_styles()
        self._create_menu()
        self._create_main_layout()
        self._initialize_status()
    
    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Title.TLabel', font=('Microsoft YaHei', 16, 'bold'))
        style.configure('Header.TLabel', font=('Microsoft YaHei', 11, 'bold'))
        style.configure('Value.TLabel', font=('Microsoft YaHei', 14, 'bold'))
        style.configure('Anomaly.TLabel', font=('Microsoft YaHei', 14, 'bold'), foreground='red')
        style.configure('Status.TLabel', font=('Microsoft YaHei', 10))
        
        style.configure('Action.TButton', font=('Microsoft YaHei', 10), padding=8)
        style.configure('Small.TButton', font=('Microsoft YaHei', 9), padding=5)
        
        style.configure('Card.TFrame', background='#ffffff')
        style.configure('Info.TFrame', background='#f8f9fa')
    
    def _create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="导入数据", command=self._import_data, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="导出数据", command=self._export_data, accelerator="Ctrl+S")
        file_menu.add_command(label="导出当前图表", command=self._export_chart, accelerator="Ctrl+E")
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit, accelerator="Ctrl+Q")
        
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="视图", menu=view_menu)
        view_menu.add_command(label="温度趋势", command=lambda: self._show_chart('温度趋势'))
        view_menu.add_command(label="湿度趋势", command=lambda: self._show_chart('湿度趋势'))
        view_menu.add_command(label="气压趋势", command=lambda: self._show_chart('气压趋势'))
        view_menu.add_command(label="风速趋势", command=lambda: self._show_chart('风速趋势'))
        view_menu.add_command(label="降水量图", command=lambda: self._show_chart('降水量图'))
        view_menu.add_command(label="风向玫瑰图", command=lambda: self._show_chart('风向玫瑰图'))
        view_menu.add_command(label="多指标对比", command=lambda: self._show_chart('多指标对比'))
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="使用说明", command=self._show_help)
        help_menu.add_command(label="关于", command=self._show_about)
        
        self.root.bind_all("<Control-o>", lambda e: self._import_data())
        self.root.bind_all("<Control-s>", lambda e: self._export_data())
        self.root.bind_all("<Control-e>", lambda e: self._export_chart())
        self.root.bind_all("<Control-q>", lambda e: self.root.quit())
    
    def _create_main_layout(self):
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.top_frame = ttk.Frame(self.main_frame)
        self.top_frame.pack(fill=tk.X, pady=(0, 10))
        
        self._create_toolbar()
        self._create_data_display()
        
        self.center_frame = ttk.Frame(self.main_frame)
        self.center_frame.pack(fill=tk.BOTH, expand=True)
        
        self.left_panel = ttk.Frame(self.center_frame, width=250)
        self.left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        self.left_panel.pack_propagate(False)
        
        self._create_control_panel()
        
        self.right_panel = ttk.Frame(self.center_frame)
        self.right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self._create_chart_panel()
        
        self.bottom_frame = ttk.Frame(self.main_frame)
        self.bottom_frame.pack(fill=tk.X, pady=(10, 0))
        
        self._create_status_bar()
    
    def _create_toolbar(self):
        toolbar = ttk.Frame(self.top_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(toolbar, text="📁 导入数据", style='Action.TButton', 
                  command=self._import_data).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(toolbar, text="🔄 刷新数据", style='Action.TButton',
                  command=self._refresh_data).pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        ttk.Button(toolbar, text="📊 趋势图", style='Action.TButton',
                  command=lambda: self._show_chart('温度趋势')).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(toolbar, text="🌧️ 降水量", style='Action.TButton',
                  command=lambda: self._show_chart('降水量图')).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(toolbar, text="🧭 风向图", style='Action.TButton',
                  command=lambda: self._show_chart('风向玫瑰图')).pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        self.auto_refresh_var = tk.BooleanVar()
        ttk.Checkbutton(toolbar, text="自动刷新", variable=self.auto_refresh_var,
                       command=self._toggle_auto_refresh).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(toolbar, text="间隔:").pack(side=tk.LEFT, padx=5)
        self.refresh_combo = ttk.Combobox(toolbar, values=['5秒', '10秒', '30秒', '1分钟'],
                                          width=8, state='readonly')
        self.refresh_combo.set('5秒')
        self.refresh_combo.pack(side=tk.LEFT, padx=5)
        self.refresh_combo.bind('<<ComboboxSelected>>', self._on_refresh_interval_change)
    
    def _create_data_display(self):
        data_frame = ttk.LabelFrame(self.top_frame, text="最新观测数据", padding=10)
        data_frame.pack(fill=tk.X)
        
        self.data_widgets = {}
        metrics = ['时间', '温度', '湿度', '气压', '风速', '风向', '降水量']
        
        for i, metric in enumerate(metrics):
            frame = ttk.Frame(data_frame)
            frame.grid(row=0, column=i, padx=20, pady=5, sticky='nsew')
            
            ttk.Label(frame, text=metric, style='Header.TLabel').pack()
            
            value_label = ttk.Label(frame, text='--', style='Value.TLabel')
            value_label.pack()
            
            unit_map = {
                '温度': '°C', '湿度': '%', '气压': 'hPa',
                '风速': 'm/s', '降水量': 'mm', '风向': '°'
            }
            unit = unit_map.get(metric, '')
            if unit:
                ttk.Label(frame, text=f'({unit})', style='Status.TLabel').pack()
            
            self.data_widgets[metric] = value_label
        
        for i in range(len(metrics)):
            data_frame.columnconfigure(i, weight=1)
    
    def _create_control_panel(self):
        control_frame = ttk.LabelFrame(self.left_panel, text="控制面板", padding=10)
        control_frame.pack(fill=tk.BOTH, expand=True)
        
        filter_frame = ttk.LabelFrame(control_frame, text="时间筛选", padding=10)
        filter_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(filter_frame, text="开始时间:").pack(anchor=tk.W)
        self.start_time_entry = ttk.Entry(filter_frame, width=20)
        self.start_time_entry.pack(fill=tk.X, pady=2)
        
        ttk.Label(filter_frame, text="结束时间:").pack(anchor=tk.W, pady=(10, 0))
        self.end_time_entry = ttk.Entry(filter_frame, width=20)
        self.end_time_entry.pack(fill=tk.X, pady=2)
        
        btn_frame = ttk.Frame(filter_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(btn_frame, text="应用筛选", style='Small.TButton',
                  command=self._apply_filter).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="清除筛选", style='Small.TButton',
                  command=self._clear_filter).pack(side=tk.LEFT, padx=2)
        
        chart_frame = ttk.LabelFrame(control_frame, text="图表类型", padding=10)
        chart_frame.pack(fill=tk.X, pady=5)
        
        chart_types = ['温度趋势', '湿度趋势', '气压趋势', '风速趋势', 
                      '降水量图', '风向玫瑰图', '多指标对比']
        
        self.chart_var = tk.StringVar(value='温度趋势')
        
        for chart in chart_types:
            ttk.Radiobutton(chart_frame, text=chart, value=chart, 
                           variable=self.chart_var,
                           command=lambda c=chart: self._show_chart(c)).pack(anchor=tk.W, pady=2)
        
        stats_frame = ttk.LabelFrame(control_frame, text="数据统计", padding=10)
        stats_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.stats_text = tk.Text(stats_frame, height=10, width=25, font=('Consolas', 9), state=tk.DISABLED)
        self.stats_text.pack(fill=tk.BOTH, expand=True)
        
        anomaly_frame = ttk.LabelFrame(control_frame, text="异常检测", padding=10)
        anomaly_frame.pack(fill=tk.X, pady=5)
        
        self.anomaly_label = ttk.Label(anomaly_frame, text="未检测到异常", 
                                       style='Status.TLabel')
        self.anomaly_label.pack()
    
    def _create_chart_panel(self):
        self.chart_frame = ttk.LabelFrame(self.right_panel, text="图表显示", padding=10)
        self.chart_frame.pack(fill=tk.BOTH, expand=True)
        
        placeholder = ttk.Label(self.chart_frame, 
                                text="请导入数据并选择图表类型\n\n支持的图表:\n• 温度/湿度/气压/风速趋势图\n• 降水量柱状图\n• 风向玫瑰图\n• 多指标对比图",
                                font=('Microsoft YaHei', 12),
                                foreground='gray',
                                justify=tk.CENTER)
        placeholder.pack(expand=True)
        self.placeholder_label = placeholder
    
    def _create_status_bar(self):
        status_frame = ttk.Frame(self.bottom_frame)
        status_frame.pack(fill=tk.X)
        
        self.status_label = ttk.Label(status_frame, text="就绪 - 请导入数据文件", 
                                      style='Status.TLabel')
        self.status_label.pack(side=tk.LEFT)
        
        self.file_label = ttk.Label(status_frame, text="", style='Status.TLabel')
        self.file_label.pack(side=tk.LEFT, padx=50)
        
        self.data_count_label = ttk.Label(status_frame, text="数据量: 0", style='Status.TLabel')
        self.data_count_label.pack(side=tk.RIGHT)
    
    def _initialize_status(self):
        self._update_status("就绪 - 请导入数据文件 (CSV 或 Excel)")
    
    def _update_status(self, message: str):
        self.status_label.config(text=message)
    
    def _import_data(self):
        file_path = filedialog.askopenfilename(
            title="选择气象数据文件",
            filetypes=[
                ("所有支持的文件", "*.csv *.xlsx *.xls"),
                ("CSV 文件", "*.csv"),
                ("Excel 文件", "*.xlsx *.xls")
            ]
        )
        
        if not file_path:
            return
        
        self._update_status(f"正在加载文件: {file_path}")
        self.root.update()
        
        success, message = self.data_processor.load_file(file_path)
        
        if success:
            self._update_status(message)
            self.file_label.config(text=f"文件: {os.path.basename(file_path)}")
            self.current_filtered_df = None
            
            self._update_data_display()
            self._update_statistics()
            self._update_anomaly_info()
            self._update_time_filters()
            self._update_data_count()
            
            if self.chart_var.get():
                self._show_chart(self.chart_var.get())
            
            messagebox.showinfo("成功", message + f"\n\n检测到的指标: {', '.join(self.data_processor.get_available_metrics())}")
        else:
            self._update_status(f"加载失败: {message}")
            messagebox.showerror("错误", message)
    
    def _refresh_data(self):
        if not self.data_processor.has_data():
            messagebox.showwarning("警告", "没有已加载的数据")
            return
        
        self._update_data_display()
        self._update_statistics()
        self._update_anomaly_info()
        self._update_data_count()
        
        if self.current_chart_fig and self.chart_var.get():
            self._show_chart(self.chart_var.get())
        
        self._update_status("数据已刷新")
    
    def _update_data_display(self):
        latest_data = self.data_processor.get_latest_data()
        
        if not latest_data:
            for metric, widget in self.data_widgets.items():
                widget.config(text='--', style='Value.TLabel')
            return
        
        for metric, widget in self.data_widgets.items():
            value = latest_data.get(metric)
            
            if value is None:
                widget.config(text='--', style='Value.TLabel')
            elif metric == '时间':
                if hasattr(value, 'strftime'):
                    widget.config(text=value.strftime('%Y-%m-%d %H:%M:%S'))
                else:
                    widget.config(text=str(value))
            elif metric == '风向':
                if isinstance(value, (int, float)):
                    directions = ['北', '东北', '东', '东南', '南', '西南', '西', '西北']
                    idx = int((float(value) % 360) / 45)
                    widget.config(text=f"{value:.0f} ({directions[idx % 8]})")
                else:
                    widget.config(text=str(value))
            else:
                is_anomaly = metric in self.data_processor.anomalies
                style = 'Anomaly.TLabel' if is_anomaly else 'Value.TLabel'
                widget.config(text=f"{value}", style=style)
    
    def _update_statistics(self):
        stats = self.data_processor.get_statistics(self.current_filtered_df)
        
        self.stats_text.config(state=tk.NORMAL)
        self.stats_text.delete(1.0, tk.END)
        
        if not stats:
            self.stats_text.insert(tk.END, "暂无统计数据\n")
        else:
            for metric, stat_dict in stats.items():
                self.stats_text.insert(tk.END, f"【{metric}】\n")
                for key, value in stat_dict.items():
                    if key == '数据量':
                        self.stats_text.insert(tk.END, f"  {key}: {int(value)}\n")
                    else:
                        self.stats_text.insert(tk.END, f"  {key}: {value}\n")
                self.stats_text.insert(tk.END, "\n")
        
        self.stats_text.config(state=tk.DISABLED)
    
    def _update_anomaly_info(self):
        anomaly_count = self.data_processor.get_anomaly_count()
        
        if anomaly_count > 0:
            self.anomaly_label.config(
                text=f"检测到 {anomaly_count} 个异常数据点!",
                foreground='red'
            )
        else:
            self.anomaly_label.config(
                text="未检测到异常数据",
                foreground='green'
            )
    
    def _update_time_filters(self):
        time_range = self.data_processor.get_time_range()
        
        if time_range:
            start, end = time_range
            self.start_time_entry.delete(0, tk.END)
            self.start_time_entry.insert(0, start.strftime('%Y-%m-%d %H:%M:%S'))
            
            self.end_time_entry.delete(0, tk.END)
            self.end_time_entry.insert(0, end.strftime('%Y-%m-%d %H:%M:%S'))
    
    def _update_data_count(self):
        if self.current_filtered_df is not None:
            count = len(self.current_filtered_df)
            total = len(self.data_processor.df) if self.data_processor.df is not None else 0
            self.data_count_label.config(text=f"数据量: {count}/{total} (已筛选)")
        elif self.data_processor.df is not None:
            count = len(self.data_processor.df)
            self.data_count_label.config(text=f"数据量: {count}")
        else:
            self.data_count_label.config(text="数据量: 0")
    
    def _apply_filter(self):
        if not self.data_processor.has_data():
            messagebox.showwarning("警告", "没有已加载的数据")
            return
        
        start_str = self.start_time_entry.get().strip()
        end_str = self.end_time_entry.get().strip()
        
        try:
            start_time = datetime.strptime(start_str, '%Y-%m-%d %H:%M:%S')
            end_time = datetime.strptime(end_str, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                start_time = datetime.strptime(start_str, '%Y-%m-%d %H:%M')
                end_time = datetime.strptime(end_str, '%Y-%m-%d %H:%M')
            except ValueError:
                messagebox.showerror("错误", "时间格式错误，请使用: YYYY-MM-DD HH:MM:SS")
                return
        
        filtered = self.data_processor.filter_by_time_range(start_time, end_time)
        
        if filtered is None or len(filtered) == 0:
            messagebox.showwarning("警告", "筛选后没有数据")
            return
        
        self.current_filtered_df = filtered
        self._update_data_count()
        self._update_statistics()
        
        if self.chart_var.get():
            self._show_chart(self.chart_var.get())
        
        self._update_status(f"已应用时间筛选: {start_str} - {end_str}")
    
    def _clear_filter(self):
        self.current_filtered_df = None
        self._update_time_filters()
        self._update_data_count()
        self._update_statistics()
        
        if self.chart_var.get():
            self._show_chart(self.chart_var.get())
        
        self._update_status("已清除时间筛选")
    
    def _show_chart(self, chart_type: str):
        if not self.data_processor.has_data():
            messagebox.showwarning("警告", "请先导入数据文件")
            return
        
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        
        fig = None
        title = ""
        
        try:
            if chart_type == '温度趋势':
                times, values = self.data_processor.get_metric_data('温度', self.current_filtered_df)
                if times and values:
                    fig, _ = self.chart_plotter.create_trend_chart(times, values, '温度')
                    title = "温度变化趋势"
                else:
                    messagebox.showwarning("警告", "没有温度数据")
                    return
            
            elif chart_type == '湿度趋势':
                times, values = self.data_processor.get_metric_data('湿度', self.current_filtered_df)
                if times and values:
                    fig, _ = self.chart_plotter.create_trend_chart(times, values, '湿度')
                    title = "湿度变化趋势"
                else:
                    messagebox.showwarning("警告", "没有湿度数据")
                    return
            
            elif chart_type == '气压趋势':
                times, values = self.data_processor.get_metric_data('气压', self.current_filtered_df)
                if times and values:
                    fig, _ = self.chart_plotter.create_trend_chart(times, values, '气压')
                    title = "气压变化趋势"
                else:
                    messagebox.showwarning("警告", "没有气压数据")
                    return
            
            elif chart_type == '风速趋势':
                times, values = self.data_processor.get_metric_data('风速', self.current_filtered_df)
                if times and values:
                    fig, _ = self.chart_plotter.create_trend_chart(times, values, '风速')
                    title = "风速变化趋势"
                else:
                    messagebox.showwarning("警告", "没有风速数据")
                    return
            
            elif chart_type == '降水量图':
                times, values = self.data_processor.get_precipitation_data(self.current_filtered_df)
                if times and values:
                    fig, _ = self.chart_plotter.create_precipitation_chart(times, values)
                    title = "降水量分布"
                else:
                    messagebox.showwarning("警告", "没有降水量数据")
                    return
            
            elif chart_type == '风向玫瑰图':
                speeds, directions = self.data_processor.get_wind_data(self.current_filtered_df)
                fig, _ = self.chart_plotter.create_wind_rose(speeds, directions)
                title = "风向玫瑰图"
            
            elif chart_type == '多指标对比':
                data_dict = {}
                for metric in ['温度', '湿度', '气压', '风速']:
                    times, values = self.data_processor.get_metric_data(metric, self.current_filtered_df)
                    if times and values:
                        data_dict[metric] = (times, values)
                
                if data_dict:
                    fig, _ = self.chart_plotter.create_multi_trend_chart(data_dict)
                    title = "多指标趋势对比"
                else:
                    messagebox.showwarning("警告", "没有可用的指标数据")
                    return
            
            if fig:
                self.current_chart_fig = fig
                
                canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
                canvas.draw()
                
                toolbar_frame = ttk.Frame(self.chart_frame)
                toolbar_frame.pack(fill=tk.X, pady=(0, 5))
                
                from matplotlib.backends.backend_tkagg import NavigationToolbar2Tk
                toolbar = NavigationToolbar2Tk(canvas, toolbar_frame)
                toolbar.update()
                
                canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
                
                self.current_chart_canvas = canvas
                self._update_status(f"已显示: {title}")
        
        except Exception as e:
            messagebox.showerror("错误", f"绘制图表时出错: {str(e)}")
    
    def _export_data(self):
        if not self.data_processor.has_data():
            messagebox.showwarning("警告", "没有可导出的数据")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="导出数据",
            defaultextension=".csv",
            filetypes=[
                ("CSV 文件", "*.csv"),
                ("Excel 文件", "*.xlsx")
            ]
        )
        
        if not file_path:
            return
        
        success, message = self.data_processor.export_data(file_path, self.current_filtered_df)
        
        if success:
            messagebox.showinfo("成功", message)
            self._update_status(f"数据已导出到: {file_path}")
        else:
            messagebox.showerror("错误", message)
    
    def _export_chart(self):
        if not self.current_chart_fig:
            messagebox.showwarning("警告", "没有可导出的图表")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="导出图表",
            defaultextension=".png",
            filetypes=[
                ("PNG 图片", "*.png"),
                ("JPG 图片", "*.jpg"),
                ("PDF 文件", "*.pdf")
            ]
        )
        
        if not file_path:
            return
        
        success, message = self.chart_plotter.save_figure(self.current_chart_fig, file_path)
        
        if success:
            messagebox.showinfo("成功", message)
            self._update_status(f"图表已导出到: {file_path}")
        else:
            messagebox.showerror("错误", message)
    
    def _toggle_auto_refresh(self):
        self.auto_refresh = self.auto_refresh_var.get()
        if self.auto_refresh:
            self._schedule_refresh()
    
    def _schedule_refresh(self):
        if self.auto_refresh:
            self._refresh_data()
            self.root.after(self.refresh_interval, self._schedule_refresh)
    
    def _on_refresh_interval_change(self, event=None):
        interval_map = {
            '5秒': 5000,
            '10秒': 10000,
            '30秒': 30000,
            '1分钟': 60000
        }
        selected = self.refresh_combo.get()
        self.refresh_interval = interval_map.get(selected, 5000)
    
    def _show_help(self):
        help_text = """气象站数据可视化工具 - 使用说明

【功能特性】
• 支持导入 CSV 和 Excel 格式的气象数据
• 自动识别温度、湿度、气压、风速、风向、降水量等指标
• 实时显示最新观测数据
• 生成多种可视化图表：
  - 趋势折线图（温度、湿度、气压、风速）
  - 降水量柱状图
  - 风向玫瑰图
  - 多指标对比图

【数据格式要求】
CSV/Excel 文件应包含以下列（列名不区分大小写）：
• 时间/日期/观测时间
• 温度/temp/temperature
• 湿度/hum/humidity
• 气压/pres/pressure
• 风速/wind_speed
• 风向/wind_direction
• 降水量/precipitation/rainfall

【操作说明】
1. 点击"导入数据"选择数据文件
2. 使用时间筛选功能选择数据范围
3. 在左侧选择图表类型查看可视化
4. 支持导出数据和图表

【异常数据检测】
系统自动检测超出正常范围的数据：
• 温度: -40°C ~ 50°C
• 湿度: 0% ~ 100%
• 气压: 950hPa ~ 1060hPa
• 风速: 0 ~ 50m/s
• 降水量: 0 ~ 500mm
"""
        messagebox.showinfo("使用说明", help_text)
    
    def _show_about(self):
        about_text = """气象站地面观测数据可视化工具
版本 1.0

基于以下技术开发：
• Python 3
• Tkinter (GUI框架)
• pandas (数据处理)
• matplotlib (图表绘制)

功能：
• 数据导入与导出
• 实时数据展示
• 多类型图表可视化
• 时间范围筛选
• 异常数据检测
"""
        messagebox.showinfo("关于", about_text)


def main():
    root = tk.Tk()
    app = WeatherStationApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
