"""Deterministic Profit and Net Yield Calculator (Step 06).

Computes commercial dispatch yield with Decimal precision, complete assumption provenance,
and objective comparison against tenant-configured targets.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any


@dataclass(frozen=True)
class ProfitResult:
    gross_rate_usd: float | None
    loaded_miles: int | None
    deadhead_miles: int
    total_miles: int | None
    gross_rpm: float | None
    all_in_rpm: float | None
    diesel_price_per_gal: float | None
    truck_mpg: float
    fuel_gallons: float | None
    est_fuel_cost: float | None
    other_cost_per_mile: float
    est_other_cost: float | None
    total_cost: float | None
    net_profit: float | None
    net_rpm: float | None
    margin_pct: float | None
    verdict: str
    target_min_rpm: float
    target_margin_pct: float
    assumptions: dict[str, Any]


class ProfitCalculatorService:
    """Calculates load profit strictly from verified inputs without fabricated estimates."""

    def calculate(
        self,
        gross_rate_usd: float | None,
        loaded_miles: int | None,
        deadhead_miles: int = 0,
        diesel_price_per_gal: float | None = None,
        truck_mpg: float = 6.5,
        other_cost_per_mile: float = 0.45,
        target_min_rpm: float = 2.10,
        target_margin_pct: float = 15.0,
        fuel_source: str = "us_eia_weekly_diesel",
        routing_source: str = "osrm_highway",
    ) -> ProfitResult:
        deadhead_miles = max(0, deadhead_miles)
        total_miles = (loaded_miles + deadhead_miles) if (loaded_miles is not None and loaded_miles > 0) else None

        # Guard: missing critical parameters
        if gross_rate_usd is None or loaded_miles is None or loaded_miles <= 0:
            return ProfitResult(
                gross_rate_usd=gross_rate_usd,
                loaded_miles=loaded_miles,
                deadhead_miles=deadhead_miles,
                total_miles=total_miles,
                gross_rpm=None,
                all_in_rpm=None,
                diesel_price_per_gal=diesel_price_per_gal,
                truck_mpg=truck_mpg,
                fuel_gallons=None,
                est_fuel_cost=None,
                other_cost_per_mile=other_cost_per_mile,
                est_other_cost=None,
                total_cost=None,
                net_profit=None,
                net_rpm=None,
                margin_pct=None,
                verdict="Cannot evaluate: missing rate or mileage inputs.",
                target_min_rpm=target_min_rpm,
                target_margin_pct=target_margin_pct,
                assumptions={
                    "fuel_source": fuel_source,
                    "routing_source": routing_source,
                    "truck_mpg": truck_mpg,
                    "other_cost_per_mile": other_cost_per_mile,
                },
            )

        d_gross = Decimal(str(gross_rate_usd))
        d_loaded = Decimal(str(loaded_miles))
        d_total = Decimal(str(total_miles))
        d_mpg = Decimal(str(truck_mpg))
        d_other_cpm = Decimal(str(other_cost_per_mile))

        d_gross_rpm = (d_gross / d_loaded).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        d_all_in_rpm = (d_gross / d_total).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        fuel_gallons = None
        est_fuel_cost = None
        total_cost = None
        net_profit = None
        net_rpm = None
        margin_pct = None

        if diesel_price_per_gal is not None and diesel_price_per_gal > 0:
            d_fuel_price = Decimal(str(diesel_price_per_gal))
            d_gallons_exact = d_total / d_mpg
            d_gallons = d_gallons_exact.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
            d_fuel_cost = (d_gallons_exact * d_fuel_price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            d_other_cost = (d_total * d_other_cpm).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            d_tot_cost = (d_fuel_cost + d_other_cost).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            d_net = (d_gross - d_tot_cost).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            d_net_rpm = (d_net / d_total).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            d_margin = ((d_net / d_gross) * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

            fuel_gallons = float(d_gallons)
            est_fuel_cost = float(d_fuel_cost)
            est_other_cost = float(d_other_cost)
            total_cost = float(d_tot_cost)
            net_profit = float(d_net)
            net_rpm = float(d_net_rpm)
            margin_pct = float(d_margin)
        else:
            est_other_cost = float((d_total * d_other_cpm).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

        # Objective target comparison verdict (never subjective labels like "STRONG DEAL")
        all_in_float = float(d_all_in_rpm)
        if all_in_float >= target_min_rpm:
            delta = round(all_in_float - target_min_rpm, 2)
            verdict = f"Meets target by +${delta:.2f}/mi (RPM ${all_in_float:.2f} >= ${target_min_rpm:.2f})"
        else:
            delta = round(target_min_rpm - all_in_float, 2)
            verdict = f"Below target by -${delta:.2f}/mi (RPM ${all_in_float:.2f} < ${target_min_rpm:.2f})"

        if diesel_price_per_gal is None:
            verdict = f"Diesel price unavailable. {verdict}"

        return ProfitResult(
            gross_rate_usd=float(d_gross),
            loaded_miles=loaded_miles,
            deadhead_miles=deadhead_miles,
            total_miles=total_miles,
            gross_rpm=float(d_gross_rpm),
            all_in_rpm=float(d_all_in_rpm),
            diesel_price_per_gal=diesel_price_per_gal,
            truck_mpg=truck_mpg,
            fuel_gallons=fuel_gallons,
            est_fuel_cost=est_fuel_cost,
            other_cost_per_mile=other_cost_per_mile,
            est_other_cost=est_other_cost,
            total_cost=total_cost,
            net_profit=net_profit,
            net_rpm=net_rpm,
            margin_pct=margin_pct,
            verdict=verdict,
            target_min_rpm=target_min_rpm,
            target_margin_pct=target_margin_pct,
            assumptions={
                "fuel_source": fuel_source,
                "routing_source": routing_source,
                "truck_mpg": truck_mpg,
                "other_cost_per_mile": other_cost_per_mile,
            },
        )
