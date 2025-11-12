"""
仓位分配模块
根据策略分配订单到不同方向和价位
"""
import logging
from typing import List, Dict, Optional
from dataclasses import dataclass

from ..utils.logger import log_function_call
from ..utils.helpers import round_to_tick_size


logger = logging.getLogger(__name__)


@dataclass
class PositionAllocation:
    """仓位分配结果"""
    token_id: str
    side: str  # "BUY" or "SELL"
    total_size: float
    prices: List[float]
    
    def __post_init__(self):
        logger.debug(
            f"PositionAllocation created: token={self.token_id[:12]}..., "
            f"side={self.side}, size={self.total_size}, prices_count={len(self.prices)}"
        )


class PositionAllocator:
    """
    仓位分配器
    根据市场情况和策略分配订单
    """
    
    def __init__(self, tick_size: str):
        """
        初始化仓位分配器
        
        Args:
            tick_size: 市场价格精度
        """
        log_function_call(logger, "PositionAllocator.__init__", tick_size=tick_size)
        
        self.tick_size = tick_size
        logger.info(f"PositionAllocator initialized with tick_size={tick_size}")
    
    def allocate_simple_order(
        self,
        token_id: str,
        side: str,
        total_size: float,
        target_price: float
    ) -> PositionAllocation:
        """
        分配简单订单（单一价格）
        
        Args:
            token_id: Token ID
            side: 方向 ("BUY"/"SELL")
            total_size: 总大小
            target_price: 目标价格
            
        Returns:
            仓位分配结果
        """
        logger.info(
            f"Allocating simple order: token={token_id[:12]}..., "
            f"side={side}, size={total_size}, price={target_price}"
        )
        
        # 确保价格符合tick_size
        adjusted_price = round_to_tick_size(target_price, self.tick_size)
        
        if adjusted_price != target_price:
            logger.warning(
                f"Price adjusted from {target_price} to {adjusted_price} "
                f"to match tick_size {self.tick_size}"
            )
        
        allocation = PositionAllocation(
            token_id=token_id,
            side=side,
            total_size=total_size,
            prices=[adjusted_price]
        )
        
        logger.info(f"Simple order allocation created at price {adjusted_price}")
        
        return allocation
    
    def allocate_spread_order(
        self,
        token_id: str,
        side: str,
        total_size: float,
        base_price: float,
        num_levels: int = 3,
        price_increment: Optional[float] = None
    ) -> PositionAllocation:
        """
        分配价差订单（多个价格档位）
        
        Args:
            token_id: Token ID
            side: 方向 ("BUY"/"SELL")
            total_size: 总大小
            base_price: 基础价格
            num_levels: 价格档位数量
            price_increment: 价格增量（None则使用tick_size）
            
        Returns:
            仓位分配结果
        """
        logger.info(
            f"Allocating spread order: token={token_id[:12]}..., "
            f"side={side}, size={total_size}, base={base_price}, levels={num_levels}"
        )
        
        if price_increment is None:
            price_increment = float(self.tick_size)
            logger.debug(f"Using tick_size as price_increment: {price_increment}")
        
        prices = []
        
        if side.upper() == "BUY":
            # 买单：从base_price向下生成价格
            for i in range(num_levels):
                price = base_price - (i * price_increment)
                price = round_to_tick_size(price, self.tick_size)
                
                if price > 0:
                    prices.append(price)
                    logger.debug(f"Buy level {i}: {price}")
                else:
                    logger.warning(f"Price {price} too low, stopping at level {i}")
                    break
        
        elif side.upper() == "SELL":
            # 卖单：从base_price向上生成价格
            for i in range(num_levels):
                price = base_price + (i * price_increment)
                price = round_to_tick_size(price, self.tick_size)
                
                if price < 1:
                    prices.append(price)
                    logger.debug(f"Sell level {i}: {price}")
                else:
                    logger.warning(f"Price {price} too high, stopping at level {i}")
                    break
        
        else:
            logger.error(f"Invalid side: {side}")
            raise ValueError(f"Invalid side: {side}. Must be 'BUY' or 'SELL'")
        
        if not prices:
            logger.error("No valid prices generated")
            raise ValueError("Failed to generate valid price levels")
        
        allocation = PositionAllocation(
            token_id=token_id,
            side=side,
            total_size=total_size,
            prices=prices
        )
        
        logger.info(f"Spread order allocation created with {len(prices)} price levels")
        
        return allocation
    
    def allocate_complex_strategy(
        self,
        token_id: str,
        total_size: float,
        best_bid: float,
        best_ask: float,
        strategy: Dict[str, any]
    ) -> List[PositionAllocation]:
        """
        分配复杂策略订单
        
        Args:
            token_id: Token ID
            total_size: 总大小
            best_bid: 最佳买价
            best_ask: 最佳卖价
            strategy: 策略配置字典
                - buy_ratio: 买单比例
                - sell_ratio: 卖单比例
                - buy_levels: 买单档位数
                - sell_levels: 卖单档位数
                - price_aggressiveness: 价格激进度
            
        Returns:
            仓位分配列表
        """
        logger.info(
            f"Allocating complex strategy: token={token_id[:12]}..., "
            f"size={total_size}, strategy={strategy}"
        )
        
        allocations = []
        
        # 解析策略参数
        buy_ratio = strategy.get('buy_ratio', 0.5)
        sell_ratio = strategy.get('sell_ratio', 0.5)
        buy_levels = strategy.get('buy_levels', 3)
        sell_levels = strategy.get('sell_levels', 3)
        aggressiveness = strategy.get('price_aggressiveness', 0.5)
        
        logger.debug(
            f"Strategy params: buy_ratio={buy_ratio}, sell_ratio={sell_ratio}, "
            f"buy_levels={buy_levels}, sell_levels={sell_levels}, "
            f"aggressiveness={aggressiveness}"
        )
        
        # 计算买卖大小
        buy_size = total_size * buy_ratio
        sell_size = total_size * sell_ratio
        
        logger.debug(f"Calculated: buy_size={buy_size}, sell_size={sell_size}")
        
        # 计算基础价格
        spread = best_ask - best_bid
        buy_base_price = best_bid + (spread * (1 - aggressiveness))
        sell_base_price = best_ask - (spread * (1 - aggressiveness))
        
        buy_base_price = round_to_tick_size(buy_base_price, self.tick_size)
        sell_base_price = round_to_tick_size(sell_base_price, self.tick_size)
        
        logger.debug(
            f"Base prices: buy={buy_base_price}, sell={sell_base_price}"
        )
        
        # 分配买单
        if buy_size > 0:
            logger.debug("Creating buy allocation")
            buy_allocation = self.allocate_spread_order(
                token_id=token_id,
                side="BUY",
                total_size=buy_size,
                base_price=buy_base_price,
                num_levels=buy_levels
            )
            allocations.append(buy_allocation)
            logger.info(f"Buy allocation created: {len(buy_allocation.prices)} levels")
        
        # 分配卖单
        if sell_size > 0:
            logger.debug("Creating sell allocation")
            sell_allocation = self.allocate_spread_order(
                token_id=token_id,
                side="SELL",
                total_size=sell_size,
                base_price=sell_base_price,
                num_levels=sell_levels
            )
            allocations.append(sell_allocation)
            logger.info(f"Sell allocation created: {len(sell_allocation.prices)} levels")
        
        logger.info(f"Complex strategy allocation complete: {len(allocations)} allocations")
        
        return allocations
