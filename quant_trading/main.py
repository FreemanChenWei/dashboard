"""
主程序入口
运行完整的量化交易流程：数据加载 -> 基差分析 -> 信号生成 -> 回测
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.data_loader import DataLoader
from src.basis_analyzer import BasisAnalyzer
from src.signal_generator import SignalGenerator
from src.backtest import BacktestEngine
from src.visualizer import Visualizer
import src.config as config


def main():
    """主函数"""
    print("=" * 60)
    print("A股中证1000股指期货基差套利量化交易系统")
    print("=" * 60)
    
    # 1. 加载数据
    print("\n[1/5] 加载数据...")
    data_loader = DataLoader()
    
    # 检查数据文件是否存在，如果不存在则创建示例数据
    futures_file = Path(config.FUTURES_DATA_DIR) / f"{config.FUTURES_CODE}.csv"
    spot_file = Path(config.SPOT_DATA_DIR) / f"{config.SPOT_CODE}.csv"
    
    if not futures_file.exists() or not spot_file.exists():
        print("数据文件不存在，正在生成示例数据...")
        # 创建数据目录
        Path(config.FUTURES_DATA_DIR).mkdir(parents=True, exist_ok=True)
        Path(config.SPOT_DATA_DIR).mkdir(parents=True, exist_ok=True)
        
        # 生成示例数据
        futures_df, spot_df = data_loader.create_sample_data(
            start_date=config.START_DATE,
            end_date=config.END_DATE
        )
        
        # 保存数据
        futures_df.to_csv(futures_file, index=False)
        spot_df.to_csv(spot_file, index=False)
        print(f"示例数据已保存到: {futures_file} 和 {spot_file}")
    else:
        # 加载实际数据
        futures_df = data_loader.load_futures_data()
        spot_df = data_loader.load_spot_data()
        print(f"已加载期货数据: {len(futures_df)} 条记录")
        print(f"已加载现货数据: {len(spot_df)} 条记录")
    
    # 对齐数据
    futures_df, spot_df = data_loader.load_aligned_data()
    print(f"对齐后数据: {len(futures_df)} 条记录")
    
    # 2. 基差分析
    print("\n[2/5] 进行基差分析...")
    basis_analyzer = BasisAnalyzer()
    basis_df = basis_analyzer.analyze_basis(futures_df, spot_df)
    basis_df = basis_analyzer.identify_arbitrage_opportunity(basis_df)
    
    # 显示基差统计
    basis_stats = basis_analyzer.get_basis_statistics(basis_df)
    print(f"平均基差: {basis_stats['mean_basis']:.2f}")
    print(f"平均基差率: {basis_stats['mean_basis_rate']:.2f}%")
    print(f"套利机会总数: {basis_stats['arbitrage_opportunities']}")
    print(f"  做多期货做空现货: {basis_stats['long_futures_opportunities']}")
    print(f"  做空期货做多现货: {basis_stats['short_futures_opportunities']}")
    
    # 3. 生成交易信号
    print("\n[3/5] 生成交易信号...")
    signal_generator = SignalGenerator()
    signals_df = signal_generator.generate_signals(basis_df, futures_df, spot_df)
    
    # 过滤信号
    signals_df = signal_generator.filter_signals(signals_df)
    
    # 显示信号摘要
    signal_summary = signal_generator.get_signal_summary(signals_df)
    print(f"买入信号: {signal_summary['total_buy_signals']}")
    print(f"卖出信号: {signal_summary['total_sell_signals']}")
    print(f"平均套利强度（买入）: {signal_summary['avg_arbitrage_strength_buy']:.2f}%")
    
    # 4. 运行回测
    print("\n[4/5] 运行回测...")
    backtest_engine = BacktestEngine()
    backtest_report = backtest_engine.run_backtest(signals_df)
    
    # 5. 显示回测结果
    print("\n[5/5] 回测结果:")
    backtest_engine.print_report(backtest_report)
    
    # 6. 保存结果和生成图表
    print("\n保存结果...")
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    
    # 保存权益曲线
    equity_curve = backtest_report['equity_curve']
    equity_curve.to_csv(output_dir / "equity_curve.csv", index=False)
    print(f"权益曲线已保存到: {output_dir / 'equity_curve.csv'}")
    
    # 保存交易记录
    trades = backtest_report['trades']
    if len(trades) > 0:
        trades_df = pd.DataFrame(trades)
        trades_df.to_csv(output_dir / "trades.csv", index=False)
        print(f"交易记录已保存到: {output_dir / 'trades.csv'}")
    
    # 保存信号
    signals_df.to_csv(output_dir / "signals.csv", index=False)
    print(f"交易信号已保存到: {output_dir / 'signals.csv'}")
    
    # 保存基差分析结果
    basis_df.to_csv(output_dir / "basis_analysis.csv", index=False)
    print(f"基差分析结果已保存到: {output_dir / 'basis_analysis.csv'}")
    
    # 7. 生成可视化图表
    print("\n生成可视化图表...")
    visualizer = Visualizer(output_dir=str(output_dir))
    visualizer.plot_all(backtest_report, basis_df)
    
    print("\n程序执行完成！")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n程序执行出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
