# 配置指南 - 统一配置文件

本系统使用**单个配置文件** `config.yaml` 来管理所有设置，包括钱包、API凭证、交易参数等。

## 快速开始

### 步骤1: 创建配置文件

```bash
# 复制示例配置文件
cp config_example.yaml config.yaml
```

### 步骤2: 配置钱包

在 `config.yaml` 中配置钱包信息。有两种方式：

#### 方式A: 使用助记词（推荐用于测试）

```yaml
wallet:
  mnemonic:
    enabled: true  # 启用助记词
    phrase: "your twelve word mnemonic phrase goes here like this example"
    derive_count: 5  # 派生5个钱包
    start_index: 0  # 从索引0开始
```

#### 方式B: 使用私钥列表

```yaml
wallet:
  private_keys:
    enabled: true  # 启用私钥列表
    keys:
      - "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
      - "0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890"
      - "0x..."
```

⚠️ **安全提醒**：
- 永远不要将包含真实私钥或助记词的 `config.yaml` 提交到git
- `.gitignore` 已配置为忽略 `config.yaml`
- 建议使用环境变量或加密存储管理敏感信息

### 步骤3: 配置API凭证（用于L2认证）

#### 选项A: 所有钱包使用相同的API凭证

```yaml
wallet:
  default_api_credentials:
    enabled: true
    api_key: "your_api_key"
    api_secret: "your_api_secret"
    api_passphrase: "your_passphrase"
```

#### 选项B: 为特定钱包配置不同的API凭证

```yaml
wallet:
  wallet_specific_credentials:
    - address: "0x1234..."
      api_key: "api_key_1"
      api_secret: "api_secret_1"
      api_passphrase: "passphrase_1"
    - address: "0x5678..."
      api_key: "api_key_2"
      api_secret: "api_secret_2"
      api_passphrase: "passphrase_2"
```

### 步骤4: 调整交易参数（可选）

```yaml
# 订单配置
order:
  default_expiration: 0  # 订单过期时间
  min_order_size: 0.1  # 最小订单大小

# 执行配置
execution:
  max_retries: 3  # 最大重试次数
  concurrent_limit: 10  # 最大并发数
  order_interval: 0.5  # 订单间隔（秒）

# 策略配置
strategy:
  enable_random_allocation: true  # 启用随机分配
  min_wallet_allocation: 0.0  # 最小钱包配额
```

### 步骤5: 配置日志（可选）

```yaml
logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR
  console_output: true
  file_output: true
  log_dir: "logs"
```

## 完整配置示例

### 示例1: 测试环境配置（使用助记词）

```yaml
# Polymarket测试环境
polymarket:
  host: "https://clob.polymarket.com"
  chain_id: 80002  # Amoy测试网

wallet:
  # 使用助记词派生5个测试钱包
  mnemonic:
    enabled: true
    phrase: "test test test test test test test test test test test junk"
    derive_count: 5
    start_index: 0
  
  # 测试环境API凭证
  default_api_credentials:
    enabled: true
    api_key: "test_api_key"
    api_secret: "test_api_secret"
    api_passphrase: "test_passphrase"

order:
  min_order_size: 0.1
  max_slippage: 0.05

execution:
  max_retries: 3
  concurrent_limit: 5
  order_interval: 1.0

strategy:
  enable_random_allocation: true
  min_wallet_allocation: 0.0

logging:
  level: "DEBUG"
  log_dir: "logs"
```

### 示例2: 生产环境配置（使用私钥列表）

```yaml
# Polymarket主网
polymarket:
  host: "https://clob.polymarket.com"
  chain_id: 137  # Polygon主网

wallet:
  # 使用私钥列表
  private_keys:
    enabled: true
    keys:
      - "0x..."  # 钱包1私钥
      - "0x..."  # 钱包2私钥
      - "0x..."  # 钱包3私钥
  
  # 为每个钱包配置不同的API凭证
  wallet_specific_credentials:
    - address: "0x..."
      api_key: "key1"
      api_secret: "secret1"
      api_passphrase: "pass1"
    - address: "0x..."
      api_key: "key2"
      api_secret: "secret2"
      api_passphrase: "pass2"

order:
  min_order_size: 1.0
  max_slippage: 0.02

execution:
  max_retries: 5
  concurrent_limit: 10
  order_interval: 0.5

strategy:
  enable_random_allocation: true
  min_wallet_allocation: 10.0

logging:
  level: "INFO"
  log_dir: "logs"
```

## 使用配置文件

### Python代码示例

```python
from config.config_loader import ConfigLoader

# 加载所有配置
configs = ConfigLoader.load_all_configs("config.yaml")

wallet_config = configs['wallet_config']
api_credentials = configs['api_credentials']
trading_config = configs['trading_config']
logging_config = configs['logging_config']

print(f"钱包数量: {wallet_config.get_wallet_count()}")
print(f"交易主机: {trading_config.polymarket.host}")
```

### 使用简化示例脚本

```bash
# 运行简化示例（会自动加载config.yaml）
python simple_example.py
```

## 配置验证

### 检查配置文件

```python
from config.config_loader import ConfigLoader

try:
    configs = ConfigLoader.load_all_configs("config.yaml")
    print("✓ 配置文件有效")
except Exception as e:
    print(f"✗ 配置错误: {e}")
```

### 验证钱包

```python
wallet_config = configs['wallet_config']

print(f"钱包数量: {wallet_config.get_wallet_count()}")

for idx, wallet in enumerate(wallet_config.get_all_wallets()):
    print(f"钱包 {idx}: {wallet.address}")
```

### 验证API凭证

```python
api_creds = configs['api_credentials']

if api_creds['default']:
    print("✓ 默认API凭证已配置")

print(f"专用API凭证: {len(api_creds['specific'])} 个")
```

## 安全最佳实践

### 1. 使用环境变量

```yaml
# 不推荐：硬编码敏感信息
wallet:
  mnemonic:
    phrase: "actual mnemonic here"  # 危险！

# 推荐：留空，通过环境变量或代码设置
wallet:
  mnemonic:
    phrase: ""  # 留空，通过其他方式注入
```

```python
import os
from config.config_loader import ConfigLoader

# 加载配置
configs = ConfigLoader.load_all_configs("config.yaml")
wallet_config = configs['wallet_config']

# 从环境变量读取助记词
mnemonic = os.getenv('POLYMARKET_MNEMONIC')
if mnemonic:
    wallet_config.set_mnemonic(mnemonic)
    wallet_config.derive_wallets_from_mnemonic(count=5)
```

### 2. 加密存储

```python
# 使用加密存储库（如keyring）管理敏感信息
import keyring

# 存储
keyring.set_password("polymarket", "mnemonic", "your mnemonic")

# 读取
mnemonic = keyring.get_password("polymarket", "mnemonic")
wallet_config.set_mnemonic(mnemonic)
```

### 3. 文件权限

```bash
# 限制config.yaml的访问权限
chmod 600 config.yaml  # 仅所有者可读写
```

## 故障排查

### 问题1: 配置文件不存在

```
✗ 错误: 配置文件不存在: config.yaml
```

**解决方案**：
```bash
cp config_example.yaml config.yaml
```

### 问题2: YAML格式错误

```
✗ 错误: Invalid YAML format
```

**解决方案**：
- 检查缩进（使用空格，不要用Tab）
- 检查冒号后面有空格
- 使用YAML验证工具检查格式

### 问题3: 未配置钱包

```
⚠️  未配置任何钱包
```

**解决方案**：
- 确保 `mnemonic.enabled: true` 或 `private_keys.enabled: true`
- 确保提供了 `mnemonic.phrase` 或 `private_keys.keys`

### 问题4: API凭证缺失

```
✗ 错误: L2 authentication required
```

**解决方案**：
- 配置 `default_api_credentials` 或 `wallet_specific_credentials`
- 确保 API key、secret、passphrase 都已填写

## 配置文件结构总结

```
config.yaml
├── polymarket          # 平台配置
│   ├── host
│   └── chain_id
├── wallet              # 钱包配置
│   ├── mnemonic
│   ├── private_keys
│   ├── default_api_credentials
│   └── wallet_specific_credentials
├── order               # 订单配置
├── execution           # 执行配置
├── strategy            # 策略配置
└── logging             # 日志配置
```

---

**下一步**: 阅读 [README.md](README.md) 了解系统功能和使用方法
