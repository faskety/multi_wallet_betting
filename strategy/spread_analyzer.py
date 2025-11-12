"""
价差分析模块
分析订单簿价差并生成价格建议
"""
import logging
from typing import Optional, List, Tuple
from dataclasses import dataclass

from ..utils.logger import log_function_call
from ..utils.helpers import round_to_tick_size, calculate_spread


logger = logging.getLogger(__name__)


@dataclass
class SpreadAnalysis:
    """价差分析结果"""
    best_bid: float
    best_ask: float
    spread: float
    tick_size: str
    mid_price: float
    suggested_buy_price: float  # 建议买入价
    suggested_sell_price: float  # 建议卖出价
    
    def __post_init__(self):
        logger.debug(
            f"SpreadAnalysis created: "
            f"bid={self.best_bid}, ask={self.best_ask}, "
            f"spread={self.spread}, mid={self.mid_price}"
        )


class SpreadAnalyzer:
    """
    价差分析器
    分析订单簿价差并提供价格建议
    """
    
    def __init__(self):
        """初始化价差分析器"""
        log_function_call(logger, "SpreadAnalyzer.__init__")
        logger.info("SpreadAnalyzer initialized")
    
    def analyze(
        self,
        best_bid: Optional[float],
        best_ask: Optional[float],
        tick_size: str
    ) -> Optional[SpreadAnalysis]:
        """
        分析价差
        
        Args:
            best_bid: 最佳买价
            best_ask: 最佳卖价
            tick_size: 价格精度
            
        Returns:
            价差分析结果，失败返回None
        """
        logger.info(f"Analyzing spread: bid={best_bid}, ask={best_ask}, tick={tick_size}")
        
        if best_bid is None or best_ask is None:
            logger.warning("Cannot analyze spread: missing bid or ask price")
            return None
        
        if best_bid >= best_ask:
            logger.warning(f"Invalid price: bid ({best_bid}) >= ask ({best_ask})")
            return None
        
        # 计算价差
        spread = calculate_spread(best_bid, best_ask)
        logger.debug(f"Calculated spread: {spread}")
        
        # 计算中间价
        mid_price = (best_bid + best_ask) / 2
        mid_price = round_to_tick_size(mid_price, tick_size)
        logger.debug(f"Mid price: {mid_price}")
        
        # 生成建议价格（在买一和卖一之间）
        suggested_buy = self._suggest_buy_price(best_bid, best_ask, tick_size)
        suggested_sell = self._suggest_sell_price(best_bid, best_ask, tick_size)
        
        analysis = SpreadAnalysis(
            best_bid=best_bid,
            best_ask=best_ask,
            spread=spread,
            tick_size=tick_size,
            mid_price=mid_price,
            suggested_buy_price=suggested_buy,
            suggested_sell_price=suggested_sell
        )
        
        logger.info(
            f"Spread analysis complete: "
            f"suggested_buy={suggested_buy}, suggested_sell={suggested_sell}"
        )
        
        return analysis
    
    def _suggest_buy_price(
        self,
        best_bid: float,
        best_ask: float,
        tick_size: str
    ) -> float:
        """
        建议买入价格（略高于当前最佳买价，但低于卖价）
        
        Args:
            best_bid: 最佳买价
            best_ask: 最佳卖价
            tick_size: 价格精度
            
        Returns:
            建议买入价
        """
        logger.debug("Calculating suggested buy price")
        
        # 在买一基础上加一个tick_size
        tick_value = float(tick_size)
        suggested = best_bid + tick_value
        
        # 确保不超过卖价
        if suggested >= best_ask:
            # 如果加一个tick后超过卖价，则使用买价
            suggested = best_bid
            logger.debug(f"Suggested buy would exceed ask, using best_bid: {suggested}")
        else:
            suggested = round_to_tick_size(suggested, tick_size)
            logger.debug(f"Suggested buy price: {suggested}")
        
        return suggested
    
    def _suggest_sell_price(
        self,
        best_bid: float,
        best_ask: float,
        tick_size: str
    ) -> float:
        """
        建议卖出价格（略低于当前最佳卖价，但高于买价）
        
        Args:
            best_bid: 最佳买价
            best_ask: 最佳卖价
            tick_size: 价格精度
            
        Returns:
            建议卖出价
        """
        logger.debug("Calculating suggested sell price")
        
        # 在卖一基础上减一个tick_size
        tick_value = float(tick_size)
        suggested = best_ask - tick_value
        
        # 确保不低于买价
        if suggested <= best_bid:
            # 如果减一个tick后低于买价，则使用卖价
            suggested = best_ask
            logger.debug(f"Suggested sell would be below bid, using best_ask: {suggested}")
        else:
            suggested = round_to_tick_size(suggested, tick_size)
            logger.debug(f"Suggested sell price: {suggested}")
        
        return suggested
    
    def generate_price_levels(
        self,
        base_price: float,
        tick_size: str,
        num_levels: int,
        direction: str = "both"
    ) -> List[float]:
        """
        生成多个价格档位
        
        Args:
            base_price: 基础价格
            tick_size: 价格精度
            num_levels: 档位数量
            direction: 方向 ("up", "down", "both")
            
        Returns:
            价格档位列表
        """
        logger.info(
            f"Generating {num_levels} price levels from {base_price}, "
            f"direction={direction}, tick={tick_size}"
        )
        
        tick_value = float(tick_size)
        prices = []
        
        if direction == "both":
            # 上下各生成一半
            half = num_levels // 2
            for i in range(-half, half + (num_levels % 2)):
                price = base_price + (i * tick_value)
                price = round_to_tick_size(price, tick_size)
                
                # 确保价格在有效范围内
                if 0 < price < 1:
                    prices.append(price)
                    logger.debug(f"Price level {i}: {price}")
        
        elif direction == "up":
            # 只向上生成
            for i in range(num_levels):
                price = base_price + (i * tick_value)
                price = round_to_tick_size(price, tick_size)
                
                if price < 1:
                    prices.append(price)
                    logger.debug(f"Price level {i}: {price}")
                else:
                    logger.warning(f"Price {price} exceeds maximum, stopping")
                    break
        
        elif direction == "down":
            # 只向下生成
            for i in range(num_levels):
                price = base_price - (i * tick_value)
                price = round_to_tick_size(price, tick_size)
                
                if price > 0:
                    prices.append(price)
                    logger.debug(f"Price level {i}: {price}")
                else:
                    logger.warning(f"Price {price} below minimum, stopping")
                    break
        
        else:
            logger.error(f"Invalid direction: {direction}")
            raise ValueError(f"Invalid direction: {direction}")
        
        logger.info(f"Generated {len(prices)} valid price levels")
        return prices
    
    def calculate_optimal_entry_price(
        self,
        best_bid: float,
        best_ask: float,
        tick_size: str,
        side: str,
        aggressiveness: float = 0.5
    ) -> float:
        """
        计算最优入场价格
        
        Args:
            best_bid: 最佳买价
            best_ask: 最佳卖价
            tick_size: 价格精度
            side: 方向 ("BUY"/"SELL")
            aggressiveness: 激进程度 (0-1, 0=被动挂单, 1=主动吃单)
            
        Returns:
            最优入场价格
        """
        logger.info(
            f"Calculating optimal entry: side={side}, "
            f"aggressiveness={aggressiveness}"
        )
        
        if side.upper() == "BUY":
            # 买单：在买一和卖一之间
            price_range = best_ask - best_bid
            optimal_price = best_bid + (price_range * aggressiveness)
            optimal_price = round_to_tick_size(optimal_price, tick_size)
            
            logger.info(f"Optimal BUY price: {optimal_price}")
            return optimal_price
        
        elif side.upper() == "SELL":
            # 卖单：在买一和卖一之间
            price_range = best_ask - best_bid
            optimal_price = best_ask - (price_range * aggressiveness)
            optimal_price = round_to_tick_size(optimal_price, tick_size)
            
            logger.info(f"Optimal SELL price: {optimal_price}")
            return optimal_price
        
        else:
            logger.error(f"Invalid side: {side}")
            raise ValueError(f"Invalid side: {side}. Must be 'BUY' or 'SELL'")
