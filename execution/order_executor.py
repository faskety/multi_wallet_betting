"""
订单执行器模块
负责创建和发送订单
"""
import logging
import time
import sys
from pathlib import Path
from typing import Optional, Dict, Any
sys.path.append(str((Path(__file__).parent.parent.parent / "py-clob-client").absolute()))

from py_clob_client.client import ClobClient
from py_clob_client.clob_types import OrderArgs
from py_clob_client.order_builder.constants import BUY, SELL

from ..utils.logger import (
    log_function_call,
    log_order_info,
    log_execution_result
)
from ..utils.helpers import retry_with_backoff


logger = logging.getLogger(__name__)


class OrderExecutor:
    """
    订单执行器
    负责单个订单的创建和发送
    """
    
    def __init__(
        self,
        client: ClobClient,
        max_retries: int = 3,
        retry_delay: float = 1.0
    ):
        """
        初始化订单执行器
        
        Args:
            client: ClobClient实例
            max_retries: 最大重试次数
            retry_delay: 重试延迟（秒）
        """
        log_function_call(
            logger,
            "OrderExecutor.__init__",
            max_retries=max_retries,
            retry_delay=retry_delay
        )
        
        self.client = client
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.wallet_address = client.get_address()
        
        logger.info(
            f"OrderExecutor initialized for wallet {self.wallet_address}"
        )
    
    def create_limit_order(
        self,
        token_id: str,
        price: float,
        size: float,
        side: str,
        fee_rate_bps: int = 0,
        expiration: int = 0
    ) -> Optional[Any]:
        """
        创建限价单
        
        Args:
            token_id: Token ID
            price: 价格
            size: 数量
            side: 方向 ("BUY"/"SELL")
            fee_rate_bps: 费率（基点）
            expiration: 过期时间戳
            
        Returns:
            签名的订单对象，失败返回None
        """
        log_order_info(
            logger,
            order_type="LIMIT",
            token_id=token_id,
            price=price,
            size=size,
            side=side,
            wallet_address=self.wallet_address
        )
        
        try:
            order_args = OrderArgs(
                token_id=token_id,
                price=price,
                size=size,
                side=side,
                fee_rate_bps=fee_rate_bps,
                expiration=expiration
            )
            
            logger.debug(f"Creating order with args: {order_args}")
            
            signed_order = self.client.create_order(order_args)
            
            logger.info(
                f"Limit order created successfully: "
                f"{side} {size}@{price} for token {token_id[:12]}..."
            )
            
            return signed_order
            
        except Exception as e:
            logger.error(
                f"Failed to create limit order: {e}",
                exc_info=True
            )
            log_execution_result(
                logger,
                success=False,
                operation="Create limit order",
                error=e
            )
            return None
    
    def post_order(
        self,
        signed_order: Any,
        with_retry: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        发送订单
        
        Args:
            signed_order: 签名的订单对象
            with_retry: 是否启用重试
            
        Returns:
            订单响应，失败返回None
        """
        logger.info(f"Posting order for wallet {self.wallet_address}")
        
        def _post():
            logger.debug("Attempting to post order")
            return self.client.post_order(signed_order)
        
        try:
            if with_retry:
                logger.debug("Using retry mechanism")
                post_func = retry_with_backoff(
                    _post,
                    max_retries=self.max_retries,
                    initial_delay=self.retry_delay
                )
                response = post_func()
            else:
                logger.debug("Direct post without retry")
                response = _post()
            
            logger.info(f"Order posted successfully: {response}")
            
            log_execution_result(
                logger,
                success=True,
                operation="Post order",
                details=response
            )
            
            return response
            
        except Exception as e:
            logger.error(
                f"Failed to post order: {e}",
                exc_info=True
            )
            log_execution_result(
                logger,
                success=False,
                operation="Post order",
                error=e
            )
            return None
    
    def create_and_post_order(
        self,
        token_id: str,
        price: float,
        size: float,
        side: str,
        fee_rate_bps: int = 0,
        expiration: int = 0,
        with_retry: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        创建并发送订单（组合操作）
        
        Args:
            token_id: Token ID
            price: 价格
            size: 数量
            side: 方向 ("BUY"/"SELL")
            fee_rate_bps: 费率（基点）
            expiration: 过期时间戳
            with_retry: 是否启用重试
            
        Returns:
            订单响应，失败返回None
        """
        logger.info(
            f"Creating and posting order: {side} {size}@{price} "
            f"for {token_id[:12]}..."
        )
        
        # 创建订单
        signed_order = self.create_limit_order(
            token_id=token_id,
            price=price,
            size=size,
            side=side,
            fee_rate_bps=fee_rate_bps,
            expiration=expiration
        )
        
        if not signed_order:
            logger.error("Failed to create order, aborting post")
            return None
        
        logger.debug("Order created, proceeding to post")
        
        # 发送订单
        response = self.post_order(signed_order, with_retry=with_retry)
        
        if response:
            logger.info("Order created and posted successfully")
        else:
            logger.error("Order created but failed to post")
        
        return response
    
    def cancel_order(self, order_id: str) -> bool:
        """
        取消订单
        
        Args:
            order_id: 订单ID
            
        Returns:
            是否成功
        """
        logger.info(f"Cancelling order: {order_id}")
        
        try:
            response = self.client.cancel(order_id)
            
            logger.info(f"Order cancelled successfully: {order_id}")
            
            log_execution_result(
                logger,
                success=True,
                operation=f"Cancel order {order_id}",
                details=response
            )
            
            return True
            
        except Exception as e:
            logger.error(
                f"Failed to cancel order {order_id}: {e}",
                exc_info=True
            )
            log_execution_result(
                logger,
                success=False,
                operation=f"Cancel order {order_id}",
                error=e
            )
            return False
    
    def cancel_all_orders(self) -> bool:
        """
        取消所有订单
        
        Returns:
            是否成功
        """
        logger.info(f"Cancelling all orders for wallet {self.wallet_address}")
        
        try:
            response = self.client.cancel_all()
            
            logger.info("All orders cancelled successfully")
            
            log_execution_result(
                logger,
                success=True,
                operation="Cancel all orders",
                details=response
            )
            
            return True
            
        except Exception as e:
            logger.error(
                f"Failed to cancel all orders: {e}",
                exc_info=True
            )
            log_execution_result(
                logger,
                success=False,
                operation="Cancel all orders",
                error=e
            )
            return False
