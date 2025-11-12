"""
基础功能测试脚本
测试系统各模块的基本功能（不需要实际的API凭证）
"""
import sys
from pathlib import Path

# 添加路径
sys.path.append(str(Path(__file__).parent))

print("\n" + "=" * 60)
print("Polymarket多钱包协同下注系统 - 基础功能测试")
print("=" * 60 + "\n")


def test_wallet_config():
    """测试钱包配置"""
    print("测试1: 钱包配置模块")
    print("-" * 40)
    
    try:
        from config.wallet_config import WalletConfig
        
        # 测试助记词生成
        wallet_config = WalletConfig()
        mnemonic = wallet_config.generate_mnemonic()
        print(f"✓ 助记词生成成功 ({len(mnemonic.split())} 个单词)")
        
        # 测试钱包派生
        wallets = wallet_config.derive_wallets_from_mnemonic(count=3)
        print(f"✓ 从助记词派生了 {len(wallets)} 个钱包")
        
        for idx, wallet in enumerate(wallets):
            print(f"  钱包 {idx}: {wallet.address}")
        
        print("✓ 测试1通过\n")
        return True
        
    except Exception as e:
        print(f"✗ 测试1失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_trading_config():
    """测试交易配置"""
    print("测试2: 交易配置模块")
    print("-" * 40)
    
    try:
        from config.trading_config import TradingConfig, PolymarketConfig, OrderConfig
        
        # 创建配置
        config = TradingConfig(
            polymarket_config=PolymarketConfig(
                host="https://clob.polymarket.com",
                chain_id=137
            ),
            order_config=OrderConfig(
                min_order_size=0.1
            )
        )
        
        print(f"✓ 配置创建成功")
        print(f"  Host: {config.polymarket.host}")
        print(f"  Chain ID: {config.polymarket.chain_id}")
        
        # 验证配置
        is_valid = config.validate()
        print(f"✓ 配置验证: {'通过' if is_valid else '失败'}")
        
        # 测试保存和加载
        config.save_to_yaml("test_config.yaml")
        print(f"✓ 配置已保存到 test_config.yaml")
        
        loaded_config = TradingConfig.from_yaml("test_config.yaml")
        print(f"✓ 配置已从文件加载")
        
        print("✓ 测试2通过\n")
        return True
        
    except Exception as e:
        print(f"✗ 测试2失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_spread_analyzer():
    """测试价差分析器"""
    print("测试3: 价差分析模块")
    print("-" * 40)
    
    try:
        from strategy.spread_analyzer import SpreadAnalyzer
        
        analyzer = SpreadAnalyzer()
        
        # 测试价差分析
        analysis = analyzer.analyze(
            best_bid=0.45,
            best_ask=0.55,
            tick_size="0.01"
        )
        
        if analysis:
            print(f"✓ 价差分析成功")
            print(f"  Spread: {analysis.spread}")
            print(f"  Mid price: {analysis.mid_price}")
            print(f"  建议买价: {analysis.suggested_buy_price}")
            print(f"  建议卖价: {analysis.suggested_sell_price}")
        else:
            print(f"✗ 价差分析失败")
            return False
        
        # 测试价格档位生成
        prices = analyzer.generate_price_levels(
            base_price=0.50,
            tick_size="0.01",
            num_levels=5,
            direction="both"
        )
        
        print(f"✓ 生成了 {len(prices)} 个价格档位: {prices}")
        
        print("✓ 测试3通过\n")
        return True
        
    except Exception as e:
        print(f"✗ 测试3失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_order_splitter():
    """测试订单拆分器"""
    print("测试4: 订单拆分模块")
    print("-" * 40)
    
    try:
        from config.wallet_config import WalletConfig
        from strategy.order_splitter import OrderSplitter
        
        # 创建测试钱包
        wallet_config = WalletConfig()
        mnemonic = wallet_config.generate_mnemonic()
        wallets = wallet_config.derive_wallets_from_mnemonic(count=5)
        
        # 创建拆分器
        splitter = OrderSplitter(enable_random=True)
        
        # 测试单价格拆分
        order_parts = splitter.split_order(
            total_size=1000.0,
            price=0.50,
            side="BUY",
            wallets=wallets
        )
        
        print(f"✓ 订单拆分成功: {len(order_parts)} 个部分")
        
        total_check = sum(part.size for part in order_parts)
        print(f"  总大小验证: {total_check} (原始: 1000.0)")
        
        for idx, part in enumerate(order_parts[:3]):  # 只显示前3个
            print(f"  部分 {idx}: {part.size:.2f} shares @ {part.price}")
        
        if len(order_parts) > 3:
            print(f"  ... 还有 {len(order_parts) - 3} 个部分")
        
        # 测试多价格拆分
        multi_parts = splitter.split_order_with_multiple_prices(
            total_size=1000.0,
            prices=[0.48, 0.49, 0.50],
            side="BUY",
            wallets=wallets
        )
        
        print(f"✓ 多价格拆分成功: {len(multi_parts)} 个部分")
        
        print("✓ 测试4通过\n")
        return True
        
    except Exception as e:
        print(f"✗ 测试4失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_helpers():
    """测试辅助函数"""
    print("测试5: 辅助函数模块")
    print("-" * 40)
    
    try:
        from utils.helpers import (
            round_to_tick_size,
            validate_price,
            calculate_spread,
            split_amount_randomly
        )
        
        # 测试价格取整
        price = round_to_tick_size(0.456, "0.01")
        print(f"✓ 价格取整: 0.456 -> {price}")
        
        # 测试价格验证
        is_valid = validate_price(0.45, "0.01")
        print(f"✓ 价格验证: 0.45 with tick 0.01 = {is_valid}")
        
        # 测试价差计算
        spread = calculate_spread(0.45, 0.55)
        print(f"✓ 价差计算: {spread}")
        
        # 测试金额拆分
        amounts = split_amount_randomly(1000.0, 5, 10.0)
        print(f"✓ 随机拆分: {len(amounts)} 份")
        print(f"  总和验证: {sum(amounts):.2f} (原始: 1000.0)")
        print(f"  各份: {[f'{a:.2f}' for a in amounts]}")
        
        print("✓ 测试5通过\n")
        return True
        
    except Exception as e:
        print(f"✗ 测试5失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("\n开始运行测试套件...\n")
    
    results = {
        "钱包配置": test_wallet_config(),
        "交易配置": test_trading_config(),
        "价差分析": test_spread_analyzer(),
        "订单拆分": test_order_splitter(),
        "辅助函数": test_helpers(),
    }
    
    # 汇总结果
    print("=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    for test_name, passed in results.items():
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"{test_name:20s}: {status}")
    
    total = len(results)
    passed = sum(results.values())
    
    print("-" * 60)
    print(f"总计: {passed}/{total} 测试通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！系统基础功能正常。")
    else:
        print(f"\n⚠️  有 {total - passed} 个测试失败，请检查错误信息。")
    
    print("=" * 60 + "\n")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
