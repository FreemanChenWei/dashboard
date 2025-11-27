# 快速开始指南

## 5分钟快速上手

### 步骤1：安装依赖

```bash
cd quant_trading
pip install -r requirements.txt
```

### 步骤2：运行程序（使用示例数据）

```bash
python main.py
```

程序会自动生成示例数据并运行完整的分析流程。

### 步骤3：查看结果

程序运行完成后，查看 `output/` 目录：
- `equity_curve.csv` - 权益曲线数据
- `trades.csv` - 交易记录
- `*.png` - 各种可视化图表

## 使用自己的数据

### 准备数据文件

1. 期货数据：`data/futures/IM.csv`
   ```csv
   date,open,high,low,close,volume,open_interest
   2020-01-02,5000,5050,4980,5020,1000000,50000
   ...
   ```

2. 现货数据：`data/spot/000852.csv`
   ```csv
   date,open,high,low,close,volume
   2020-01-02,5000,5050,4980,5020,2000000
   ...
   ```

### 修改配置

编辑 `src/config.py`：
```python
FUTURES_CODE = "IM"  # 你的期货代码
SPOT_CODE = "000852"  # 你的现货代码
BASIS_THRESHOLD = 0.02  # 基差率阈值（2%）
INITIAL_CAPITAL = 1000000  # 初始资金
```

### 运行

```bash
python main.py
```

## 自定义策略

### 修改基差分析参数

在 `src/config.py` 中：
```python
BASIS_LOOKBACK = 20  # 基差历史回看天数
BASIS_STD_MULTIPLIER = 2.0  # 基差标准差倍数
```

### 修改交易参数

```python
STOP_LOSS = 0.05  # 止损比例（5%）
TAKE_PROFIT = 0.10  # 止盈比例（10%）
MAX_POSITION = 0.8  # 最大仓位比例（80%）
```

### 修改平仓条件

编辑 `src/signal_generator.py` 中的 `generate_signals` 方法，修改平仓逻辑。

## 常见问题

### Q: 如何获取A股期货历史数据？

A: 可以从以下渠道获取：
- 券商API（如聚宽、米筐等）
- 数据供应商（如Wind、同花顺等）
- 免费数据源（如tushare、akshare等）

### Q: 程序运行很慢怎么办？

A: 可以：
1. 减少回测时间范围
2. 降低数据频率（使用日线而非分钟线）
3. 优化代码（使用向量化操作）

### Q: 如何优化策略参数？

A: 可以：
1. 使用网格搜索
2. 使用遗传算法
3. 使用机器学习方法

## 下一步

- 阅读 `README.md` 了解详细功能
- 查看 `example.py` 学习各模块使用方法
- 修改策略参数进行参数优化
- 添加更多技术指标
- 实现实盘交易接口
