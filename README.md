# Polymarket多钱包协同下注系统

一个模块化的Python系统，用于在Polymarket预测市场上执行多钱包协同交易策略。

## 核心功能

- ✅ **多钱包管理**: 支持助记词派生和私钥列表导入
- ✅ **市场信息查询**: 订单簿、价差、余额、持仓等完整查询
- ✅ **智能订单拆分**: 将大订单智能拆分到多个钱包和价格档位
- ✅ **价差分析**: 自动分析市场价差并生成最优价格建议
- ✅ **批量执行**: 支持并发和顺序执行模式
- ✅ **持仓监控**: 实时监控多钱包余额、持仓和盈亏
- ✅ **充分日志**: 所有关键操作都有详细的日志记录

## 项目结构

```
multi_wallet_betting/
├── config/                 # 配置模块
│   ├── wallet_config.py   # 钱包配置管理
│   └── trading_config.py  # 交易配置管理
├── core/                   # 核心模块
│   ├── wallet_manager.py  # 钱包管理器
│   └── market_client.py   # 市场客户端封装
├── strategy/               # 策略模块
│   ├── spread_analyzer.py # 价差分析器
│   ├── order_splitter.py  # 订单拆分器
│   └── position_allocator.py # 仓位分配器
├── execution/              # 执行模块
│   ├── order_executor.py  # 订单执行器
│   └── batch_trader.py    # 批量交易器
├── monitor/                # 监控模块
│   └── portfolio_monitor.py # 持仓监控器
├── utils/                  # 工具模块
│   ├── logger.py          # 日志工具
│   └── helpers.py         # 辅助函数
├── main.py                 # 主程序入口
├── example_usage.py        # 使用示例
├── config_example.yaml     # 配置示例
└── README.md               # 本文件
```

## 安装依赖

### 前置要求

- Python 3.8+
- py-clob-client (Polymarket官方Python SDK)

### 安装步骤

```bash
# 1. 克隆或下载本项目
cd /path/to/polymarket

# 2. 确保py-clob-client已安装
cd py-clob-client
pip install -r requirements.txt

# 3. 安装额外依赖
pip install eth-account pyyaml
```

## 快速开始

### 1. 配置钱包

#### 方式A: 使用私钥列表

```python
from config.wallet_config import WalletConfig

wallet_config = WalletConfig()

# 添加私钥
private_keys = [
    "your_private_key_1",
    "your_private_key_2",
    "your_private_key_3",
]
wallet_config.add_private_keys(private_keys)
```

#### 方式B: 使用助记词

```python
from config.wallet_config import WalletConfig

wallet_config = WalletConfig()

# 设置助记词
mnemonic = "your twelve word mnemonic phrase..."
wallet_config.set_mnemonic(mnemonic)

# 派生5个钱包
wallets = wallet_config.derive_wallets_from_mnemonic(count=5)
```

### 2. 配置交易参数

创建 `config.yaml`:

```yaml
polymarket:
  host: "https://clob.polymarket.com"
  chain_id: 137

order:
  default_expiration: 0
  default_fee_rate_bps: 0
  min_order_size: 0.1
  max_slippage: 0.05

execution:
  max_retries: 3
  retry_delay: 1.0
  concurrent_limit: 10
  order_interval: 0.5

strategy:
  enable_random_allocation: true
  min_wallet_allocation: 0.0
```

### 3. 执行交易策略

```python
from main import MultiWalletBettingSystem
from config.trading_config import TradingConfig

# 加载配置
trading_config = TradingConfig.from_yaml("config.yaml")

# 初始化系统
system = MultiWalletBettingSystem(
    trading_config=trading_config,
    wallet_config=wallet_config,
    log_level="INFO"
)

# 执行策略
system.execute_strategy(
    token_id="your_token_id",
    side="BUY",  # 或 "SELL"
    total_size=1000.0,
    strategy_params={
        "price_levels": 3  # 价格档位数量
    }
)
```

### 4. 监控持仓

```python
# 监控持仓
system.monitor_positions(
    token_ids=["token_id_1", "token_id_2"]
)
```

## 详细功能说明

### 钱包管理

**支持的功能:**
- 助记词派生多个钱包 (HD路径: m/44'/60'/0'/0/*)
- 批量导入私钥
- 自动管理ClobClient实例
- API凭证管理（L2认证）

**使用示例:**

```python
from config.wallet_config import WalletConfig
from core.wallet_manager import WalletManager

# 配置钱包
wallet_config = WalletConfig()
wallet_config.set_mnemonic("your mnemonic...")
wallet_config.derive_wallets_from_mnemonic(count=10)

# 创建管理器
wallet_manager = WalletManager(
    host="https://clob.polymarket.com",
    chain_id=137,
    wallets=wallet_config.get_all_wallets()
)

# 获取客户端
wallet = wallet_config.wallets[0]
client = wallet_manager.get_client(wallet)
```

### 市场信息查询

**支持的查询:**
- 订单簿 (get_orderbook)
- 最佳买卖价 (get_best_prices)
- 价差 (get_spread)
- 市场信息 (get_market_info)
- 余额和授权额度 (get_balance)
- 持仓订单 (get_open_orders)
- 交易历史 (get_trade_history)
- Tick Size (get_tick_size)

**使用示例:**

```python
from core.market_client import MarketClient

market_client = MarketClient(client)

# 获取订单簿
orderbook = market_client.get_orderbook(token_id)

# 获取价差
spread = market_client.get_spread(token_id)

# 获取余额
balance = market_client.get_balance()
```

### 订单拆分策略

**支持的拆分方式:**
- 单价格拆分: 将订单拆分到多个钱包
- 多价格拆分: 将订单分布到多个价格档位
- 随机金额分配: 避免订单模式识别
- 买卖平衡拆分: 同时执行买卖单

**使用示例:**

```python
from strategy.order_splitter import OrderSplitter

splitter = OrderSplitter(
    enable_random=True,
    min_allocation=0.0
)

# 拆分订单
order_parts = splitter.split_order_with_multiple_prices(
    total_size=1000.0,
    prices=[0.45, 0.46, 0.47],
    side="BUY",
    wallets=wallets
)
```

### 价差分析

**功能:**
- 自动分析买卖价差
- 生成建议价格
- 创建多个价格档位
- 计算最优入场价格

**使用示例:**

```python
from strategy.spread_analyzer import SpreadAnalyzer

analyzer = SpreadAnalyzer()

# 分析价差
analysis = analyzer.analyze(
    best_bid=0.45,
    best_ask=0.55,
    tick_size="0.01"
)

print(f"建议买入价: {analysis.suggested_buy_price}")
print(f"建议卖出价: {analysis.suggested_sell_price}")

# 生成价格档位
prices = analyzer.generate_price_levels(
    base_price=0.50,
    tick_size="0.01",
    num_levels=5,
    direction="both"
)
```

### 批量执行

**特性:**
- 多线程并发执行
- 自动重试机制
- 订单间隔控制
- 详细执行日志

**使用示例:**

```python
from execution.batch_trader import BatchTrader

trader = BatchTrader(
    wallet_manager=wallet_manager,
    max_workers=10,
    order_interval=0.5,
    max_retries=3
)

# 批量执行
results = trader.execute_batch(
    order_parts=order_parts,
    token_id=token_id,
    use_threading=True
)
```

### 持仓监控

**监控项目:**
- Collateral余额
- Conditional token余额
- 持仓汇总
- 挂单情况
- 盈亏计算

**使用示例:**

```python
from monitor.portfolio_monitor import PortfolioMonitor

monitor = PortfolioMonitor(wallet_manager)

# 获取总余额
total_collateral = monitor.get_total_collateral()

# 获取持仓汇总
summary = monitor.get_position_summary(token_id)

# 计算盈亏
pnl = monitor.calculate_pnl(
    token_id=token_id,
    current_price=0.55,
    initial_cost=500.0
)
```

## 使用场景示例

### 场景1: 简单买单策略

```python
# 在特定市场买入1000 shares
# 使用3个价格档位，分配到5个钱包

system.execute_strategy(
    token_id="token_id",
    side="BUY",
    total_size=1000.0,
    strategy_params={"price_levels": 3}
)
```

### 场景2: 复杂对冲策略

根据你的示例需求:
> 期望下注"What price will Bitcoin hit in November?"市场
> 大于140000的No总计1000 shares
> 检测spread是0.2（卖一1.2，买一1.0），市场精度0.1
> 随机账号挂单卖一1.1 500share
> 随机账号在1.1买单500
> 随机账号在1.2买单1000shares

```python
from strategy.order_splitter import OrderSplitter

# 1. 分析市场
market_info = system._get_market_info(token_id)
# best_bid = 1.0, best_ask = 1.2, spread = 0.2

# 2. 手动指定价格策略
prices_sell = [1.1]  # 在1.1挂卖单
prices_buy_1 = [1.1]  # 在1.1挂买单
prices_buy_2 = [1.2]  # 在1.2挂买单

# 3. 拆分订单
splitter = OrderSplitter(enable_random=True)

# 卖单500份
sell_parts = splitter.split_order_with_multiple_prices(
    total_size=500.0,
    prices=prices_sell,
    side="SELL",
    wallets=wallets
)

# 买单500份@1.1
buy_parts_1 = splitter.split_order_with_multiple_prices(
    total_size=500.0,
    prices=prices_buy_1,
    side="BUY",
    wallets=wallets
)

# 买单1000份@1.2
buy_parts_2 = splitter.split_order_with_multiple_prices(
    total_size=1000.0,
    prices=prices_buy_2,
    side="BUY",
    wallets=wallets
)

# 4. 合并所有订单部分
all_parts = sell_parts + buy_parts_1 + buy_parts_2

# 5. 批量执行
results = trader.execute_batch(
    order_parts=all_parts,
    token_id=token_id
)
```

## 日志系统

系统使用分层日志记录所有关键操作:

- **DEBUG**: 详细的执行流程和变量状态
- **INFO**: 重要操作和状态变化
- **WARNING**: 潜在问题和异常情况
- **ERROR**: 错误信息和堆栈跟踪

日志文件保存在 `logs/` 目录，包含:
- 函数调用参数
- API请求/响应
- 订单详情
- 执行结果
- 性能指标

## 注意事项

### 安全提醒

- ⚠️ **永远不要**将私钥或助记词提交到代码仓库
- ⚠️ 使用环境变量或加密存储管理敏感信息
- ⚠️ 生产环境建议使用硬件钱包签名

### API凭证

L2认证需要API凭证 (api_key, api_secret, api_passphrase):

```python
from py_clob_client.clob_types import ApiCreds

# 为每个钱包设置API凭证
creds = ApiCreds(
    api_key="your_api_key",
    api_secret="your_api_secret",
    api_passphrase="your_passphrase"
)

wallet_manager.set_api_credentials(wallet_address, creds)
```

### 交易限制

- 最小订单大小: 参考市场的 min_order_size
- 价格精度: 必须符合市场的 tick_size
- 价格范围: 0 < price < 1
- Gas费用: Polygon网络需要MATIC作为gas

### 最佳实践

1. **测试环境**: 先在Amoy测试网测试策略
2. **小额开始**: 生产环境从小额订单开始
3. **监控日志**: 密切关注日志文件中的错误
4. **余额检查**: 执行前确保所有钱包有足够余额
5. **API限制**: 注意Polymarket API的速率限制

## 故障排查

### 常见问题

**Q: ImportError: No module named 'py_clob_client'**
```bash
# 确保py-clob-client在正确路径
export PYTHONPATH="${PYTHONPATH}:/path/to/py-clob-client"
```

**Q: 订单创建失败**
- 检查价格是否符合tick_size
- 检查钱包余额是否充足
- 检查API凭证是否正确

**Q: 并发执行出错**
- 减少concurrent_limit
- 增加order_interval
- 使用顺序执行模式

## 贡献

欢迎提交Issue和Pull Request！

## 许可证

本项目仅供学习和研究使用。交易有风险，投资需谨慎。

## 联系方式

如有问题请提交Issue。

---

**免责声明**: 本软件按"原样"提供，不提供任何形式的保证。使用本软件进行交易的所有风险由用户自行承担。
