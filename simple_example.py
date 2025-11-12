"""
简化使用示例 - 使用统一配置文件
只需要一个config.yaml文件即可完成所有配置
"""
import sys
from pathlib import Path

# 添加路径
sys.path.append(str(Path(__file__).parent))
sys.path.append(str(Path(__file__).parent.parent / "py-clob-client"))

from config.config_loader import ConfigLoader
from core.wallet_manager import WalletManager
from execution.batch_trader import BatchTrader
from monitor.portfolio_monitor import PortfolioMonitor
from strategy.spread_analyzer import SpreadAnalyzer
from strategy.order_splitter import OrderSplitter
from utils.logger import setup_logger


def main():
    """
    使用统一配置文件的简化示例
    """
    print("\n" + "=" * 70)
    print(" " * 15 + "Polymarket多钱包协同下注系统")
    print(" " * 20 + "统一配置文件示例")
    print("=" * 70 + "\n")
    
    # 配置文件路径
    config_path = "config.yaml"
    
    print(f"正在加载配置文件: {config_path}")
    print("-" * 70)
    
    try:
        # 1. 加载所有配置
        configs = ConfigLoader.load_all_configs(config_path)
        
        wallet_config = configs['wallet_config']
        api_credentials = configs['api_credentials']
        trading_config = configs['trading_config']
        logging_config = configs['logging_config']
        
        print(f"\n✓ 配置加载成功!")
        print(f"  - 钱包数量: {wallet_config.get_wallet_count()}")
        print(f"  - API凭证: {'已配置' if api_credentials['default'] else '未配置默认凭证'}")
        print(f"  - 交易主机: {trading_config.polymarket.host}")
        print(f"  - 日志级别: {logging_config.level}")
        
        # 2. 设置日志
        logger = setup_logger(
            "MultiWalletBetting",
            log_level=logging_config.level,
            log_dir=logging_config.log_dir
        )
        
        print(f"\n✓ 日志系统已初始化")
        
        # 3. 创建钱包管理器
        wallet_manager = WalletManager(
            host=trading_config.polymarket.host,
            chain_id=trading_config.polymarket.chain_id,
            wallets=wallet_config.get_all_wallets()
        )
        
        print(f"\n✓ 钱包管理器已创建")
        
        # 4. 配置API凭证
        if api_credentials['default']:
            for wallet in wallet_config.get_all_wallets():
                wallet_manager.set_api_credentials(
                    wallet.address,
                    api_credentials['default']
                )
            print(f"  - 已为所有钱包配置默认API凭证")
        
        # 配置特定钱包的API凭证
        for address, creds in api_credentials['specific'].items():
            wallet_manager.set_api_credentials(address, creds)
            print(f"  - 已为钱包 {address[:10]}... 配置专用API凭证")
        
        # 5. 创建组件
        analyzer = SpreadAnalyzer()
        splitter = OrderSplitter(
            enable_random=trading_config.strategy.enable_random_allocation,
            min_allocation=trading_config.strategy.min_wallet_allocation
        )
        trader = BatchTrader(
            wallet_manager=wallet_manager,
            max_workers=trading_config.execution.concurrent_limit,
            order_interval=trading_config.execution.order_interval,
            max_retries=trading_config.execution.max_retries
        )
        monitor = PortfolioMonitor(wallet_manager)
        
        print(f"\n✓ 所有组件已初始化")
        
        print("\n" + "=" * 70)
        print("系统准备就绪！")
        print("=" * 70)
        
        # 示例：执行策略（需要有效的token_id和API凭证）
        print("\n接下来你可以:")
        print("1. 执行交易策略:")
        print("   trader.execute_batch(order_parts, token_id)")
        print("\n2. 监控持仓:")
        print("   monitor.get_total_collateral()")
        print("   monitor.get_position_summary(token_id)")
        print("\n3. 分析市场:")
        print("   analyzer.analyze(best_bid, best_ask, tick_size)")
        
        # 示例交易流程（注释掉，需要实际token_id和API凭证）
        """
        # 示例token_id
        token_id = "your_token_id_here"
        
        # 1. 分析价差
        analysis = analyzer.analyze(0.45, 0.55, "0.01")
        
        # 2. 拆分订单
        order_parts = splitter.split_order_with_multiple_prices(
            total_size=1000.0,
            prices=[0.48, 0.49, 0.50],
            side="BUY",
            wallets=wallet_config.get_all_wallets()
        )
        
        # 3. 执行订单
        results = trader.execute_batch(
            order_parts=order_parts,
            token_id=token_id
        )
        
        # 4. 监控结果
        summary = monitor.get_position_summary(token_id)
        print(f"持仓汇总: {summary.total_balance}")
        """
        
        return True
        
    except FileNotFoundError:
        print(f"\n✗ 错误: 配置文件不存在: {config_path}")
        print("\n请按照以下步骤操作:")
        print("1. 复制 config_example.yaml 为 config.yaml")
        print("2. 编辑 config.yaml 并填入你的配置:")
        print("   - 钱包配置（助记词或私钥）")
        print("   - API凭证（用于L2认证）")
        print("3. 重新运行此脚本")
        return False
        
    except Exception as e:
        print(f"\n✗ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
