"""
数据读取模块
负责读取和预处理期货、现货历史行情数据
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, Tuple
import config


class DataLoader:
    """数据加载器"""
    
    def __init__(self, futures_dir: str = None, spot_dir: str = None):
        """
        初始化数据加载器
        
        Args:
            futures_dir: 期货数据目录
            spot_dir: 现货数据目录
        """
        self.futures_dir = Path(futures_dir) if futures_dir else Path(config.FUTURES_DATA_DIR)
        self.spot_dir = Path(spot_dir) if spot_dir else Path(config.SPOT_DATA_DIR)
        
    def load_futures_data(self, code: str = None, file_path: str = None) -> pd.DataFrame:
        """
        加载期货数据
        
        Args:
            code: 期货合约代码，如果提供则从data/futures目录读取
            file_path: 数据文件路径，如果提供则直接读取该文件
            
        Returns:
            包含期货数据的DataFrame
        """
        if file_path:
            df = pd.read_csv(file_path)
        else:
            code = code or config.FUTURES_CODE
            file_path = self.futures_dir / f"{code}.csv"
            if not file_path.exists():
                raise FileNotFoundError(f"期货数据文件不存在: {file_path}")
            df = pd.read_csv(file_path)
        
        # 数据预处理
        df = self._preprocess_data(df, is_futures=True)
        return df
    
    def load_spot_data(self, code: str = None, file_path: str = None) -> pd.DataFrame:
        """
        加载现货数据
        
        Args:
            code: 现货代码，如果提供则从data/spot目录读取
            file_path: 数据文件路径，如果提供则直接读取该文件
            
        Returns:
            包含现货数据的DataFrame
        """
        if file_path:
            df = pd.read_csv(file_path)
        else:
            code = code or config.SPOT_CODE
            file_path = self.spot_dir / f"{code}.csv"
            if not file_path.exists():
                raise FileNotFoundError(f"现货数据文件不存在: {file_path}")
            df = pd.read_csv(file_path)
        
        # 数据预处理
        df = self._preprocess_data(df, is_futures=False)
        return df
    
    def load_aligned_data(self, futures_code: str = None, spot_code: str = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        加载并对齐期货和现货数据
        
        Args:
            futures_code: 期货合约代码
            spot_code: 现货代码
            
        Returns:
            (期货数据, 现货数据) 的元组，数据已按日期对齐
        """
        futures_df = self.load_futures_data(futures_code)
        spot_df = self.load_spot_data(spot_code)
        
        # 按日期对齐
        merged_df = pd.merge(
            futures_df, 
            spot_df, 
            on='date', 
            how='inner',
            suffixes=('_futures', '_spot')
        )
        
        # 分离数据
        futures_aligned = merged_df[[col for col in merged_df.columns if col.endswith('_futures') or col == 'date']].copy()
        spot_aligned = merged_df[[col for col in merged_df.columns if col.endswith('_spot') or col == 'date']].copy()
        
        # 重命名列
        futures_aligned.columns = [col.replace('_futures', '') for col in futures_aligned.columns]
        spot_aligned.columns = [col.replace('_spot', '') for col in spot_aligned.columns]
        
        # 按日期排序
        futures_aligned = futures_aligned.sort_values('date').reset_index(drop=True)
        spot_aligned = spot_aligned.sort_values('date').reset_index(drop=True)
        
        return futures_aligned, spot_aligned
    
    def _preprocess_data(self, df: pd.DataFrame, is_futures: bool = True) -> pd.DataFrame:
        """
        数据预处理
        
        Args:
            df: 原始数据
            is_futures: 是否为期货数据
            
        Returns:
            预处理后的数据
        """
        # 确保日期列为datetime类型
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
        elif 'Date' in df.columns:
            df['date'] = pd.to_datetime(df['Date'])
            df = df.drop('Date', axis=1)
        
        # 标准化列名
        column_mapping = config.FUTURES_COLUMNS if is_futures else config.SPOT_COLUMNS
        for old_col, new_col in column_mapping.items():
            if old_col != new_col and old_col in df.columns:
                df[new_col] = df[old_col]
                if old_col != new_col:
                    df = df.drop(old_col, axis=1)
        
        # 确保必要的列存在
        required_cols = ['date', 'open', 'high', 'low', 'close', 'volume']
        if is_futures:
            required_cols.append('open_interest')
        
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"缺少必要的列: {col}")
        
        # 数据类型转换
        numeric_cols = ['open', 'high', 'low', 'close', 'volume']
        if is_futures:
            numeric_cols.append('open_interest')
        
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # 删除缺失值
        df = df.dropna()
        
        # 按日期排序
        df = df.sort_values('date').reset_index(drop=True)
        
        return df
    
    def create_sample_data(self, start_date: str = "2020-01-01", end_date: str = "2023-12-31", 
                          base_price: float = 5000.0) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        创建示例数据（用于测试）
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            base_price: 基础价格
            
        Returns:
            (期货数据, 现货数据) 的元组
        """
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        dates = dates[dates.weekday < 5]  # 只保留工作日
        
        n = len(dates)
        np.random.seed(42)
        
        # 生成现货价格（随机游走）
        spot_returns = np.random.normal(0.0001, 0.02, n)
        spot_prices = base_price * np.exp(np.cumsum(spot_returns))
        
        # 生成期货价格（现货价格 + 基差）
        basis = np.random.normal(0, 0.01, n)  # 基差在-1%到1%之间波动
        futures_prices = spot_prices * (1 + basis)
        
        # 创建现货数据
        spot_df = pd.DataFrame({
            'date': dates,
            'open': spot_prices * (1 + np.random.normal(0, 0.005, n)),
            'high': spot_prices * (1 + np.abs(np.random.normal(0, 0.01, n))),
            'low': spot_prices * (1 - np.abs(np.random.normal(0, 0.01, n))),
            'close': spot_prices,
            'volume': np.random.randint(1000000, 10000000, n)
        })
        
        # 创建期货数据
        futures_df = pd.DataFrame({
            'date': dates,
            'open': futures_prices * (1 + np.random.normal(0, 0.005, n)),
            'high': futures_prices * (1 + np.abs(np.random.normal(0, 0.01, n))),
            'low': futures_prices * (1 - np.abs(np.random.normal(0, 0.01, n))),
            'close': futures_prices,
            'volume': np.random.randint(500000, 5000000, n),
            'open_interest': np.random.randint(10000, 100000, n)
        })
        
        return futures_df, spot_df
