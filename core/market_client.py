"""
市场客户端封装模块
提供高级市场操作接口
"""
import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
sys.path.append(str((Path(__file__).parent.parent.parent / "py-clob-client").absolute()))

from py_clob_client.client import ClobClient
from py_clob_client.clob_types import (
    OrderBookSummary,
    BalanceAllowanceParams,
    AssetType,
    OpenOrderParams,
    TradeParams
)

from ..utils.logger import log_function_call, log_api_call
from ..utils.helpers import safe_float_conversion


logger = logging.getLogger(__name__)


class MarketClient:
    """
    市场客户端封装
    提供市场信息、订单簿、余额等查询功能
    """
    
    def __init__(self, client: ClobClient):
        """
        初始化市场客户端
        
        Args:
            client: ClobClient实例
        """
        log_function_call(logger, "MarketClient.__init__")
        self.client = client
        logger.info(f"MarketClient initialized for address: {client.get_address()}")
    
    def get_orderbook(self, token_id: str) -> Optional[OrderBookSummary]:
        """
        获取订单簿
        
        Args:
            token_id: Token ID
            
        Returns:
            订单簿摘要，失败返回None
        """
        logger.info(f"Fetching orderbook for token: {token_id[:12]}...")
        
        try:
            orderbook = self.client.get_order_book(token_id)
            
            log_api_call(
                logger,
                method="GET",
                endpoint=f"/orderbook/{token_id}",
                response_data={"market": orderbook.market, "asset_id": orderbook.asset_id}
            )
            
            logger.info(
                f"Orderbook retrieved: "
                f"bids={len(orderbook.bids) if orderbook.bids else 0}, "
                f"asks={len(orderbook.asks) if orderbook.asks else 0}"
            )
            
            return orderbook
            
        except Exception as e:
            log_api_call(
                logger,
                method="GET",
                endpoint=f"/orderbook/{token_id}",
                error=e
            )
            return None
    
    def get_best_prices(self, token_id: str) -> Dict[str, Optional[float]]:
        """
        获取最佳买卖价格
        
        Args:
            token_id: Token ID
            
        Returns:
            包含best_bid和best_ask的字典
        """
        logger.info(f"Getting best prices for token: {token_id[:12]}...")
        
        orderbook = self.get_orderbook(token_id)
        
        if not orderbook:
            logger.warning(f"Failed to get orderbook for {token_id}")
            return {"best_bid": None, "best_ask": None}
        
        best_bid = None
        best_ask = None
        
        if orderbook.bids and len(orderbook.bids) > 0:
            best_bid = safe_float_conversion(orderbook.bids[0].price)
            logger.debug(f"Best bid: {best_bid}")
        
        if orderbook.asks and len(orderbook.asks) > 0:
            best_ask = safe_float_conversion(orderbook.asks[0].price)
            logger.debug(f"Best ask: {best_ask}")
        
        logger.info(f"Best prices: bid={best_bid}, ask={best_ask}")
        
        return {"best_bid": best_bid, "best_ask": best_ask}
    
    def get_spread(self, token_id: str) -> Optional[float]:
        """
        获取价差
        
        Args:
            token_id: Token ID
            
        Returns:
            价差，失败返回None
        """
        logger.info(f"Calculating spread for token: {token_id[:12]}...")
        
        try:
            # 尝试使用API的spread端点
            spread_data = self.client.get_spread(token_id)
            
            if spread_data:
                spread = safe_float_conversion(spread_data)
                logger.info(f"Spread from API: {spread}")
                return spread
                
        except Exception as e:
            logger.warning(f"Failed to get spread from API: {e}")
        
        # 退回到手动计算
        prices = self.get_best_prices(token_id)
        
        if prices["best_bid"] is None or prices["best_ask"] is None:
            logger.warning("Cannot calculate spread: missing bid or ask")
            return None
        
        spread = prices["best_ask"] - prices["best_bid"]
        logger.info(f"Calculated spread: {spread}")
        
        return spread
    
    def get_market_info(self, condition_id: str) -> Optional[Dict[str, Any]]:
        """
        获取市场信息
        
        Args:
            condition_id: 市场条件ID
            
        Returns:
            市场信息字典，失败返回None
        """
        logger.info(f"Fetching market info for condition: {condition_id[:12]}...")
        
        try:
            market_data = self.client.get_market(condition_id)
            
            log_api_call(
                logger,
                method="GET",
                endpoint=f"/market/{condition_id}",
                response_data=market_data
            )
            
            logger.info(f"Market info retrieved for {condition_id}")
            return market_data
            
        except Exception as e:
            log_api_call(
                logger,
                method="GET",
                endpoint=f"/market/{condition_id}",
                error=e
            )
            return None
    
    def get_balance(
        self,
        asset_type: AssetType = AssetType.COLLATERAL,
        token_id: Optional[str] = None
    ) -> Optional[Dict[str, float]]:
        """
        获取余额和授权额度
        
        Args:
            asset_type: 资产类型（COLLATERAL或CONDITIONAL）
            token_id: Token ID（条件代币需要）
            
        Returns:
            包含balance和allowance的字典，失败返回None
        """
        logger.info(
            f"Fetching balance for asset_type={asset_type}, "
            f"token_id={token_id[:12] if token_id else 'N/A'}..."
        )
        
        try:
            params = BalanceAllowanceParams(
                asset_type=asset_type,
                token_id=token_id
            )
            
            balance_data = self.client.get_balance_allowance(params=params)
            
            log_api_call(
                logger,
                method="GET",
                endpoint="/balance",
                request_data={"asset_type": asset_type, "token_id": token_id},
                response_data=balance_data
            )
            
            balance = safe_float_conversion(balance_data.get('balance', 0))
            allowance = safe_float_conversion(balance_data.get('allowance', 0))
            
            logger.info(f"Balance: {balance}, Allowance: {allowance}")
            
            return {
                "balance": balance,
                "allowance": allowance
            }
            
        except Exception as e:
            log_api_call(
                logger,
                method="GET",
                endpoint="/balance",
                request_data={"asset_type": asset_type, "token_id": token_id},
                error=e
            )
            return None
    
    def get_open_orders(
        self,
        market: Optional[str] = None,
        asset_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取当前持仓订单
        
        Args:
            market: 市场ID（可选）
            asset_id: 资产ID（可选）
            
        Returns:
            订单列表
        """
        logger.info(
            f"Fetching open orders: "
            f"market={market[:12] if market else 'all'}..., "
            f"asset_id={asset_id[:12] if asset_id else 'all'}..."
        )
        
        try:
            params = OpenOrderParams(
                market=market,
                asset_id=asset_id
            )
            
            orders = self.client.get_orders(params=params)
            
            log_api_call(
                logger,
                method="GET",
                endpoint="/orders",
                request_data={"market": market, "asset_id": asset_id},
                response_data={"count": len(orders)}
            )
            
            logger.info(f"Retrieved {len(orders)} open orders")
            
            return orders
            
        except Exception as e:
            log_api_call(
                logger,
                method="GET",
                endpoint="/orders",
                request_data={"market": market, "asset_id": asset_id},
                error=e
            )
            return []
    
    def get_trade_history(
        self,
        market: Optional[str] = None,
        asset_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取交易历史
        
        Args:
            market: 市场ID（可选）
            asset_id: 资产ID（可选）
            
        Returns:
            交易历史列表
        """
        logger.info(
            f"Fetching trade history: "
            f"market={market[:12] if market else 'all'}..., "
            f"asset_id={asset_id[:12] if asset_id else 'all'}..."
        )
        
        try:
            params = TradeParams(
                market=market,
                asset_id=asset_id
            )
            
            trades = self.client.get_trades(params=params)
            
            log_api_call(
                logger,
                method="GET",
                endpoint="/trades",
                request_data={"market": market, "asset_id": asset_id},
                response_data={"count": len(trades)}
            )
            
            logger.info(f"Retrieved {len(trades)} trades")
            
            return trades
            
        except Exception as e:
            log_api_call(
                logger,
                method="GET",
                endpoint="/trades",
                request_data={"market": market, "asset_id": asset_id},
                error=e
            )
            return []
    
    def get_tick_size(self, token_id: str) -> Optional[str]:
        """
        获取市场的价格精度
        
        Args:
            token_id: Token ID
            
        Returns:
            价格精度，失败返回None
        """
        logger.info(f"Getting tick size for token: {token_id[:12]}...")
        
        try:
            tick_size = self.client.get_tick_size(token_id)
            logger.info(f"Tick size: {tick_size}")
            return tick_size
            
        except Exception as e:
            logger.error(f"Failed to get tick size: {e}", exc_info=True)
            return None
