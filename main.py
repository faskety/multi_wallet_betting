"""
多钱包协同下注系统 - 主程序入口
实现Polymarket预测市场的多钱包协同交易策略
"""
import logging
import sys
from pathlib import Path
from typing import Optional

# 添加py-clob-client到Python路径
sys.path.append(str((Path(__file__).parent.parent / "py-clob-client").absolute()))

from config.wallet_config import WalletConfig
from config.trading_config import TradingConfig
from core.wallet_manager import WalletManager
from core.market_client import MarketClient
from strategy.spread_analyzer import SpreadAnalyzer
from strategy.order_splitter import OrderSplitter
from strategy.position_allocator import PositionAllocator
from execution.batch_trader import BatchTrader
from monitor.portfolio_monitor import PortfolioMonitor
from utils.logger import setup_logger


logger = logging.getLogger(__name__)


class MultiWalletBettingSystem:
    """
    多钱包协同下注系统主类
    整合所有模块，提供完整的交易流程
    """
    
    def __init__(
        self,
        trading_config: TradingConfig,
        wallet_config: WalletConfig,
        log_level: str = "INFO"
    ):
        """
        初始化系统
        
        Args:
            trading_config: 交易配置
            wallet_config: 钱包配置
            log_level: 日志级别
        """
        # 设置日志
        global logger
        logger = setup_logger("MultiWalletBetting", log_level=log_level)
        
        logger.info("=" * 60)
        logger.info("初始化多钱包协同下注系统")
        logger.info("=" * 60)
        
        self.trading_config = trading_config
        self.wallet_config = wallet_config
        
        # 验证配置
        if not trading_config.validate():
            logger.error("交易配置验证失败")
            raise ValueError("Invalid trading configuration")
        
        logger.info(f"钱包数量: {wallet_config.get_wallet_count()}")
        
        # 初始化核心组件
        self._init_components()
        
        logger.info("系统初始化完成")
        logger.info("=" * 60)
    
    def _init_components(self):
        """初始化系统组件"""
        logger.info("初始化系统组件...")
        
        # 钱包管理器
        logger.debug("创建钱包管理器")
        self.wallet_manager = WalletManager(
            host=self.trading_config.polymarket.host,
            chain_id=self.trading_config.polymarket.chain_id,
            wallets=self.wallet_config.get_all_wallets()
        )
        
        # 策略组件
        logger.debug("创建策略组件")
        self.spread_analyzer = SpreadAnalyzer()
        self.order_splitter = OrderSplitter(
            enable_random=self.trading_config.strategy.enable_random_allocation,
            min_allocation=self.trading_config.strategy.min_wallet_allocation
        )
        
        # 执行器
        logger.debug("创建批量交易器")
        self.batch_trader = BatchTrader(
            wallet_manager=self.wallet_manager,
            max_workers=self.trading_config.execution.concurrent_limit,
            order_interval=self.trading_config.execution.order_interval,
            max_retries=self.trading_config.execution.max_retries
        )
        
        # 监控器
        logger.debug("创建持仓监控器")
        self.portfolio_monitor = PortfolioMonitor(
            wallet_manager=self.wallet_manager
        )
        
        logger.info("系统组件初始化完成")
    
    def execute_strategy(
        self,
        token_id: str,
        side: str,
        total_size: float,
        strategy_params: Optional[dict] = None
    ):
        """
        执行交易策略
        
        Args:
            token_id: Token ID
            side: 方向 ("BUY" or "SELL")
            total_size: 总订单大小
            strategy_params: 策略参数（可选）
        """
        logger.info("=" * 60)
        logger.info(f"执行交易策略: {side} {total_size} shares")
        logger.info(f"Token ID: {token_id}")
        logger.info("=" * 60)
        
        try:
            # 1. 获取市场信息
            logger.info("步骤 1/5: 获取市场信息")
            market_info = self._get_market_info(token_id)
            
            if not market_info:
                logger.error("无法获取市场信息，终止执行")
                return
            
            # 2. 分析价差和生成价格
            logger.info("步骤 2/5: 分析价差并生成价格建议")
            prices = self._analyze_and_generate_prices(
                token_id,
                market_info,
                side,
                strategy_params
            )
            
            if not prices:
                logger.error("无法生成有效价格，终止执行")
                return
            
            logger.info(f"生成了 {len(prices)} 个价格档位: {prices}")
            
            # 3. 拆分订单
            logger.info("步骤 3/5: 拆分订单到多个钱包")
            order_parts = self.order_splitter.split_order_with_multiple_prices(
                total_size=total_size,
                prices=prices,
                side=side,
                wallets=self.wallet_config.get_all_wallets()
            )
            
            logger.info(f"订单已拆分为 {len(order_parts)} 个部分")
            
            # 4. 执行订单
            logger.info("步骤 4/5: 批量执行订单")
            results = self.batch_trader.execute_batch(
                order_parts=order_parts,
                token_id=token_id,
                fee_rate_bps=self.trading_config.order.default_fee_rate_bps,
                expiration=self.trading_config.order.default_expiration
            )
            
            # 5. 汇总结果
            logger.info("步骤 5/5: 汇总执行结果")
            self._summarize_results(results)
            
            logger.info("=" * 60)
            logger.info("策略执行完成")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error(f"策略执行失败: {e}", exc_info=True)
            raise
    
    def _get_market_info(self, token_id: str) -> Optional[dict]:
        """获取市场信息"""
        logger.debug(f"获取市场信息: {token_id[:12]}...")
        
        try:
            # 使用第一个钱包的客户端查询
            first_wallet = self.wallet_config.wallets[0]
            client = self.wallet_manager.get_client(first_wallet)
            market_client = MarketClient(client)
            
            # 获取订单簿
            orderbook = market_client.get_orderbook(token_id)
            if not orderbook:
                logger.error("无法获取订单簿")
                return None
            
            # 获取价格
            prices = market_client.get_best_prices(token_id)
            
            # 获取tick size
            tick_size = market_client.get_tick_size(token_id)
            
            logger.info(
                f"市场信息: best_bid={prices['best_bid']}, "
                f"best_ask={prices['best_ask']}, tick_size={tick_size}"
            )
            
            return {
                "orderbook": orderbook,
                "best_bid": prices["best_bid"],
                "best_ask": prices["best_ask"],
                "tick_size": tick_size
            }
            
        except Exception as e:
            logger.error(f"获取市场信息失败: {e}", exc_info=True)
            return None
    
    def _analyze_and_generate_prices(
        self,
        token_id: str,
        market_info: dict,
        side: str,
        strategy_params: Optional[dict]
    ) -> list:
        """分析价差并生成价格列表"""
        logger.debug("分析价差并生成价格")
        
        best_bid = market_info["best_bid"]
        best_ask = market_info["best_ask"]
        tick_size = market_info["tick_size"]
        
        # 分析价差
        analysis = self.spread_analyzer.analyze(best_bid, best_ask, tick_size)
        
        if not analysis:
            logger.error("价差分析失败")
            return []
        
        logger.info(
            f"价差分析: spread={analysis.spread}, "
            f"mid_price={analysis.mid_price}"
        )
        
        # 生成价格档位
        num_levels = 3
        if strategy_params and "price_levels" in strategy_params:
            num_levels = strategy_params["price_levels"]
        
        if side.upper() == "BUY":
            base_price = analysis.suggested_buy_price
            direction = "down"
        else:
            base_price = analysis.suggested_sell_price
            direction = "up"
        
        prices = self.spread_analyzer.generate_price_levels(
            base_price=base_price,
            tick_size=tick_size,
            num_levels=num_levels,
            direction=direction
        )
        
        return prices
    
    def _summarize_results(self, results: list):
        """汇总执行结果"""
        logger.info("-" * 60)
        logger.info("执行结果汇总:")
        
        successful = [r for r in results if r["success"]]
        failed = [r for r in results if not r["success"]]
        
        logger.info(f"总订单数: {len(results)}")
        logger.info(f"成功: {len(successful)}")
        logger.info(f"失败: {len(failed)}")
        
        if successful:
            logger.info("\n成功的订单:")
            for r in successful[:5]:  # 只显示前5个
                logger.info(
                    f"  - 钱包: {r['wallet'][:10]}..., "
                    f"价格: {r['order_part'].price}, "
                    f"数量: {r['order_part'].size}"
                )
            if len(successful) > 5:
                logger.info(f"  ... 还有 {len(successful) - 5} 个成功订单")
        
        if failed:
            logger.warning("\n失败的订单:")
            for r in failed:
                logger.warning(
                    f"  - 钱包: {r['wallet'][:10]}..., "
                    f"错误: {r.get('error', 'Unknown')}"
                )
        
        logger.info("-" * 60)
    
    def monitor_positions(self, token_ids: list):
        """
        监控持仓
        
        Args:
            token_ids: 要监控的token ID列表
        """
        logger.info("=" * 60)
        logger.info("持仓监控")
        logger.info("=" * 60)
        
        try:
            # 获取总余额
            logger.info("查询总collateral余额...")
            total_collateral = self.portfolio_monitor.get_total_collateral()
            logger.info(f"总Collateral余额: {total_collateral}")
            
            # 获取各token持仓
            for token_id in token_ids:
                logger.info(f"\n查询Token持仓: {token_id[:12]}...")
                summary = self.portfolio_monitor.get_position_summary(token_id)
                
                if summary:
                    logger.info(
                        f"持仓汇总: {summary.wallet_count} 个钱包, "
                        f"总持仓: {summary.total_balance}"
                    )
                else:
                    logger.warning(f"无法获取Token {token_id} 的持仓信息")
            
            # 获取挂单汇总
            logger.info("\n查询挂单情况...")
            orders = self.portfolio_monitor.get_open_orders_summary()
            total_orders = sum(len(o) for o in orders.values())
            logger.info(
                f"挂单汇总: {len(orders)} 个钱包, "
                f"总挂单数: {total_orders}"
            )
            
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error(f"持仓监控失败: {e}", exc_info=True)


def main():
    """主函数示例"""
    # 这是一个示例，实际使用时需要配置正确的参数
    
    print("\n" + "=" * 60)
    print("多钱包协同下注系统")
    print("=" * 60 + "\n")
    
    print("请按照以下步骤配置系统:\n")
    print("1. 创建config.yaml配置文件")
    print("2. 配置钱包（助记词或私钥列表）")
    print("3. 设置API凭证（用于L2认证）")
    print("4. 定义交易策略参数")
    print("\n示例代码请参考README.md\n")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
