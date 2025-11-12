"""
批量交易器模块
负责多钱包的批量订单执行
"""
import logging
import time
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

from ..core.wallet_manager import WalletManager
from ..strategy.order_splitter import OrderPart
from .order_executor import OrderExecutor
from ..utils.logger import log_function_call, log_execution_result


logger = logging.getLogger(__name__)


class BatchTrader:
    """
    批量交易器
    协调多个钱包执行批量订单
    """
    
    def __init__(
        self,
        wallet_manager: WalletManager,
        max_workers: int = 10,
        order_interval: float = 0.5,
        max_retries: int = 3
    ):
        """
        初始化批量交易器
        
        Args:
            wallet_manager: 钱包管理器
            max_workers: 最大并发工作线程数
            order_interval: 订单间隔（秒）
            max_retries: 最大重试次数
        """
        log_function_call(
            logger,
            "BatchTrader.__init__",
            max_workers=max_workers,
            order_interval=order_interval,
            max_retries=max_retries
        )
        
        self.wallet_manager = wallet_manager
        self.max_workers = max_workers
        self.order_interval = order_interval
        self.max_retries = max_retries
        
        logger.info(
            f"BatchTrader initialized: "
            f"max_workers={max_workers}, interval={order_interval}, "
            f"retries={max_retries}"
        )
    
    def execute_order_part(
        self,
        order_part: OrderPart,
        fee_rate_bps: int = 0,
        expiration: int = 0
    ) -> Dict[str, Any]:
        """
        执行单个订单部分
        
        Args:
            order_part: 订单部分
            fee_rate_bps: 费率（基点）
            expiration: 过期时间戳
            
        Returns:
            执行结果字典
        """
        wallet = order_part.wallet
        logger.info(
            f"Executing order part for wallet {wallet.address[:10]}...: "
            f"{order_part.side} {order_part.size}@{order_part.price}"
        )
        
        result = {
            "wallet": wallet.address,
            "success": False,
            "order_part": order_part,
            "response": None,
            "error": None
        }
        
        try:
            # 获取客户端
            client = self.wallet_manager.get_client(wallet, require_l2_auth=True)
            logger.debug(f"Client obtained for wallet {wallet.address[:10]}...")
            
            # 创建执行器
            executor = OrderExecutor(
                client=client,
                max_retries=self.max_retries
            )
            
            # 执行订单
            response = executor.create_and_post_order(
                token_id=order_part.wallet.address,  # 注意：这里应该传入实际的token_id
                price=order_part.price,
                size=order_part.size,
                side=order_part.side,
                fee_rate_bps=fee_rate_bps,
                expiration=expiration,
                with_retry=True
            )
            
            if response:
                result["success"] = True
                result["response"] = response
                logger.info(
                    f"Order part executed successfully for {wallet.address[:10]}..."
                )
            else:
                result["error"] = "Failed to post order"
                logger.error(
                    f"Order part execution failed for {wallet.address[:10]}..."
                )
            
        except Exception as e:
            result["error"] = str(e)
            logger.error(
                f"Exception during order execution for {wallet.address[:10]}...: {e}",
                exc_info=True
            )
        
        return result
    
    def execute_batch(
        self,
        order_parts: List[OrderPart],
        token_id: str,
        fee_rate_bps: int = 0,
        expiration: int = 0,
        use_threading: bool = True
    ) -> List[Dict[str, Any]]:
        """
        批量执行订单
        
        Args:
            order_parts: 订单部分列表
            token_id: Token ID
            fee_rate_bps: 费率（基点）
            expiration: 过期时间戳
            use_threading: 是否使用多线程
            
        Returns:
            执行结果列表
        """
        logger.info(
            f"Executing batch of {len(order_parts)} order parts, "
            f"token={token_id[:12]}..., threading={use_threading}"
        )
        
        results = []
        
        if use_threading and len(order_parts) > 1:
            logger.info(f"Using threading with max_workers={self.max_workers}")
            results = self._execute_batch_threaded(
                order_parts,
                token_id,
                fee_rate_bps,
                expiration
            )
        else:
            logger.info("Using sequential execution")
            results = self._execute_batch_sequential(
                order_parts,
                token_id,
                fee_rate_bps,
                expiration
            )
        
        # 统计结果
        successful = sum(1 for r in results if r["success"])
        failed = len(results) - successful
        
        logger.info(
            f"Batch execution complete: {successful} successful, {failed} failed"
        )
        
        log_execution_result(
            logger,
            success=(failed == 0),
            operation=f"Batch execution of {len(order_parts)} orders",
            details={"successful": successful, "failed": failed}
        )
        
        return results
    
    def _execute_batch_threaded(
        self,
        order_parts: List[OrderPart],
        token_id: str,
        fee_rate_bps: int,
        expiration: int
    ) -> List[Dict[str, Any]]:
        """
        使用多线程批量执行订单
        
        Args:
            order_parts: 订单部分列表
            token_id: Token ID
            fee_rate_bps: 费率（基点）
            expiration: 过期时间戳
            
        Returns:
            执行结果列表
        """
        logger.debug("Starting threaded batch execution")
        
        results = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_part = {}
            
            for idx, part in enumerate(order_parts):
                logger.debug(f"Submitting task {idx + 1}/{len(order_parts)}")
                
                # 修正：传入正确的token_id
                modified_part = OrderPart(
                    wallet=part.wallet,
                    price=part.price,
                    size=part.size,
                    side=part.side
                )
                
                future = executor.submit(
                    self._execute_with_delay,
                    modified_part,
                    token_id,
                    fee_rate_bps,
                    expiration,
                    idx
                )
                
                future_to_part[future] = part
            
            logger.debug(f"All {len(order_parts)} tasks submitted")
            
            # 收集结果
            for future in as_completed(future_to_part):
                part = future_to_part[future]
                try:
                    result = future.result()
                    results.append(result)
                    logger.debug(
                        f"Task completed for {part.wallet.address[:10]}...: "
                        f"success={result['success']}"
                    )
                except Exception as e:
                    logger.error(
                        f"Task failed for {part.wallet.address[:10]}...: {e}",
                        exc_info=True
                    )
                    results.append({
                        "wallet": part.wallet.address,
                        "success": False,
                        "order_part": part,
                        "response": None,
                        "error": str(e)
                    })
        
        logger.debug("Threaded batch execution complete")
        return results
    
    def _execute_batch_sequential(
        self,
        order_parts: List[OrderPart],
        token_id: str,
        fee_rate_bps: int,
        expiration: int
    ) -> List[Dict[str, Any]]:
        """
        顺序执行订单批次
        
        Args:
            order_parts: 订单部分列表
            token_id: Token ID
            fee_rate_bps: 费率（基点）
            expiration: 过期时间戳
            
        Returns:
            执行结果列表
        """
        logger.debug("Starting sequential batch execution")
        
        results = []
        
        for idx, part in enumerate(order_parts):
            logger.info(f"Executing order {idx + 1}/{len(order_parts)}")
            
            result = self._execute_single_order(
                part,
                token_id,
                fee_rate_bps,
                expiration
            )
            
            results.append(result)
            
            # 添加间隔
            if idx < len(order_parts) - 1 and self.order_interval > 0:
                logger.debug(f"Waiting {self.order_interval}s before next order")
                time.sleep(self.order_interval)
        
        logger.debug("Sequential batch execution complete")
        return results
    
    def _execute_with_delay(
        self,
        order_part: OrderPart,
        token_id: str,
        fee_rate_bps: int,
        expiration: int,
        index: int
    ) -> Dict[str, Any]:
        """
        带延迟的执行（用于线程池）
        
        Args:
            order_part: 订单部分
            token_id: Token ID
            fee_rate_bps: 费率（基点）
            expiration: 过期时间戳
            index: 索引（用于计算延迟）
            
        Returns:
            执行结果
        """
        # 根据索引添加延迟，避免同时发送
        delay = index * self.order_interval
        if delay > 0:
            logger.debug(f"Delaying {delay}s for order {index}")
            time.sleep(delay)
        
        return self._execute_single_order(
            order_part,
            token_id,
            fee_rate_bps,
            expiration
        )
    
    def _execute_single_order(
        self,
        order_part: OrderPart,
        token_id: str,
        fee_rate_bps: int,
        expiration: int
    ) -> Dict[str, Any]:
        """
        执行单个订单
        
        Args:
            order_part: 订单部分
            token_id: Token ID
            fee_rate_bps: 费率（基点）
            expiration: 过期时间戳
            
        Returns:
            执行结果
        """
        wallet = order_part.wallet
        result = {
            "wallet": wallet.address,
            "success": False,
            "order_part": order_part,
            "response": None,
            "error": None
        }
        
        try:
            client = self.wallet_manager.get_client(wallet, require_l2_auth=True)
            executor = OrderExecutor(client=client, max_retries=self.max_retries)
            
            response = executor.create_and_post_order(
                token_id=token_id,
                price=order_part.price,
                size=order_part.size,
                side=order_part.side,
                fee_rate_bps=fee_rate_bps,
                expiration=expiration
            )
            
            if response:
                result["success"] = True
                result["response"] = response
            else:
                result["error"] = "Failed to post order"
                
        except Exception as e:
            result["error"] = str(e)
            logger.error(f"Order execution error: {e}", exc_info=True)
        
        return result
