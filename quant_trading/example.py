"""
使用示例
演示如何使用各个模块进行量化交易分析
"""

import pandas as pd
from src.data_loader import DataLoader
from src.basis_analyzer import BasisAnalyzer
from src.signal_generator import SignalGenerator
from src.backtest import BacktestEngine
from src.visualizer import Visualizer
import src.config as config


def example_basis_analysis():
    """示例：基差分析"""
    print("=" * 60)
    print("示例：基差分析")
    print("=" * 60)
    
    # 加载数据
    data_loader = DataLoader()
    futures_df, spot_df = data_loader.create_sample_data()
    
    # 基差分析
    basis_analyzer = BasisAnalyzer()
    basis_df = basis_analyzer.analyze_basis(futures_df, spot_df)
    basis_df = basis_analyzer.identify_arbitrage_opportunity(basis_df)
    
    # 显示统计信息
    stats = basis_analyzer.get_basis_statistics(basis_df)
    print(f"平均基差率: {stats['mean_basis_rate']:.2f}%")
    print(f"套利机会: {stats['arbitrage_opportunities']}")
    
    return basis_df


def example_signal_generation():
    """示例：信号生成"""
    print("\n" + "=" * 60)
    print("示例：信号生成")
    print("=" * 60)
    
    # 加载数据
    data_loader = DataLoader()
    futures_df, spot_df = data_loader.create_sample_data()
    
    # 基差分析
    basis_analyzer = BasisAnalyzer()
    basis_df = basis_analyzer.analyze_basis(futures_df, spot_df)
    basis_df = basis_analyzer.identify_arbitrage_opportunity(basis_df)
    
    # 生成信号
    signal_generator = SignalGenerator()
    signals_df = signal_generator.generate_signals(basis_df, futures_df, spot_df)
    
    # 显示信号摘要
    summary = signal_generator.get_signal_summary(signals_df)
    print(f"买入信号: {summary['total_buy_signals']}")
    print(f"卖出信号: {summary['total_sell_signals']}")
    
    return signals_df


def example_backtest():
    """示例：回测"""
    print("\n" + "=" * 60)
    print("示例：回测")
    print("=" * 60)
    
    # 加载数据
    data_loader = DataLoader()
    futures_df, spot_df = data_loader.create_sample_data()
    
    # 基差分析
    basis_analyzer = BasisAnalyzer()
    basis_df = basis_analyzer.analyze_basis(futures_df, spot_df)
    basis_df = basis_analyzer.identify_arbitrage_opportunity(basis_df)
    
    # 生成信号
    signal_generator = SignalGenerator()
    signals_df = signal_generator.generate_signals(basis_df, futures_df, spot_df)
    
    # 运行回测
    backtest_engine = BacktestEngine()
    backtest_report = backtest_engine.run_backtest(signals_df)
    
    # 显示结果
    backtest_engine.print_report(backtest_report)
    
    return backtest_report


if __name__ == "__main__":
    # 运行示例
    basis_df = example_basis_analysis()
    signals_df = example_signal_generation()
    backtest_report = example_backtest()
    
    print("\n所有示例运行完成！")
