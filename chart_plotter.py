import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import numpy as np
from typing import List, Optional, Tuple, Any
from datetime import datetime


class ChartPlotter:
    METRIC_UNITS = {
        '温度': '°C',
        '湿度': '%',
        '气压': 'hPa',
        '风速': 'm/s',
        '降水量': 'mm'
    }
    
    METRIC_COLORS = {
        '温度': '#ff6b6b',
        '湿度': '#4ecdc4',
        '气压': '#45b7d1',
        '风速': '#96ceb4',
        '降水量': '#5dade2'
    }
    
    def __init__(self):
        self.figures: dict = {}
        self.canvases: dict = {}
        
    def create_trend_chart(self, 
                           times: List, 
                           values: List[float], 
                           metric: str,
                           anomalies: Optional[List[int]] = None) -> Tuple[Figure, Any]:
        fig = Figure(figsize=(10, 6), dpi=100)
        ax = fig.add_subplot(111)
        
        color = self.METRIC_COLORS.get(metric, '#333333')
        unit = self.METRIC_UNITS.get(metric, '')
        
        ax.plot(times, values, color=color, linewidth=2, marker='o', markersize=4, label=metric)
        
        if anomalies and len(anomalies) > 0:
            anomaly_times = [times[i] for i in anomalies if i < len(times)]
            anomaly_values = [values[i] for i in anomalies if i < len(values)]
            if anomaly_times and anomaly_values:
                ax.scatter(anomaly_times, anomaly_values, color='red', s=50, zorder=5, label='异常数据')
        
        ax.set_xlabel('时间', fontsize=12)
        ax.set_ylabel(f'{metric} ({unit})', fontsize=12)
        ax.set_title(f'{metric} 变化趋势', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        if times and hasattr(times[0], 'strftime'):
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
            fig.autofmt_xdate()
        
        return fig, ax
    
    def create_precipitation_chart(self, 
                                    times: List, 
                                    values: List[float]) -> Tuple[Figure, Any]:
        fig = Figure(figsize=(10, 6), dpi=100)
        ax = fig.add_subplot(111)
        
        color = self.METRIC_COLORS.get('降水量', '#5dade2')
        
        x_pos = np.arange(len(values))
        bars = ax.bar(x_pos, values, color=color, alpha=0.7, label='降水量')
        
        ax.set_xlabel('时间', fontsize=12)
        ax.set_ylabel('降水量 (mm)', fontsize=12)
        ax.set_title('降水量分布', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')
        
        if times and len(times) > 0:
            tick_positions = x_pos[::max(1, len(x_pos) // 10)]
            tick_labels = []
            for i in tick_positions:
                if i < len(times):
                    t = times[i]
                    if hasattr(t, 'strftime'):
                        tick_labels.append(t.strftime('%m-%d %H:%M'))
                    else:
                        tick_labels.append(str(t))
            ax.set_xticks(tick_positions)
            ax.set_xticklabels(tick_labels, rotation=45, ha='right')
        
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax.annotate(f'{height:.1f}',
                           xy=(bar.get_x() + bar.get_width() / 2, height),
                           xytext=(0, 3),
                           textcoords="offset points",
                           ha='center', va='bottom', fontsize=8)
        
        return fig, ax
    
    def create_wind_rose(self, 
                         speeds: List[float], 
                         directions: List[float]) -> Tuple[Figure, Any]:
        fig = Figure(figsize=(8, 8), dpi=100)
        ax = fig.add_subplot(111, projection='polar')
        
        if not speeds or not directions:
            ax.set_title('风向玫瑰图 (无数据)', fontsize=14, fontweight='bold')
            return fig, ax
        
        directions_rad = np.radians(directions)
        
        direction_bin_edges = np.arange(0, 361, 22.5)
        num_direction_bins = len(direction_bin_edges) - 1
        
        bin_centers_deg = direction_bin_edges[:-1] + 22.5 / 2
        bin_centers_rad = np.radians(bin_centers_deg)
        
        speed_bins = [0, 2, 4, 6, 8, 10, float('inf')]
        speed_labels = ['0-2', '2-4', '4-6', '6-8', '8-10', '>10']
        colors = ['#e0f7fa', '#80deea', '#26c6da', '#00acc1', '#00838f', '#006064']
        
        hist, _, _ = np.histogram2d(
            directions_rad, speeds,
            bins=[np.radians(direction_bin_edges), speed_bins]
        )
        
        width = 2 * np.pi / num_direction_bins
        
        bottoms = np.zeros(num_direction_bins)
        for i in range(len(speed_bins) - 1):
            ax.bar(
                bin_centers_rad,
                hist[:, i],
                width=width,
                bottom=bottoms,
                color=colors[i],
                label=speed_labels[i],
                alpha=0.8,
                align='center'
            )
            bottoms += hist[:, i]
        
        ax.set_theta_direction(-1)
        ax.set_theta_offset(np.pi / 2)
        
        tick_positions_deg = [0, 45, 90, 135, 180, 225, 270, 315]
        tick_labels = ['北', '东北', '东', '东南', '南', '西南', '西', '西北']
        
        ax.set_xticks(np.radians(tick_positions_deg))
        ax.set_xticklabels(tick_labels, fontsize=11, fontweight='bold')
        
        ax.set_yticklabels([])
        ax.set_title('风向玫瑰图', fontsize=14, fontweight='bold', pad=20)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), title='风速 (m/s)')
        
        return fig, ax
    
    def create_multi_trend_chart(self, 
                                  data_dict: dict,
                                  title: str = "多指标趋势对比") -> Tuple[Figure, Any]:
        fig = Figure(figsize=(12, 8), dpi=100)
        ax = fig.add_subplot(111)
        
        lines = []
        labels = []
        
        for metric, (times, values) in data_dict.items():
            if times and values:
                color = self.METRIC_COLORS.get(metric, '#333333')
                line, = ax.plot(times, values, color=color, linewidth=2, marker='o', markersize=3)
                lines.append(line)
                labels.append(metric)
        
        ax.set_xlabel('时间', fontsize=12)
        ax.set_ylabel('数值', fontsize=12)
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.legend(lines, labels)
        ax.grid(True, alpha=0.3)
        
        first_times = list(data_dict.values())[0][0] if data_dict else []
        if first_times and hasattr(first_times[0], 'strftime'):
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
            fig.autofmt_xdate()
        
        return fig, ax
    
    def embed_in_tkinter(self, fig: Figure, parent_widget) -> Tuple[FigureCanvasTkAgg, NavigationToolbar2Tk]:
        canvas = FigureCanvasTkAgg(fig, master=parent_widget)
        canvas.draw()
        
        toolbar = NavigationToolbar2Tk(canvas, parent_widget)
        toolbar.update()
        
        return canvas, toolbar
    
    def save_figure(self, fig: Figure, file_path: str, dpi: int = 300) -> Tuple[bool, str]:
        try:
            fig.savefig(file_path, dpi=dpi, bbox_inches='tight', 
                       facecolor='white', edgecolor='none')
            return True, "图表保存成功"
        except Exception as e:
            return False, f"保存图表时出错: {str(e)}"
