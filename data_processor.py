import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any


class DataProcessor:
    METRIC_MAPPING = {
        '温度': ['temperature', 'temp', '气温', '温度'],
        '湿度': ['humidity', 'hum', '相对湿度', '湿度'],
        '气压': ['pressure', 'pres', '大气压力', '气压'],
        '风速': ['wind_speed', 'windspeed', '风速'],
        '风向': ['wind_direction', 'winddirection', '风向'],
        '降水量': ['precipitation', 'precip', 'rainfall', '降水量', '降雨量'],
        '时间': ['time', 'date', 'datetime', '时间', '日期', '观测时间']
    }
    
    NORMAL_RANGES = {
        '温度': (-40, 50),
        '湿度': (0, 100),
        '气压': (950, 1060),
        '风速': (0, 50),
        '降水量': (0, 500)
    }
    
    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self.column_mapping: Dict[str, str] = {}
        self.anomalies: Dict[str, List[int]] = {}
    
    def load_file(self, file_path: str) -> Tuple[bool, str]:
        try:
            file_path_lower = file_path.lower()
            
            if file_path_lower.endswith('.csv'):
                try:
                    self.df = pd.read_csv(file_path, encoding='utf-8-sig')
                except UnicodeDecodeError:
                    self.df = pd.read_csv(file_path, encoding='gbk')
                except Exception as e:
                    return False, f"读取 CSV 文件失败: {str(e)}"
            
            elif file_path_lower.endswith('.xlsx'):
                try:
                    self.df = pd.read_excel(file_path, engine='openpyxl')
                except ImportError:
                    return False, "缺少 openpyxl 库，请运行: pip install openpyxl"
                except Exception as e:
                    return False, f"读取 XLSX 文件失败: {str(e)}"
            
            elif file_path_lower.endswith('.xls'):
                try:
                    self.df = pd.read_excel(file_path, engine='xlrd')
                except ImportError:
                    try:
                        self.df = pd.read_excel(file_path, engine='openpyxl')
                    except Exception:
                        return False, "缺少 xlrd 或 openpyxl 库，请运行: pip install xlrd openpyxl"
                except Exception as e:
                    return False, f"读取 XLS 文件失败: {str(e)}"
            
            else:
                return False, "不支持的文件格式，请使用 CSV 或 Excel 文件"
            
            if self.df is None or self.df.empty:
                return False, "文件为空或无法读取数据"
            
            self._map_columns()
            self._process_data()
            self._detect_anomalies()
            
            rows_count = len(self.df)
            cols_count = len(self.df.columns)
            
            return True, f"数据加载成功，共 {rows_count} 行 {cols_count} 列"
        
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            return False, f"加载文件时出错: {str(e)}\n\n详细信息: {error_details}"
    
    def _map_columns(self):
        self.column_mapping = {}
        if self.df is None:
            return
        
        for standard_name, possible_names in self.METRIC_MAPPING.items():
            for col in self.df.columns:
                col_lower = str(col).lower().strip()
                for possible in possible_names:
                    if possible.lower() in col_lower or col_lower == possible.lower():
                        self.column_mapping[standard_name] = str(col)
                        break
                if standard_name in self.column_mapping:
                    break
    
    def _process_data(self):
        if self.df is None:
            return
        
        if '时间' in self.column_mapping:
            time_col = self.column_mapping['时间']
            self.df[time_col] = pd.to_datetime(self.df[time_col], errors='coerce')
            self.df = self.df.dropna(subset=[time_col])
            self.df = self.df.sort_values(by=time_col)
        
        numeric_metrics = ['温度', '湿度', '气压', '风速', '降水量']
        for metric in numeric_metrics:
            if metric in self.column_mapping:
                col = self.column_mapping[metric]
                self.df[col] = pd.to_numeric(self.df[col], errors='coerce')
    
    def _detect_anomalies(self):
        self.anomalies = {}
        if self.df is None:
            return
        
        for metric, (min_val, max_val) in self.NORMAL_RANGES.items():
            if metric in self.column_mapping:
                col = self.column_mapping[metric]
                if col in self.df.columns:
                    anomaly_indices = self.df[
                        (self.df[col] < min_val) | 
                        (self.df[col] > max_val) | 
                        (self.df[col].isna())
                    ].index.tolist()
                    if anomaly_indices:
                        self.anomalies[metric] = anomaly_indices
    
    def get_latest_data(self) -> Optional[Dict[str, Any]]:
        if self.df is None or len(self.df) == 0:
            return None
        
        latest_row = self.df.iloc[-1]
        result = {}
        
        for standard_name, col_name in self.column_mapping.items():
            if col_name in latest_row.index:
                value = latest_row[col_name]
                if pd.isna(value):
                    result[standard_name] = None
                elif standard_name in ['温度', '湿度', '气压', '风速', '降水量']:
                    result[standard_name] = round(float(value), 2)
                else:
                    result[standard_name] = value
        
        return result
    
    def get_time_range(self) -> Optional[Tuple[datetime, datetime]]:
        if self.df is None or '时间' not in self.column_mapping:
            return None
        
        time_col = self.column_mapping['时间']
        return (self.df[time_col].min(), self.df[time_col].max())
    
    def filter_by_time_range(self, start_time: datetime, end_time: datetime) -> Optional[pd.DataFrame]:
        if self.df is None or '时间' not in self.column_mapping:
            return None
        
        time_col = self.column_mapping['时间']
        filtered = self.df[(self.df[time_col] >= start_time) & (self.df[time_col] <= end_time)]
        return filtered
    
    def get_metric_data(self, metric: str, filtered_df: Optional[pd.DataFrame] = None) -> Tuple[List, List]:
        df = filtered_df if filtered_df is not None else self.df
        if df is None:
            return [], []
        
        if metric not in self.column_mapping:
            return [], []
        
        time_col = self.column_mapping.get('时间')
        metric_col = self.column_mapping[metric]
        
        if time_col and time_col in df.columns:
            valid_data = df[[time_col, metric_col]].dropna()
            return valid_data[time_col].tolist(), valid_data[metric_col].tolist()
        else:
            valid_data = df[metric_col].dropna()
            return list(range(len(valid_data))), valid_data.tolist()
    
    def get_precipitation_data(self, filtered_df: Optional[pd.DataFrame] = None) -> Tuple[List, List]:
        return self.get_metric_data('降水量', filtered_df)
    
    def get_wind_data(self, filtered_df: Optional[pd.DataFrame] = None) -> Tuple[List[float], List[float]]:
        df = filtered_df if filtered_df is not None else self.df
        if df is None:
            return [], []
        
        speed_col = self.column_mapping.get('风速')
        direction_col = self.column_mapping.get('风向')
        
        if not speed_col or not direction_col:
            return [], []
        
        valid_data = df[[speed_col, direction_col]].dropna()
        
        directions = []
        for d in valid_data[direction_col]:
            if isinstance(d, str):
                dir_map = {'北': 0, '东北': 45, '东': 90, '东南': 135,
                          '南': 180, '西南': 225, '西': 270, '西北': 315,
                          'N': 0, 'NE': 45, 'E': 90, 'SE': 135,
                          'S': 180, 'SW': 225, 'W': 270, 'NW': 315}
                directions.append(dir_map.get(d.upper(), float(d) if d.replace('.', '').isdigit() else 0))
            else:
                directions.append(float(d) % 360)
        
        return valid_data[speed_col].tolist(), directions
    
    def get_statistics(self, filtered_df: Optional[pd.DataFrame] = None) -> Dict[str, Dict[str, float]]:
        df = filtered_df if filtered_df is not None else self.df
        if df is None:
            return {}
        
        stats = {}
        numeric_metrics = ['温度', '湿度', '气压', '风速', '降水量']
        
        for metric in numeric_metrics:
            if metric in self.column_mapping:
                col = self.column_mapping[metric]
                if col in df.columns:
                    data = df[col].dropna()
                    if len(data) > 0:
                        stats[metric] = {
                            '最小值': round(data.min(), 2),
                            '最大值': round(data.max(), 2),
                            '平均值': round(data.mean(), 2),
                            '标准差': round(data.std(), 2),
                            '数据量': len(data)
                        }
        
        return stats
    
    def export_data(self, file_path: str, filtered_df: Optional[pd.DataFrame] = None) -> Tuple[bool, str]:
        df = filtered_df if filtered_df is not None else self.df
        if df is None:
            return False, "没有数据可导出"
        
        try:
            if file_path.endswith('.csv'):
                df.to_csv(file_path, index=False, encoding='utf-8-sig')
            elif file_path.endswith(('.xlsx', '.xls')):
                df.to_excel(file_path, index=False)
            else:
                return False, "不支持的导出格式"
            return True, "数据导出成功"
        except Exception as e:
            return False, f"导出数据时出错: {str(e)}"
    
    def has_data(self) -> bool:
        return self.df is not None and len(self.df) > 0
    
    def get_available_metrics(self) -> List[str]:
        return list(self.column_mapping.keys())
    
    def get_anomaly_count(self) -> int:
        count = 0
        for indices in self.anomalies.values():
            count += len(indices)
        return count
