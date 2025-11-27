"""
配置模块
定义系统运行所需的各种参数
"""

# 数据路径配置
DATA_DIR = "data"
FUTURES_DATA_DIR = f"{DATA_DIR}/futures"
SPOT_DATA_DIR = f"{DATA_DIR}/spot"

# 合约配置
FUTURES_CODE = "IM"  # 中证1000股指期货代码
SPOT_CODE = "000852"  # 中证1000指数代码

# 基差套利参数
BASIS_THRESHOLD = 0.02  # 基差率阈值（2%），超过此值触发套利信号
BASIS_LOOKBACK = 20  # 基差历史回看天数，用于计算基差均值
BASIS_STD_MULTIPLIER = 2.0  # 基差标准差倍数，用于判断异常基差

# 交易参数
INITIAL_CAPITAL = 1000000  # 初始资金（100万）
COMMISSION_RATE = 0.0003  # 手续费率（0.03%）
SLIPPAGE = 0.0001  # 滑点（0.01%）
MARGIN_RATE = 0.12  # 期货保证金率（12%）

# 风险控制参数
MAX_POSITION = 0.8  # 最大仓位比例（80%）
STOP_LOSS = 0.05  # 止损比例（5%）
TAKE_PROFIT = 0.10  # 止盈比例（10%）

# 回测参数
START_DATE = "2020-01-01"  # 回测开始日期
END_DATE = "2023-12-31"  # 回测结束日期

# 数据列名映射
FUTURES_COLUMNS = {
    'date': 'date',
    'open': 'open',
    'high': 'high',
    'low': 'low',
    'close': 'close',
    'volume': 'volume',
    'open_interest': 'open_interest'
}

SPOT_COLUMNS = {
    'date': 'date',
    'open': 'open',
    'high': 'high',
    'low': 'low',
    'close': 'close',
    'volume': 'volume'
}
