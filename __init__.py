"""
Polymarket多钱包协同下注系统
=========================

一个模块化的Python系统，用于在Polymarket预测市场上执行多钱包协同交易策略。

主要功能:
- 多钱包管理（助记词/私钥）
- 市场信息查询
- 智能订单拆分
- 价差分析
- 批量执行
- 持仓监控

使用示例:
    from multi_wallet_betting import MultiWalletBettingSystem
    from multi_wallet_betting.config import WalletConfig, TradingConfig
    
    # 配置钱包
    wallet_config = WalletConfig()
    wallet_config.add_private_keys([...])
    
    # 加载配置
    trading_config = TradingConfig.from_yaml("config.yaml")
    
    # 初始化系统
    system = MultiWalletBettingSystem(trading_config, wallet_config)
    
    # 执行策略
    system.execute_strategy(
        token_id="...",
        side="BUY",
        total_size=1000.0
    )
"""

__version__ = "1.0.0"
__author__ = "Your Name"

# 导出主要类和函数
from .main import MultiWalletBettingSystem

__all__ = [
    "MultiWalletBettingSystem",
]
