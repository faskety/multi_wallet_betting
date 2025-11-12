"""
使用示例脚本
演示如何使用多钱包协同下注系统
"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.append(str(Path(__file__).parent))
sys.path.append(str(Path(__file__).parent.parent / "py-clob-client"))

from main import MultiWalletBettingSystem
from config.wallet_config import WalletConfig
from config.trading_config import TradingConfig


def example_1_basic_usage():
    """
    示例1: 基础使用 - 使用私钥列表
    """
    print("\n" + "=" * 60)
    print("示例1: 基础使用 - 私钥列表")
    print("=" * 60)
    
    # 1. 配置钱包
    wallet_config = WalletConfig()
    
    # 添加私钥（示例，请替换为实际私钥）
    private_keys = [
        "your_private_key_1_here",
        "your_private_key_2_here",
        "your_private_key_3_here",
    ]
    
    wallet_config.add_private_keys(private_keys)
    print(f"✓ 已添加 {wallet_config.get_wallet_count()} 个钱包")
    
    # 2. 加载交易配置
    trading_config = TradingConfig.from_yaml("config_example.yaml")
    print("✓ 已加载交易配置")
    
    # 3. 初始化系统
    system = MultiWalletBettingSystem(
        trading_config=trading_config,
        wallet_config=wallet_config,
        log_level="INFO"
    )
    print("✓ 系统初始化完成")
    
    # 4. 执行交易策略
    # 注意：这只是示例，实际使用需要有效的token_id和API凭证
    token_id = "71321045679252212594626385532706912750332728571942532289631379312455583992563"
    
    print("\n执行交易策略...")
    # system.execute_strategy(
    #     token_id=token_id,
    #     side="BUY",
    #     total_size=1000.0,
    #     strategy_params={"price_levels": 3}
    # )
    
    print("\n示例1完成（实际执行已注释）")


def example_2_mnemonic_usage():
    """
    示例2: 使用助记词派生钱包
    """
    print("\n" + "=" * 60)
    print("示例2: 使用助记词派生钱包")
    print("=" * 60)
    
    # 1. 配置钱包
    wallet_config = WalletConfig()
    
    # 设置助记词（示例，请替换为实际助记词）
    mnemonic = "your twelve word mnemonic phrase goes here like this example"
    wallet_config.set_mnemonic(mnemonic)
    print("✓ 已设置助记词")
    
    # 从助记词派生5个钱包
    wallets = wallet_config.derive_wallets_from_mnemonic(count=5, start_index=0)
    print(f"✓ 已从助记词派生 {len(wallets)} 个钱包")
    
    for idx, wallet in enumerate(wallets):
        print(f"  钱包 {idx}: {wallet.address}")
    
    # 2. 加载交易配置
    trading_config = TradingConfig.from_yaml("config_example.yaml")
    print("✓ 已加载交易配置")
    
    # 3. 初始化系统
    system = MultiWalletBettingSystem(
        trading_config=trading_config,
        wallet_config=wallet_config,
        log_level="INFO"
    )
    print("✓ 系统初始化完成")
    
    print("\n示例2完成")


def example_3_complex_strategy():
    """
    示例3: 复杂策略 - 多方向组合下注
    """
    print("\n" + "=" * 60)
    print("示例3: 复杂策略 - 多方向组合下注")
    print("=" * 60)
    
    # 配置钱包和系统（省略重复代码）
    wallet_config = WalletConfig()
    # ... 添加钱包 ...
    
    trading_config = TradingConfig.from_yaml("config_example.yaml")
    
    system = MultiWalletBettingSystem(
        trading_config=trading_config,
        wallet_config=wallet_config,
        log_level="INFO"
    )
    
    print("策略场景:")
    print("目标: 在Bitcoin价格市场下注")
    print("- 大于140000的NO: 1000 shares")
    print("- 检测spread，在买一卖一之间挂单")
    print("- 使用多个钱包分散订单")
    
    # 示例策略参数
    strategy_params = {
        "price_levels": 5,  # 5个价格档位
        "buy_ratio": 0.4,   # 40%买单
        "sell_ratio": 0.6,  # 60%卖单
    }
    
    token_id = "example_token_id"
    
    # 执行策略（示例，实际需要API凭证）
    # system.execute_strategy(
    #     token_id=token_id,
    #     side="SELL",  # 做空（相当于买NO）
    #     total_size=1000.0,
    #     strategy_params=strategy_params
    # )
    
    print("\n示例3完成（实际执行已注释）")


def example_4_monitoring():
    """
    示例4: 持仓监控
    """
    print("\n" + "=" * 60)
    print("示例4: 持仓监控")
    print("=" * 60)
    
    # 配置和初始化系统（省略）
    wallet_config = WalletConfig()
    # ... 添加钱包 ...
    
    trading_config = TradingConfig.from_yaml("config_example.yaml")
    
    system = MultiWalletBettingSystem(
        trading_config=trading_config,
        wallet_config=wallet_config,
        log_level="INFO"
    )
    
    # 监控持仓
    token_ids = [
        "token_id_1",
        "token_id_2",
    ]
    
    print("开始监控持仓...")
    # system.monitor_positions(token_ids)
    
    print("\n示例4完成（实际执行已注释）")


def main():
    """主函数 - 运行所有示例"""
    print("\n" + "=" * 70)
    print(" " * 15 + "Polymarket多钱包协同下注系统")
    print(" " * 25 + "使用示例")
    print("=" * 70)
    
    print("\n本脚本包含4个使用示例:")
    print("1. 基础使用 - 私钥列表")
    print("2. 使用助记词派生钱包")
    print("3. 复杂策略 - 多方向组合下注")
    print("4. 持仓监控")
    
    print("\n注意: 所有示例中的实际API调用都已注释")
    print("      需要配置有效的私钥/助记词和API凭证才能实际执行")
    
    # 运行示例
    try:
        example_1_basic_usage()
        example_2_mnemonic_usage()
        example_3_complex_strategy()
        example_4_monitoring()
        
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 70)
    print("所有示例演示完成")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
