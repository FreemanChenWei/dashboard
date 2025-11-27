"""
可视化模块
用于绘制回测结果图表，包括权益曲线、回撤曲线、交易分布等
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict
import config

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 设置图表样式
sns.set_style("whitegrid")
plt.style.use('seaborn-v0_8')


class Visualizer:
    """可视化器"""
    
    def __init__(self, output_dir: str = "output"):
        """
        初始化可视化器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    def plot_equity_curve(self, equity_df: pd.DataFrame, save_path: str = None):
        """
        绘制权益曲线
        
        Args:
            equity_df: 权益曲线DataFrame
            save_path: 保存路径
        """
        fig, axes = plt.subplots(2, 1, figsize=(12, 10), sharex=True)
        
        # 权益曲线
        axes[0].plot(equity_df['date'], equity_df['equity'], linewidth=2, label='权益曲线', color='#2E86AB')
        axes[0].axhline(y=equity_df['equity'].iloc[0], color='gray', linestyle='--', alpha=0.5, label='初始资金')
        axes[0].set_ylabel('权益 (元)', fontsize=12)
        axes[0].set_title('权益曲线', fontsize=14, fontweight='bold')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)
        
        # 收益率曲线
        if 'cumulative_returns' in equity_df.columns:
            axes[1].plot(equity_df['date'], equity_df['cumulative_returns'] * 100, 
                        linewidth=2, label='累计收益率', color='#A23B72')
            axes[1].axhline(y=0, color='gray', linestyle='--', alpha=0.5)
            axes[1].set_ylabel('累计收益率 (%)', fontsize=12)
            axes[1].set_xlabel('日期', fontsize=12)
            axes[1].set_title('累计收益率曲线', fontsize=14, fontweight='bold')
            axes[1].legend()
            axes[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"权益曲线图已保存到: {save_path}")
        else:
            plt.savefig(self.output_dir / "equity_curve.png", dpi=300, bbox_inches='tight')
            print(f"权益曲线图已保存到: {self.output_dir / 'equity_curve.png'}")
        
        plt.close()
    
    def plot_drawdown(self, equity_df: pd.DataFrame, save_path: str = None):
        """
        绘制回撤曲线
        
        Args:
            equity_df: 权益曲线DataFrame
            save_path: 保存路径
        """
        if 'drawdown' not in equity_df.columns:
            equity_df['peak'] = equity_df['equity'].cummax()
            equity_df['drawdown'] = (equity_df['equity'] - equity_df['peak']) / equity_df['peak'] * 100
        
        fig, ax = plt.subplots(figsize=(12, 6))
        
        ax.fill_between(equity_df['date'], equity_df['drawdown'], 0, 
                       alpha=0.3, color='red', label='回撤')
        ax.plot(equity_df['date'], equity_df['drawdown'], linewidth=1.5, color='darkred')
        ax.set_ylabel('回撤 (%)', fontsize=12)
        ax.set_xlabel('日期', fontsize=12)
        ax.set_title('回撤曲线', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        else:
            plt.savefig(self.output_dir / "drawdown.png", dpi=300, bbox_inches='tight')
        
        plt.close()
    
    def plot_basis_analysis(self, basis_df: pd.DataFrame, save_path: str = None):
        """
        绘制基差分析图
        
        Args:
            basis_df: 基差分析DataFrame
            save_path: 保存路径
        """
        fig, axes = plt.subplots(3, 1, figsize=(12, 12), sharex=True)
        
        # 基差率
        axes[0].plot(basis_df['date'], basis_df['basis_rate'], linewidth=1, 
                    color='#2E86AB', alpha=0.7, label='基差率')
        if 'basis_rate_ma' in basis_df.columns:
            axes[0].plot(basis_df['date'], basis_df['basis_rate_ma'], 
                        linewidth=1.5, color='orange', label='基差率均线')
        axes[0].axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        axes[0].axhline(y=config.BASIS_THRESHOLD * 100, color='red', linestyle='--', alpha=0.5, label='阈值')
        axes[0].axhline(y=-config.BASIS_THRESHOLD * 100, color='red', linestyle='--', alpha=0.5)
        axes[0].set_ylabel('基差率 (%)', fontsize=12)
        axes[0].set_title('基差率走势', fontsize=14, fontweight='bold')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)
        
        # 基差Z-score
        if 'basis_rate_zscore' in basis_df.columns:
            axes[1].plot(basis_df['date'], basis_df['basis_rate_zscore'], 
                        linewidth=1, color='#A23B72', alpha=0.7, label='基差Z-score')
            axes[1].axhline(y=0, color='gray', linestyle='--', alpha=0.5)
            axes[1].axhline(y=config.BASIS_STD_MULTIPLIER, color='red', linestyle='--', alpha=0.5, label='阈值')
            axes[1].axhline(y=-config.BASIS_STD_MULTIPLIER, color='red', linestyle='--', alpha=0.5)
            axes[1].set_ylabel('Z-score', fontsize=12)
            axes[1].set_title('基差Z-score走势', fontsize=14, fontweight='bold')
            axes[1].legend()
            axes[1].grid(True, alpha=0.3)
        
        # 套利信号
        if 'arbitrage_signal' in basis_df.columns:
            buy_signals = basis_df[basis_df['arbitrage_signal'] == 1]
            sell_signals = basis_df[basis_df['arbitrage_signal'] == -1]
            
            axes[2].scatter(buy_signals['date'], buy_signals['basis_rate'], 
                          color='green', marker='^', s=100, label='买入信号', zorder=5)
            axes[2].scatter(sell_signals['date'], sell_signals['basis_rate'], 
                          color='red', marker='v', s=100, label='卖出信号', zorder=5)
            axes[2].plot(basis_df['date'], basis_df['basis_rate'], 
                        linewidth=1, color='gray', alpha=0.3, label='基差率')
            axes[2].axhline(y=0, color='gray', linestyle='--', alpha=0.5)
            axes[2].set_ylabel('基差率 (%)', fontsize=12)
            axes[2].set_xlabel('日期', fontsize=12)
            axes[2].set_title('套利信号分布', fontsize=14, fontweight='bold')
            axes[2].legend()
            axes[2].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        else:
            plt.savefig(self.output_dir / "basis_analysis.png", dpi=300, bbox_inches='tight')
        
        plt.close()
    
    def plot_trades_distribution(self, trades_df: pd.DataFrame, save_path: str = None):
        """
        绘制交易分布图
        
        Args:
            trades_df: 交易记录DataFrame
            save_path: 保存路径
        """
        if len(trades_df) == 0:
            print("没有交易记录，跳过交易分布图")
            return
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        # 盈亏分布
        axes[0, 0].hist(trades_df['net_pnl'], bins=30, color='steelblue', alpha=0.7, edgecolor='black')
        axes[0, 0].axvline(x=0, color='red', linestyle='--', linewidth=2)
        axes[0, 0].set_xlabel('盈亏 (元)', fontsize=12)
        axes[0, 0].set_ylabel('频数', fontsize=12)
        axes[0, 0].set_title('盈亏分布', fontsize=14, fontweight='bold')
        axes[0, 0].grid(True, alpha=0.3)
        
        # 收益率分布
        if 'return_rate' in trades_df.columns:
            axes[0, 1].hist(trades_df['return_rate'], bins=30, color='coral', alpha=0.7, edgecolor='black')
            axes[0, 1].axvline(x=0, color='red', linestyle='--', linewidth=2)
            axes[0, 1].set_xlabel('收益率 (%)', fontsize=12)
            axes[0, 1].set_ylabel('频数', fontsize=12)
            axes[0, 1].set_title('收益率分布', fontsize=14, fontweight='bold')
            axes[0, 1].grid(True, alpha=0.3)
        
        # 持仓天数分布
        if 'holding_days' in trades_df.columns:
            axes[1, 0].hist(trades_df['holding_days'], bins=20, color='mediumseagreen', alpha=0.7, edgecolor='black')
            axes[1, 0].set_xlabel('持仓天数', fontsize=12)
            axes[1, 0].set_ylabel('频数', fontsize=12)
            axes[1, 0].set_title('持仓天数分布', fontsize=14, fontweight='bold')
            axes[1, 0].grid(True, alpha=0.3)
        
        # 累计盈亏曲线
        trades_df_sorted = trades_df.sort_values('exit_date')
        cumulative_pnl = trades_df_sorted['net_pnl'].cumsum()
        axes[1, 1].plot(range(len(cumulative_pnl)), cumulative_pnl, 
                       linewidth=2, color='purple', marker='o', markersize=3)
        axes[1, 1].axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        axes[1, 1].set_xlabel('交易序号', fontsize=12)
        axes[1, 1].set_ylabel('累计盈亏 (元)', fontsize=12)
        axes[1, 1].set_title('累计盈亏曲线', fontsize=14, fontweight='bold')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        else:
            plt.savefig(self.output_dir / "trades_distribution.png", dpi=300, bbox_inches='tight')
        
        plt.close()
    
    def plot_all(self, backtest_report: Dict, basis_df: pd.DataFrame = None):
        """
        绘制所有图表
        
        Args:
            backtest_report: 回测报告字典
            basis_df: 基差分析DataFrame（可选）
        """
        equity_df = backtest_report['equity_curve']
        trades_df = pd.DataFrame(backtest_report['trades'])
        
        print("\n生成可视化图表...")
        
        # 绘制权益曲线
        self.plot_equity_curve(equity_df)
        
        # 绘制回撤曲线
        self.plot_drawdown(equity_df)
        
        # 绘制基差分析
        if basis_df is not None:
            self.plot_basis_analysis(basis_df)
        
        # 绘制交易分布
        if len(trades_df) > 0:
            self.plot_trades_distribution(trades_df)
        
        print(f"所有图表已保存到: {self.output_dir}")
