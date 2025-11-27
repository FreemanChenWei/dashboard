"""
交易信号生成模块
基于基差分析结果生成具体的买卖点信号
"""

import pandas as pd
import numpy as np
from typing import Dict, List
import config


class SignalGenerator:
    """交易信号生成器"""
    
    def __init__(self):
        """初始化信号生成器"""
        self.signals = []
    
    def generate_signals(self, basis_df: pd.DataFrame, 
                        futures_df: pd.DataFrame, 
                        spot_df: pd.DataFrame) -> pd.DataFrame:
        """
        生成交易信号
        
        Args:
            basis_df: 基差分析结果
            futures_df: 期货数据
            spot_df: 现货数据
            
        Returns:
            包含交易信号的DataFrame
        """
        # 合并所有数据
        merged_df = pd.merge(
            basis_df,
            futures_df[['date', 'open', 'high', 'low', 'close', 'volume']],
            on='date',
            suffixes=('', '_futures')
        )
        merged_df = pd.merge(
            merged_df,
            spot_df[['date', 'open', 'high', 'low', 'close', 'volume']],
            on='date',
            suffixes=('', '_spot')
        )
        
        # 初始化信号列
        merged_df['signal'] = 0  # 0: 无信号, 1: 买入, -1: 卖出
        merged_df['signal_type'] = ''  # 'long_futures_short_spot' or 'short_futures_long_spot'
        merged_df['entry_price_futures'] = np.nan
        merged_df['entry_price_spot'] = np.nan
        merged_df['exit_price_futures'] = np.nan
        merged_df['exit_price_spot'] = np.nan
        merged_df['position'] = 0  # 当前持仓：1: 做多期货做空现货, -1: 做空期货做多现货, 0: 无持仓
        
        # 生成信号
        position = 0
        entry_date = None
        entry_basis_rate = None
        
        for i in range(len(merged_df)):
            current_signal = merged_df.iloc[i]['arbitrage_signal']
            current_basis_rate = merged_df.iloc[i]['basis_rate']
            
            # 无持仓时的开仓逻辑
            if position == 0:
                if current_signal == 1:  # 做多期货做空现货
                    merged_df.iloc[i, merged_df.columns.get_loc('signal')] = 1
                    merged_df.iloc[i, merged_df.columns.get_loc('signal_type')] = 'long_futures_short_spot'
                    merged_df.iloc[i, merged_df.columns.get_loc('entry_price_futures')] = merged_df.iloc[i]['close_futures']
                    merged_df.iloc[i, merged_df.columns.get_loc('entry_price_spot')] = merged_df.iloc[i]['close_spot']
                    merged_df.iloc[i, merged_df.columns.get_loc('position')] = 1
                    position = 1
                    entry_date = merged_df.iloc[i]['date']
                    entry_basis_rate = current_basis_rate
                    
                elif current_signal == -1:  # 做空期货做多现货
                    merged_df.iloc[i, merged_df.columns.get_loc('signal')] = 1
                    merged_df.iloc[i, merged_df.columns.get_loc('signal_type')] = 'short_futures_long_spot'
                    merged_df.iloc[i, merged_df.columns.get_loc('entry_price_futures')] = merged_df.iloc[i]['close_futures']
                    merged_df.iloc[i, merged_df.columns.get_loc('entry_price_spot')] = merged_df.iloc[i]['close_spot']
                    merged_df.iloc[i, merged_df.columns.get_loc('position')] = -1
                    position = -1
                    entry_date = merged_df.iloc[i]['date']
                    entry_basis_rate = current_basis_rate
            
            # 有持仓时的平仓逻辑
            else:
                # 平仓条件1：基差回归到正常范围
                basis_normalized = abs(current_basis_rate) < config.BASIS_THRESHOLD * 100
                
                # 平仓条件2：基差Z-score回归到正常范围
                basis_zscore_normalized = abs(merged_df.iloc[i]['basis_rate_zscore']) < config.BASIS_STD_MULTIPLIER
                
                # 平仓条件3：基差方向反转
                basis_reversed = (
                    (position == 1 and current_basis_rate > 0) or
                    (position == -1 and current_basis_rate < 0)
                )
                
                # 平仓条件4：达到止盈或止损
                if entry_basis_rate is not None:
                    basis_change = abs(current_basis_rate - entry_basis_rate)
                    take_profit = basis_change >= config.TAKE_PROFIT * 100
                    stop_loss = basis_change >= config.STOP_LOSS * 100 and (
                        (position == 1 and current_basis_rate > entry_basis_rate) or
                        (position == -1 and current_basis_rate < entry_basis_rate)
                    )
                else:
                    take_profit = False
                    stop_loss = False
                
                # 执行平仓
                if basis_normalized or basis_zscore_normalized or basis_reversed or take_profit or stop_loss:
                    merged_df.iloc[i, merged_df.columns.get_loc('signal')] = -1
                    merged_df.iloc[i, merged_df.columns.get_loc('exit_price_futures')] = merged_df.iloc[i]['close_futures']
                    merged_df.iloc[i, merged_df.columns.get_loc('exit_price_spot')] = merged_df.iloc[i]['close_spot']
                    merged_df.iloc[i, merged_df.columns.get_loc('position')] = 0
                    position = 0
                    entry_date = None
                    entry_basis_rate = None
                else:
                    # 保持持仓
                    merged_df.iloc[i, merged_df.columns.get_loc('position')] = position
        
        return merged_df
    
    def filter_signals(self, signals_df: pd.DataFrame, 
                      min_strength: float = None,
                      max_signals_per_day: int = 1) -> pd.DataFrame:
        """
        过滤交易信号
        
        Args:
            signals_df: 信号DataFrame
            min_strength: 最小套利强度阈值
            max_signals_per_day: 每天最大信号数量
            
        Returns:
            过滤后的信号DataFrame
        """
        filtered_df = signals_df.copy()
        
        # 按强度过滤
        if min_strength is not None:
            filtered_df = filtered_df[
                (filtered_df['signal'] == 0) |
                (filtered_df['arbitrage_strength'] >= min_strength)
            ]
        
        # 限制每天的信号数量
        if max_signals_per_day > 0:
            signal_dates = filtered_df[filtered_df['signal'] != 0]['date'].unique()
            for date in signal_dates:
                date_signals = filtered_df[
                    (filtered_df['date'] == date) & 
                    (filtered_df['signal'] != 0)
                ]
                if len(date_signals) > max_signals_per_day:
                    # 保留强度最大的信号
                    date_signals = date_signals.nlargest(max_signals_per_day, 'arbitrage_strength')
                    filtered_df.loc[
                        (filtered_df['date'] == date) & 
                        (filtered_df['signal'] != 0) &
                        (~filtered_df.index.isin(date_signals.index)),
                        'signal'
                    ] = 0
        
        return filtered_df
    
    def get_signal_summary(self, signals_df: pd.DataFrame) -> Dict:
        """
        获取信号摘要
        
        Args:
            signals_df: 信号DataFrame
            
        Returns:
            信号摘要字典
        """
        buy_signals = signals_df[signals_df['signal'] == 1]
        sell_signals = signals_df[signals_df['signal'] == -1]
        
        summary = {
            'total_buy_signals': len(buy_signals),
            'total_sell_signals': len(sell_signals),
            'long_futures_short_spot': len(buy_signals[buy_signals['signal_type'] == 'long_futures_short_spot']),
            'short_futures_long_spot': len(buy_signals[buy_signals['signal_type'] == 'short_futures_long_spot']),
            'avg_arbitrage_strength_buy': buy_signals['arbitrage_strength'].mean() if len(buy_signals) > 0 else 0,
            'avg_arbitrage_strength_sell': sell_signals['arbitrage_strength'].mean() if len(sell_signals) > 0 else 0,
        }
        
        return summary
