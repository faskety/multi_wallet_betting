"""
订单拆分模块
负责将大订单拆分为多个小订单，分配给不同钱包
"""
import logging
import random
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

from ..config.wallet_config import WalletInfo
from ..utils.logger import log_function_call
from ..utils.helpers import split_amount_randomly, select_random_items


logger = logging.getLogger(__name__)


@dataclass
class OrderPart:
    """订单部分"""
    wallet: WalletInfo
    price: float
    size: float
    side: str  # "BUY" or "SELL"
    
    def __post_init__(self):
        logger.debug(
            f"OrderPart created: wallet={self.wallet.address[:10]}..., "
            f"side={self.side}, price={self.price}, size={self.size}"
        )


class OrderSplitter:
    """
    订单拆分器
    将订单拆分并分配给多个钱包
    """
    
    def __init__(
        self,
        enable_random: bool = True,
        min_allocation: float = 0.0
    ):
        """
        初始化订单拆分器
        
        Args:
            enable_random: 是否启用随机分配
            min_allocation: 每个钱包的最小分配
        """
        log_function_call(
            logger,
            "OrderSplitter.__init__",
            enable_random=enable_random,
            min_allocation=min_allocation
        )
        
        self.enable_random = enable_random
        self.min_allocation = min_allocation
        
        logger.info(
            f"OrderSplitter initialized: random={enable_random}, "
            f"min_allocation={min_allocation}"
        )
    
    def split_order(
        self,
        total_size: float,
        price: float,
        side: str,
        wallets: List[WalletInfo],
        num_parts: Optional[int] = None
    ) -> List[OrderPart]:
        """
        拆分订单到多个钱包
        
        Args:
            total_size: 总订单大小
            price: 价格
            side: 方向 ("BUY"/"SELL")
            wallets: 可用钱包列表
            num_parts: 拆分份数（None则使用钱包数量）
            
        Returns:
            订单部分列表
        """
        logger.info(
            f"Splitting order: size={total_size}, price={price}, side={side}, "
            f"wallets={len(wallets)}, num_parts={num_parts}"
        )
        
        if not wallets:
            logger.error("No wallets provided for order splitting")
            raise ValueError("Wallets list cannot be empty")
        
        if total_size <= 0:
            logger.error(f"Invalid total_size: {total_size}")
            raise ValueError("Total size must be positive")
        
        # 确定拆分份数
        if num_parts is None:
            num_parts = len(wallets)
        else:
            num_parts = min(num_parts, len(wallets))
        
        logger.debug(f"Splitting into {num_parts} parts")
        
        # 选择要使用的钱包
        if num_parts < len(wallets):
            selected_wallets = select_random_items(wallets, num_parts)
            logger.info(f"Selected {num_parts} random wallets from {len(wallets)}")
        else:
            selected_wallets = wallets
            logger.debug("Using all available wallets")
        
        # 拆分金额
        if self.enable_random:
            sizes = split_amount_randomly(total_size, num_parts, self.min_allocation)
            logger.info("Using random amount split")
        else:
            # 平均分配
            avg_size = total_size / num_parts
            sizes = [avg_size] * num_parts
            logger.info("Using equal amount split")
        
        logger.debug(f"Split sizes: {sizes}")
        logger.debug(f"Total after split: {sum(sizes)}, original: {total_size}")
        
        # 创建订单部分
        order_parts = []
        for wallet, size in zip(selected_wallets, sizes):
            part = OrderPart(
                wallet=wallet,
                price=price,
                size=size,
                side=side
            )
            order_parts.append(part)
        
        logger.info(f"Order split into {len(order_parts)} parts")
        
        return order_parts
    
    def split_order_with_multiple_prices(
        self,
        total_size: float,
        prices: List[float],
        side: str,
        wallets: List[WalletInfo]
    ) -> List[OrderPart]:
        """
        将订单拆分到多个价格档位和钱包
        
        Args:
            total_size: 总订单大小
            prices: 价格列表
            side: 方向 ("BUY"/"SELL")
            wallets: 可用钱包列表
            
        Returns:
            订单部分列表
        """
        logger.info(
            f"Splitting order across {len(prices)} price levels: "
            f"total_size={total_size}, side={side}, wallets={len(wallets)}"
        )
        
        if not prices:
            logger.error("No prices provided")
            raise ValueError("Prices list cannot be empty")
        
        if not wallets:
            logger.error("No wallets provided")
            raise ValueError("Wallets list cannot be empty")
        
        # 先按价格档位拆分总金额
        if self.enable_random:
            price_allocations = split_amount_randomly(
                total_size,
                len(prices),
                self.min_allocation
            )
            logger.info("Random allocation across price levels")
        else:
            avg_per_price = total_size / len(prices)
            price_allocations = [avg_per_price] * len(prices)
            logger.info("Equal allocation across price levels")
        
        logger.debug(f"Price level allocations: {price_allocations}")
        
        # 为每个价格档位分配钱包
        all_order_parts = []
        
        for price, allocation in zip(prices, price_allocations):
            logger.debug(f"Processing price level: {price}, allocation: {allocation}")
            
            # 决定这个价格档位使用多少个钱包（随机1-3个）
            num_wallets_for_price = min(
                random.randint(1, 3) if self.enable_random else 1,
                len(wallets)
            )
            
            logger.debug(f"Using {num_wallets_for_price} wallets for price {price}")
            
            # 为这个价格档位拆分订单
            price_parts = self.split_order(
                total_size=allocation,
                price=price,
                side=side,
                wallets=wallets,
                num_parts=num_wallets_for_price
            )
            
            all_order_parts.extend(price_parts)
            logger.debug(f"Added {len(price_parts)} parts for price {price}")
        
        logger.info(
            f"Order split across {len(prices)} prices into "
            f"{len(all_order_parts)} total parts"
        )
        
        return all_order_parts
    
    def create_balanced_split(
        self,
        buy_size: float,
        sell_size: float,
        buy_prices: List[float],
        sell_prices: List[float],
        wallets: List[WalletInfo]
    ) -> Tuple[List[OrderPart], List[OrderPart]]:
        """
        创建买卖平衡的订单拆分
        
        Args:
            buy_size: 买单总大小
            sell_size: 卖单总大小
            buy_prices: 买单价格列表
            sell_prices: 卖单价格列表
            wallets: 可用钱包列表
            
        Returns:
            (买单部分列表, 卖单部分列表)
        """
        logger.info(
            f"Creating balanced split: "
            f"buy_size={buy_size}, sell_size={sell_size}, "
            f"buy_prices={len(buy_prices)}, sell_prices={len(sell_prices)}, "
            f"wallets={len(wallets)}"
        )
        
        # 拆分买单
        buy_parts = []
        if buy_size > 0 and buy_prices:
            logger.debug("Splitting buy orders")
            buy_parts = self.split_order_with_multiple_prices(
                total_size=buy_size,
                prices=buy_prices,
                side="BUY",
                wallets=wallets
            )
            logger.info(f"Created {len(buy_parts)} buy order parts")
        else:
            logger.warning("No buy orders to split")
        
        # 拆分卖单
        sell_parts = []
        if sell_size > 0 and sell_prices:
            logger.debug("Splitting sell orders")
            sell_parts = self.split_order_with_multiple_prices(
                total_size=sell_size,
                prices=sell_prices,
                side="SELL",
                wallets=wallets
            )
            logger.info(f"Created {len(sell_parts)} sell order parts")
        else:
            logger.warning("No sell orders to split")
        
        logger.info(
            f"Balanced split complete: {len(buy_parts)} buys, "
            f"{len(sell_parts)} sells"
        )
        
        return buy_parts, sell_parts
