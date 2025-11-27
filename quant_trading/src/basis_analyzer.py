"""
基差分析模块
计算期货与现货之间的基差、基差率等指标，识别套利机会
"""

import pandas as pd
import numpy as np
from typing import Tuple
import config


class BasisAnalyzer:
    """基差分析器"""
    
    def __init__(self, lookback: int = None, std_multiplier: float = None):
        """
        初始化基差分析器
        
        Args:
            lookback: 基差历史回看天数
            std_multiplier: 基差标准差倍数
        """
        self.lookback = lookback or config.BASIS_LOOKBACK
        self.std_multiplier = std_multiplier or config.BASIS_STD_MULTIPLIER
    
    def calculate_basis(self, futures_price: pd.Series, spot_price: pd.Series) -> pd.Series:
        """
        计算基差（期货价格 - 现货价格）
        
        Args:
            futures_price: 期货价格序列
            spot_price: 现货价格序列
            
        Returns:
            基差序列
        """
        return futures_price - spot_price
    
    def calculate_basis_rate(self, futures_price: pd.Series, spot_price: pd.Series) -> pd.Series:
        """
        计算基差率（基差 / 现货价格）
        
        Args:
            futures_price: 期货价格序列
            spot_price: 现货价格序列
            
        Returns:
            基差率序列（百分比）
        """
        basis = self.calculate_basis(futures_price, spot_price)
        return (basis / spot_price) * 100
    
    def analyze_basis(self, futures_df: pd.DataFrame, spot_df: pd.DataFrame) -> pd.DataFrame:
        """
        综合分析基差
        
        Args:
            futures_df: 期货数据
            spot_df: 现货数据
            
        Returns:
            包含基差分析结果的DataFrame
        """
        # 合并数据
        merged_df = pd.merge(
            futures_df[['date', 'close']],
            spot_df[['date', 'close']],
            on='date',
            suffixes=('_futures', '_spot')
        )
        
        # 计算基差和基差率
        merged_df['basis'] = self.calculate_basis(
            merged_df['close_futures'],
            merged_df['close_spot']
        )
        merged_df['basis_rate'] = self.calculate_basis_rate(
            merged_df['close_futures'],
            merged_df['close_spot']
        )
        
        # 计算基差的移动平均
        merged_df['basis_ma'] = merged_df['basis'].rolling(window=self.lookback).mean()
        
        # 计算基差的标准差
        merged_df['basis_std'] = merged_df['basis'].rolling(window=self.lookback).std()
        
        # 计算基差率的移动平均
        merged_df['basis_rate_ma'] = merged_df['basis_rate'].rolling(window=self.lookback).mean()
        
        # 计算基差率的标准差
        merged_df['basis_rate_std'] = merged_df['basis_rate'].rolling(window=self.lookback).std()
        
        # 计算基差的Z-score（标准化分数）
        merged_df['basis_zscore'] = (
            (merged_df['basis'] - merged_df['basis_ma']) / merged_df['basis_std']
        ).fillna(0)
        
        # 计算基差率的Z-score
        merged_df['basis_rate_zscore'] = (
            (merged_df['basis_rate'] - merged_df['basis_rate_ma']) / merged_df['basis_rate_std']
        ).fillna(0)
        
        # 判断基差是否异常（超过阈值）
        merged_df['basis_abnormal'] = (
            (merged_df['basis_rate'].abs() > config.BASIS_THRESHOLD * 100) |
            (merged_df['basis_rate_zscore'].abs() > self.std_multiplier)
        )
        
        # 判断基差方向
        merged_df['basis_direction'] = merged_df['basis'].apply(
            lambda x: 1 if x > 0 else -1 if x < 0 else 0
        )
        
        # 计算基差的动量（变化率）
        merged_df['basis_momentum'] = merged_df['basis_rate'].diff()
        
        # 计算基差的加速度（动量的变化率）
        merged_df['basis_acceleration'] = merged_df['basis_momentum'].diff()
        
        return merged_df
    
    def identify_arbitrage_opportunity(self, basis_df: pd.DataFrame) -> pd.DataFrame:
        """
        识别套利机会
        
        Args:
            basis_df: 基差分析结果DataFrame
            
        Returns:
            包含套利机会标记的DataFrame
        """
        result_df = basis_df.copy()
        
        # 初始化套利信号
        result_df['arbitrage_signal'] = 0  # 0: 无信号, 1: 做多期货做空现货, -1: 做空期货做多现货
        result_df['arbitrage_strength'] = 0.0  # 套利强度
        
        # 当基差为负且绝对值过大时，做多期货做空现货
        condition_long_futures = (
            (result_df['basis'] < 0) &
            (result_df['basis_rate'].abs() > config.BASIS_THRESHOLD * 100) &
            (result_df['basis_rate_zscore'] < -self.std_multiplier)
        )
        result_df.loc[condition_long_futures, 'arbitrage_signal'] = 1
        result_df.loc[condition_long_futures, 'arbitrage_strength'] = (
            result_df.loc[condition_long_futures, 'basis_rate'].abs()
        )
        
        # 当基差为正且绝对值过大时，做空期货做多现货
        condition_short_futures = (
            (result_df['basis'] > 0) &
            (result_df['basis_rate'].abs() > config.BASIS_THRESHOLD * 100) &
            (result_df['basis_rate_zscore'] > self.std_multiplier)
        )
        result_df.loc[condition_short_futures, 'arbitrage_signal'] = -1
        result_df.loc[condition_short_futures, 'arbitrage_strength'] = (
            result_df.loc[condition_short_futures, 'basis_rate'].abs()
        )
        
        return result_df
    
    def get_basis_statistics(self, basis_df: pd.DataFrame) -> dict:
        """
        获取基差统计信息
        
        Args:
            basis_df: 基差分析结果DataFrame
            
        Returns:
            统计信息字典
        """
        stats = {
            'mean_basis': basis_df['basis'].mean(),
            'std_basis': basis_df['basis'].std(),
            'min_basis': basis_df['basis'].min(),
            'max_basis': basis_df['basis'].max(),
            'mean_basis_rate': basis_df['basis_rate'].mean(),
            'std_basis_rate': basis_df['basis_rate'].std(),
            'min_basis_rate': basis_df['basis_rate'].min(),
            'max_basis_rate': basis_df['basis_rate'].max(),
            'arbitrage_opportunities': (basis_df['arbitrage_signal'] != 0).sum(),
            'long_futures_opportunities': (basis_df['arbitrage_signal'] == 1).sum(),
            'short_futures_opportunities': (basis_df['arbitrage_signal'] == -1).sum(),
        }
        
        return stats
