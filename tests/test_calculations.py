"""Tests for investment and TSMOM calculations."""
import pytest
from unittest.mock import Mock, patch
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from main import (
    calculate_investment_value,
    calculate_portfolio_rebalancing,
    get_usd_to_gbp_rate
)


class TestCurrencyConversion:
    """Tests for USD to GBP conversion."""

    @patch('main.yf.download')
    def test_get_usd_to_gbp_success(self, mock_download):
        """Test successful USD to GBP conversion."""
        # Mock forex data - simulate pandas DataFrame structure
        mock_close_series = Mock()
        mock_close_series.iloc = [1.27]  # GBP per USD

        mock_close_column = Mock()
        mock_close_column.__getitem__ = Mock(return_value=mock_close_series)

        mock_data = Mock()
        mock_data.__len__ = Mock(return_value=1)
        mock_data.__getitem__ = Mock(return_value=mock_close_column)

        mock_download.return_value = mock_data

        rate = get_usd_to_gbp_rate()

        # 1/1.27 ≈ 0.787
        assert 0.78 < rate < 0.80

    @patch('main.yf.download')
    def test_get_usd_to_gbp_fallback(self, mock_download):
        """Test fallback rate when fetch fails."""
        mock_download.side_effect = Exception("Network error")

        rate = get_usd_to_gbp_rate()
        assert rate == 0.79

    @patch('main.yf.download')
    def test_get_usd_to_gbp_empty_data(self, mock_download):
        """Test fallback when data is empty."""
        mock_data = Mock()
        mock_data.__len__ = Mock(return_value=0)

        mock_download.return_value = mock_data

        rate = get_usd_to_gbp_rate()
        assert rate == 0.79


class TestInvestmentCalculations:
    """Tests for investment value calculations."""

    @patch('main.get_investments')
    @patch('main.yf.download')
    def test_calculate_single_buy(self, mock_download, mock_get_investments):
        """Test calculation with single buy transaction."""
        # Mock investment data
        mock_get_investments.return_value = [
            (1000.0, "2024-01-01", "BUY")
        ]

        # Mock historical price - simulate DataFrame['Adj Close']['TICKER'].iloc[0]
        mock_series = Mock()
        mock_series.iloc = [10.0]

        mock_adj_close = Mock()
        mock_adj_close.__getitem__ = Mock(return_value=mock_series)

        mock_hist = Mock()
        mock_hist.empty = False
        mock_hist.__getitem__ = Mock(return_value=mock_adj_close)

        mock_download.return_value = mock_hist

        # Current price is £12
        result = calculate_investment_value("VUSA.L", 12.0)

        # Shares: 1000/10 = 100
        # Current value: 100 * 12 = 1200
        # Growth: 1200 - 1000 = 200 (20%)
        assert result["shares"] == 100.0
        assert result["total_invested"] == 1000.0
        assert result["current_value"] == 1200.0
        assert result["growth_amount"] == 200.0
        assert result["growth_percent"] == 20.0

    @patch('main.get_investments')
    @patch('main.yf.download')
    def test_calculate_buy_and_sell(self, mock_download, mock_get_investments):
        """Test calculation with buy and sell transactions."""
        mock_get_investments.return_value = [
            (1000.0, "2024-01-01", "BUY"),
            (500.0, "2024-06-01", "SELL")
        ]

        # Mock historical prices
        def mock_download_side_effect(ticker, start, end, **kwargs):
            price = 10.0 if start == "2024-01-01" else 12.0

            mock_series = Mock()
            mock_series.iloc = [price]

            mock_adj_close = Mock()
            mock_adj_close.__getitem__ = Mock(return_value=mock_series)

            mock_data = Mock()
            mock_data.empty = False
            mock_data.__getitem__ = Mock(return_value=mock_adj_close)

            return mock_data

        mock_download.side_effect = mock_download_side_effect

        result = calculate_investment_value("VUSA.L", 15.0)

        # Buy: 1000/10 = 100 shares
        # Sell: 500/12 ≈ 41.67 shares
        # Remaining: 100 - 41.67 = 58.33 shares
        # Net invested: 1000 - 500 = 500
        # Current value: 58.33 * 15 = 875
        # Growth: 875 - 500 = 375 (75%)
        assert result["shares"] == pytest.approx(58.33, rel=0.01)
        assert result["total_invested"] == 500.0
        assert result["current_value"] == pytest.approx(875.0, rel=0.01)
        assert result["growth_percent"] == pytest.approx(75.0, rel=0.01)

    @patch('main.get_investments')
    def test_calculate_no_investments(self, mock_get_investments):
        """Test calculation with no investments."""
        mock_get_investments.return_value = []

        result = calculate_investment_value("VUSA.L", 100.0)

        assert result["shares"] == 0.0
        assert result["total_invested"] == 0.0
        assert result["current_value"] == 0.0
        assert result["growth_amount"] == 0.0
        assert result["growth_percent"] == 0.0


class TestTSMOMCalculations:
    """Tests for TSMOM strategy calculations."""

    def test_trending_up_signal(self):
        """Test TSMOM signal when price > MA."""
        # Price above MA should signal BUY/HOLD
        current_price = 110.0
        ma_200 = 100.0

        trending_up = current_price > ma_200
        assert trending_up is True

    def test_trending_down_signal(self):
        """Test TSMOM signal when price < MA."""
        # Price below MA should signal SELL/CASH
        current_price = 90.0
        ma_200 = 100.0

        trending_up = current_price > ma_200
        assert trending_up is False

    def test_percentage_difference_calculation(self):
        """Test percentage difference calculation."""
        current_price = 110.0
        ma_200 = 100.0

        pct_diff = ((current_price - ma_200) / ma_200) * 100

        assert pct_diff == 10.0

    def test_negative_percentage_difference(self):
        """Test negative percentage difference."""
        current_price = 90.0
        ma_200 = 100.0

        pct_diff = ((current_price - ma_200) / ma_200) * 100

        assert pct_diff == -10.0


class TestRebalancingCalculations:
    """Tests for portfolio rebalancing calculations."""

    @patch('main.fetch_asset_data')
    @patch('main.calculate_investment_value')
    @patch('main.portfolio')
    def test_equal_weight_allocation(self, mock_portfolio, mock_calc_inv, mock_fetch):
        """Test equal weight allocation among trending assets."""
        # Mock portfolio with 2 trending up assets
        mock_portfolio.items.return_value = [
            ("VUSA.L", {"name": "US Stocks", "type": "Fund"}),
            ("SGLN.L", {"name": "Gold", "type": "Fund"}),
        ]

        # Mock asset data - both trending up
        mock_fetch.side_effect = [
            {"trending_up": True, "price": 100.0, "pct_diff": 5.0},
            {"trending_up": True, "price": 50.0, "pct_diff": 3.0},
        ]

        # Mock investment values
        mock_calc_inv.side_effect = [
            {"current_value": 1000.0},  # VUSA.L
            {"current_value": 500.0},   # SGLN.L
        ]

        result = calculate_portfolio_rebalancing()

        # Total: 1500, Target per asset: 750
        assert result["total_value"] == 1500.0
        assert result["trending_count"] == 2
        assert result["target_per_asset"] == 750.0

    @patch('main.fetch_asset_data')
    @patch('main.calculate_investment_value')
    @patch('main.portfolio')
    def test_rebalancing_buy_recommendation(self, mock_portfolio, mock_calc_inv, mock_fetch):
        """Test BUY recommendation for underweight asset."""
        mock_portfolio.items.return_value = [
            ("VUSA.L", {"name": "US Stocks", "type": "Fund"}),
            ("SGLN.L", {"name": "Gold", "type": "Fund"}),
        ]

        mock_fetch.side_effect = [
            {"trending_up": True, "price": 100.0, "pct_diff": 5.0},
            {"trending_up": True, "price": 50.0, "pct_diff": 3.0},
        ]

        # VUSA overweight, SGLN underweight
        mock_calc_inv.side_effect = [
            {"current_value": 1200.0},  # VUSA.L
            {"current_value": 300.0},   # SGLN.L (underweight)
        ]

        result = calculate_portfolio_rebalancing()

        # Find SGLN recommendation
        sgln_rec = next(r for r in result["assets"] if r["ticker"] == "SGLN.L")

        # Target: 750, Current: 300, Should BUY 450
        assert sgln_rec["action"] == "BUY"
        assert sgln_rec["action_amount"] == pytest.approx(450.0, rel=0.01)

    @patch('main.fetch_asset_data')
    @patch('main.calculate_investment_value')
    @patch('main.portfolio')
    def test_rebalancing_sell_recommendation(self, mock_portfolio, mock_calc_inv, mock_fetch):
        """Test SELL recommendation for downtrending asset."""
        mock_portfolio.items.return_value = [
            ("VUSA.L", {"name": "US Stocks", "type": "Fund"}),
        ]

        # Asset trending down
        mock_fetch.return_value = {"trending_up": False, "price": 100.0, "pct_diff": -5.0}
        mock_calc_inv.return_value = {"current_value": 1000.0}

        result = calculate_portfolio_rebalancing()

        rec = result["assets"][0]

        # Should recommend selling all
        assert rec["action"] == "SELL"
        assert rec["target_value"] == 0.0
        assert rec["action_amount"] == -1000.0

    @patch('main.fetch_asset_data')
    @patch('main.calculate_investment_value')
    @patch('main.portfolio')
    def test_no_trending_assets(self, mock_portfolio, mock_calc_inv, mock_fetch):
        """Test behavior when no assets are trending up."""
        mock_portfolio.items.return_value = [
            ("VUSA.L", {"name": "US Stocks", "type": "Fund"}),
        ]

        # Asset trending down
        mock_fetch.return_value = {"trending_up": False, "price": 100.0, "pct_diff": -5.0}
        mock_calc_inv.return_value = {"current_value": 1000.0}

        result = calculate_portfolio_rebalancing()

        assert result["trending_count"] == 0
        assert result["target_per_asset"] == 0.0
        assert result["rebalancing_needed"] is True


class TestGrowthCalculations:
    """Tests for growth percentage calculations."""

    def test_positive_growth(self):
        """Test positive growth calculation."""
        current_value = 1200.0
        invested = 1000.0

        growth_amount = current_value - invested
        growth_percent = (growth_amount / invested * 100)

        assert growth_amount == 200.0
        assert growth_percent == 20.0

    def test_negative_growth(self):
        """Test negative growth calculation."""
        current_value = 800.0
        invested = 1000.0

        growth_amount = current_value - invested
        growth_percent = (growth_amount / invested * 100)

        assert growth_amount == -200.0
        assert growth_percent == -20.0

    def test_zero_growth(self):
        """Test zero growth."""
        current_value = 1000.0
        invested = 1000.0

        growth_amount = current_value - invested
        growth_percent = (growth_amount / invested * 100)

        assert growth_amount == 0.0
        assert growth_percent == 0.0

    def test_growth_with_zero_invested(self):
        """Test growth calculation with zero invested."""
        current_value = 0.0
        invested = 0.0

        growth_percent = (0 / invested * 100) if invested > 0 else 0.0

        assert growth_percent == 0.0
