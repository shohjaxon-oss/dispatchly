"""Unit tests for Profit Calculator Service and API (Step 06)."""

from __future__ import annotations

import pytest
from app.services.calculator.service import ProfitCalculatorService


@pytest.fixture
def calculator_service():
    return ProfitCalculatorService()


def test_profit_calculator_exact_calculation(calculator_service):
    # gross: 2500, loaded: 1000, deadhead: 100 -> total: 1100
    # diesel: 3.80, mpg: 6.5, other_cpm: 0.45
    # fuel gallons = 1100 / 6.5 = 169.230769...
    # fuel cost = 169.230769... * 3.80 = 643.0769... -> 643.08
    # other cost = 1100 * 0.45 = 495.00
    # total cost = 1138.08
    # net profit = 2500 - 1138.08 = 1361.92
    # margin = 1361.92 / 2500 = 54.48%
    # gross_rpm = 2500 / 1000 = 2.50
    # all_in_rpm = 2500 / 1100 = 2.27
    # net_rpm = 1361.92 / 1100 = 1.24
    res = calculator_service.calculate(
        gross_rate_usd=2500.0,
        loaded_miles=1000,
        deadhead_miles=100,
        diesel_price_per_gal=3.80,
        truck_mpg=6.5,
        other_cost_per_mile=0.45,
        target_min_rpm=2.10,
        target_margin_pct=15.0,
    )

    assert res.gross_rpm == 2.50
    assert res.all_in_rpm == 2.27
    assert res.total_miles == 1100
    assert res.est_fuel_cost == 643.08
    assert res.est_other_cost == 495.00
    assert res.total_cost == 1138.08
    assert res.net_profit == 1361.92
    assert res.net_rpm == 1.24
    assert res.margin_pct == 54.5
    assert "Meets target" in res.verdict
    assert "STRONG" not in res.verdict


def test_profit_calculator_monotonicity(calculator_service):
    base = calculator_service.calculate(
        gross_rate_usd=2000.0,
        loaded_miles=1000,
        deadhead_miles=50,
        diesel_price_per_gal=3.50,
    )
    higher_rate = calculator_service.calculate(
        gross_rate_usd=2500.0,
        loaded_miles=1000,
        deadhead_miles=50,
        diesel_price_per_gal=3.50,
    )
    higher_deadhead = calculator_service.calculate(
        gross_rate_usd=2000.0,
        loaded_miles=1000,
        deadhead_miles=200,
        diesel_price_per_gal=3.50,
    )

    assert higher_rate.net_profit > base.net_profit
    assert higher_rate.gross_rpm > base.gross_rpm
    assert higher_rate.margin_pct > base.margin_pct

    assert higher_deadhead.net_profit < base.net_profit
    assert higher_deadhead.all_in_rpm < base.all_in_rpm
    assert higher_deadhead.margin_pct < base.margin_pct


def test_profit_calculator_missing_rate_or_miles(calculator_service):
    res_no_rate = calculator_service.calculate(
        gross_rate_usd=None,
        loaded_miles=1000,
    )
    assert res_no_rate.gross_rpm is None
    assert res_no_rate.net_profit is None
    assert "missing" in res_no_rate.verdict.lower()

    res_no_miles = calculator_service.calculate(
        gross_rate_usd=2000.0,
        loaded_miles=None,
    )
    assert res_no_miles.total_miles is None
    assert res_no_miles.gross_rpm is None
    assert "missing" in res_no_miles.verdict.lower()


def test_profit_calculator_missing_fuel_price(calculator_service):
    res = calculator_service.calculate(
        gross_rate_usd=2000.0,
        loaded_miles=800,
        deadhead_miles=0,
        diesel_price_per_gal=None,
    )
    assert res.gross_rpm == 2.50
    assert res.est_fuel_cost is None
    assert res.total_cost is None
    assert res.net_profit is None
    assert "Diesel price unavailable" in res.verdict
