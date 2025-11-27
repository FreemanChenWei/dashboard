"""
回测框架
实现完整的回测引擎，包括交易执行、绩效分析、风险指标计算
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from datetime import datetime
import config


class BacktestEngine:
    """回测引擎"""
    
    def __init__(self, initial_capital: float = None, 
                 commission_rate: float = None,
                 slippage: float = None,
                 margin_rate: float = None):
        """
        初始化回测引擎
        
        Args:
            initial_capital: 初始资金
            commission_rate: 手续费率
            slippage: 滑点
            margin_rate: 保证金率
        """
        self.initial_capital = initial_capital or config.INITIAL_CAPITAL
        self.commission_rate = commission_rate or config.COMMISSION_RATE
        self.slippage = slippage or config.SLIPPAGE
        self.margin_rate = margin_rate or config.MARGIN_RATE
        
        self.capital = self.initial_capital
        self.positions = []  # 持仓记录
        self.trades = []  # 交易记录
        self.equity_curve = []  # 权益曲线
        
    def run_backtest(self, signals_df: pd.DataFrame) -> pd.DataFrame:
        """
        运行回测
        
        Args:
            signals_df: 包含交易信号的DataFrame
            
        Returns:
            回测结果DataFrame
        """
        self.capital = self.initial_capital
        self.positions = []
        self.trades = []
        self.equity_curve = []
        
        current_position = None  # 当前持仓：{'type': 'long_futures_short_spot' or 'short_futures_long_spot', 
                                 #          'entry_date': date, 'entry_price_futures': price, 
                                 #          'entry_price_spot': price, 'quantity': qty}
        
        for i, row in signals_df.iterrows():
            date = row['date']
            signal = row['signal']
            signal_type = row['signal_type']
            
            # 更新权益曲线
            current_equity = self._calculate_current_equity(
                current_position, 
                row['close_futures'], 
                row['close_spot']
            )
            self.equity_curve.append({
                'date': date,
                'equity': current_equity,
                'capital': self.capital,
                'position_value': current_equity - self.capital
            })
            
            # 处理买入信号（开仓）
            if signal == 1 and current_position is None:
                current_position = self._open_position(row, signal_type)
            
            # 处理卖出信号（平仓）
            elif signal == -1 and current_position is not None:
                trade_result = self._close_position(current_position, row)
                self.trades.append(trade_result)
                current_position = None
        
        # 如果回测结束时仍有持仓，强制平仓
        if current_position is not None:
            last_row = signals_df.iloc[-1]
            trade_result = self._close_position(current_position, last_row)
            self.trades.append(trade_result)
        
        # 生成回测报告
        backtest_result = self._generate_backtest_report(signals_df)
        
        return backtest_result
    
    def _open_position(self, row: pd.Series, signal_type: str) -> Dict:
        """
        开仓
        
        Args:
            row: 当前行情数据
            signal_type: 信号类型
            
        Returns:
            持仓信息字典
        """
        futures_price = row['close_futures']
        spot_price = row['close_spot']
        
        # 计算可交易数量（考虑保证金）
        if signal_type == 'long_futures_short_spot':
            # 做多期货需要保证金，做空现货需要全额资金
            futures_margin = self.capital * config.MAX_POSITION * self.margin_rate
            spot_capital = self.capital * config.MAX_POSITION * (1 - self.margin_rate)
            futures_qty = int(futures_margin / (futures_price * self.margin_rate))
            spot_qty = int(spot_capital / spot_price)
            quantity = min(futures_qty, spot_qty)
        else:  # short_futures_long_spot
            # 做空期货需要保证金，做多现货需要全额资金
            futures_margin = self.capital * config.MAX_POSITION * self.margin_rate
            spot_capital = self.capital * config.MAX_POSITION * (1 - self.margin_rate)
            futures_qty = int(futures_margin / (futures_price * self.margin_rate))
            spot_qty = int(spot_capital / spot_price)
            quantity = min(futures_qty, spot_qty)
        
        # 计算手续费
        futures_commission = futures_price * quantity * self.commission_rate
        spot_commission = spot_price * quantity * self.commission_rate
        total_commission = futures_commission + spot_commission
        
        # 计算滑点成本
        futures_slippage = futures_price * quantity * self.slippage
        spot_slippage = spot_price * quantity * self.slippage
        total_slippage = futures_slippage + spot_slippage
        
        # 扣除成本和保证金
        if signal_type == 'long_futures_short_spot':
            # 做多期货：支付保证金和手续费
            # 做空现货：支付全额资金和手续费
            futures_cost = futures_price * quantity * self.margin_rate + futures_commission + futures_slippage
            spot_cost = spot_price * quantity + spot_commission + spot_slippage
            total_cost = futures_cost + spot_cost
        else:
            # 做空期货：支付保证金和手续费
            # 做多现货：支付全额资金和手续费
            futures_cost = futures_price * quantity * self.margin_rate + futures_commission + futures_slippage
            spot_cost = spot_price * quantity + spot_commission + spot_slippage
            total_cost = futures_cost + spot_cost
        
        if total_cost > self.capital:
            return None  # 资金不足，无法开仓
        
        self.capital -= total_cost
        
        position = {
            'type': signal_type,
            'entry_date': row['date'],
            'entry_price_futures': futures_price * (1 + self.slippage if signal_type == 'long_futures_short_spot' else 1 - self.slippage),
            'entry_price_spot': spot_price * (1 - self.slippage if signal_type == 'long_futures_short_spot' else 1 + self.slippage),
            'quantity': quantity,
            'entry_basis_rate': row['basis_rate'],
            'commission': total_commission,
            'slippage': total_slippage
        }
        
        self.positions.append(position)
        return position
    
    def _close_position(self, position: Dict, row: pd.Series) -> Dict:
        """
        平仓
        
        Args:
            position: 持仓信息
            row: 当前行情数据
            
        Returns:
            交易结果字典
        """
        exit_price_futures = row['close_futures']
        exit_price_spot = row['close_spot']
        
        # 计算平仓价格（考虑滑点）
        if position['type'] == 'long_futures_short_spot':
            exit_price_futures_adj = exit_price_futures * (1 - self.slippage)
            exit_price_spot_adj = exit_price_spot * (1 + self.slippage)
        else:
            exit_price_futures_adj = exit_price_futures * (1 + self.slippage)
            exit_price_spot_adj = exit_price_spot * (1 - self.slippage)
        
        # 计算盈亏
        if position['type'] == 'long_futures_short_spot':
            # 做多期货做空现货：期货盈利 = (exit - entry) * qty, 现货亏损 = (exit - entry) * qty
            futures_pnl = (exit_price_futures_adj - position['entry_price_futures']) * position['quantity']
            spot_pnl = (position['entry_price_spot'] - exit_price_spot_adj) * position['quantity']
        else:
            # 做空期货做多现货：期货盈利 = (entry - exit) * qty, 现货盈利 = (exit - entry) * qty
            futures_pnl = (position['entry_price_futures'] - exit_price_futures_adj) * position['quantity']
            spot_pnl = (exit_price_spot_adj - position['entry_price_spot']) * position['quantity']
        
        total_pnl = futures_pnl + spot_pnl
        
        # 计算手续费
        futures_commission = exit_price_futures * position['quantity'] * self.commission_rate
        spot_commission = exit_price_spot * position['quantity'] * self.commission_rate
        total_commission = futures_commission + spot_commission
        
        # 计算滑点成本
        futures_slippage = exit_price_futures * position['quantity'] * self.slippage
        spot_slippage = exit_price_spot * position['quantity'] * self.slippage
        total_slippage = futures_slippage + spot_slippage
        
        # 计算净盈亏
        net_pnl = total_pnl - total_commission - total_slippage
        
        # 返还保证金和资金
        if position['type'] == 'long_futures_short_spot':
            futures_margin = position['entry_price_futures'] * position['quantity'] * self.margin_rate
            spot_capital = position['entry_price_spot'] * position['quantity']
            returned_capital = futures_margin + spot_capital + net_pnl
        else:
            futures_margin = position['entry_price_futures'] * position['quantity'] * self.margin_rate
            spot_capital = position['entry_price_spot'] * position['quantity']
            returned_capital = futures_margin + spot_capital + net_pnl
        
        self.capital += returned_capital
        
        # 记录交易
        trade_result = {
            'entry_date': position['entry_date'],
            'exit_date': row['date'],
            'type': position['type'],
            'quantity': position['quantity'],
            'entry_price_futures': position['entry_price_futures'],
            'entry_price_spot': position['entry_price_spot'],
            'exit_price_futures': exit_price_futures_adj,
            'exit_price_spot': exit_price_spot_adj,
            'futures_pnl': futures_pnl,
            'spot_pnl': spot_pnl,
            'total_pnl': total_pnl,
            'commission': total_commission + position['commission'],
            'slippage': total_slippage + position['slippage'],
            'net_pnl': net_pnl,
            'return_rate': net_pnl / (position['entry_price_futures'] * position['quantity'] * self.margin_rate + 
                                     position['entry_price_spot'] * position['quantity']) * 100,
            'holding_days': (row['date'] - position['entry_date']).days
        }
        
        return trade_result
    
    def _calculate_current_equity(self, position: Dict, 
                                  current_futures_price: float,
                                  current_spot_price: float) -> float:
        """
        计算当前权益
        
        Args:
            position: 当前持仓
            current_futures_price: 当前期货价格
            current_spot_price: 当前现货价格
            
        Returns:
            当前权益
        """
        if position is None:
            return self.capital
        
        # 计算持仓盈亏
        if position['type'] == 'long_futures_short_spot':
            futures_pnl = (current_futures_price - position['entry_price_futures']) * position['quantity']
            spot_pnl = (position['entry_price_spot'] - current_spot_price) * position['quantity']
        else:
            futures_pnl = (position['entry_price_futures'] - current_futures_price) * position['quantity']
            spot_pnl = (current_spot_price - position['entry_price_spot']) * position['quantity']
        
        total_pnl = futures_pnl + spot_pnl
        
        # 计算持仓市值
        if position['type'] == 'long_futures_short_spot':
            futures_margin = position['entry_price_futures'] * position['quantity'] * self.margin_rate
            spot_value = position['entry_price_spot'] * position['quantity']
            position_value = futures_margin + spot_value + total_pnl
        else:
            futures_margin = position['entry_price_futures'] * position['quantity'] * self.margin_rate
            spot_value = position['entry_price_spot'] * position['quantity']
            position_value = futures_margin + spot_value + total_pnl
        
        return self.capital + position_value
    
    def _generate_backtest_report(self, signals_df: pd.DataFrame) -> pd.DataFrame:
        """
        生成回测报告
        
        Args:
            signals_df: 信号DataFrame
            
        Returns:
            回测报告DataFrame
        """
        # 创建权益曲线DataFrame
        equity_df = pd.DataFrame(self.equity_curve)
        
        # 创建交易记录DataFrame
        trades_df = pd.DataFrame(self.trades)
        
        # 计算绩效指标
        if len(equity_df) > 0:
            equity_df['returns'] = equity_df['equity'].pct_change()
            equity_df['cumulative_returns'] = (1 + equity_df['returns']).cumprod() - 1
            
            total_return = (equity_df['equity'].iloc[-1] - self.initial_capital) / self.initial_capital * 100
            annual_return = total_return / ((equity_df['date'].iloc[-1] - equity_df['date'].iloc[0]).days / 365.25)
            
            # 计算夏普比率
            if equity_df['returns'].std() > 0:
                sharpe_ratio = (equity_df['returns'].mean() / equity_df['returns'].std()) * np.sqrt(252)
            else:
                sharpe_ratio = 0
            
            # 计算最大回撤
            equity_df['peak'] = equity_df['equity'].cummax()
            equity_df['drawdown'] = (equity_df['equity'] - equity_df['peak']) / equity_df['peak'] * 100
            max_drawdown = equity_df['drawdown'].min()
            
            # 计算胜率
            if len(trades_df) > 0:
                winning_trades = len(trades_df[trades_df['net_pnl'] > 0])
                win_rate = winning_trades / len(trades_df) * 100
                avg_win = trades_df[trades_df['net_pnl'] > 0]['net_pnl'].mean() if winning_trades > 0 else 0
                avg_loss = trades_df[trades_df['net_pnl'] < 0]['net_pnl'].mean() if len(trades_df) - winning_trades > 0 else 0
                profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else 0
            else:
                win_rate = 0
                avg_win = 0
                avg_loss = 0
                profit_factor = 0
        else:
            total_return = 0
            annual_return = 0
            sharpe_ratio = 0
            max_drawdown = 0
            win_rate = 0
            avg_win = 0
            avg_loss = 0
            profit_factor = 0
        
        # 生成报告
        report = {
            'equity_curve': equity_df,
            'trades': trades_df,
            'metrics': {
                'initial_capital': self.initial_capital,
                'final_capital': equity_df['equity'].iloc[-1] if len(equity_df) > 0 else self.initial_capital,
                'total_return': total_return,
                'annual_return': annual_return,
                'sharpe_ratio': sharpe_ratio,
                'max_drawdown': max_drawdown,
                'total_trades': len(trades_df),
                'winning_trades': len(trades_df[trades_df['net_pnl'] > 0]) if len(trades_df) > 0 else 0,
                'losing_trades': len(trades_df[trades_df['net_pnl'] < 0]) if len(trades_df) > 0 else 0,
                'win_rate': win_rate,
                'avg_win': avg_win,
                'avg_loss': avg_loss,
                'profit_factor': profit_factor,
                'total_commission': trades_df['commission'].sum() if len(trades_df) > 0 else 0,
                'total_slippage': trades_df['slippage'].sum() if len(trades_df) > 0 else 0,
            }
        }
        
        return report
    
    def print_report(self, report: Dict):
        """
        打印回测报告
        
        Args:
            report: 回测报告字典
        """
        metrics = report['metrics']
        trades_df = report['trades']
        
        print("=" * 60)
        print("回测报告")
        print("=" * 60)
        print(f"初始资金: {metrics['initial_capital']:,.2f}")
        print(f"最终资金: {metrics['final_capital']:,.2f}")
        print(f"总收益率: {metrics['total_return']:.2f}%")
        print(f"年化收益率: {metrics['annual_return']:.2f}%")
        print(f"夏普比率: {metrics['sharpe_ratio']:.2f}")
        print(f"最大回撤: {metrics['max_drawdown']:.2f}%")
        print(f"总交易次数: {metrics['total_trades']}")
        print(f"盈利交易: {metrics['winning_trades']}")
        print(f"亏损交易: {metrics['losing_trades']}")
        print(f"胜率: {metrics['win_rate']:.2f}%")
        print(f"平均盈利: {metrics['avg_win']:,.2f}")
        print(f"平均亏损: {metrics['avg_loss']:,.2f}")
        print(f"盈亏比: {metrics['profit_factor']:.2f}")
        print(f"总手续费: {metrics['total_commission']:,.2f}")
        print(f"总滑点成本: {metrics['total_slippage']:,.2f}")
        print("=" * 60)
        
        if len(trades_df) > 0:
            print("\n交易明细（前10笔）:")
            print(trades_df.head(10).to_string())
