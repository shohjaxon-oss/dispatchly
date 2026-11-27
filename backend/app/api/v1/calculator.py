"""API router for Profit and Yield Calculator."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.db.session import get_session
from app.models.domain import Load
from app.schemas.calculator import ProfitCalculationRequest, ProfitCalculationResponse
from app.services.calculator.service import ProfitCalculatorService
from app.services.fuel.service import FuelPriceService
from app.services.routing.service import RoutingService

router = APIRouter(prefix="/calc", tags=["calculator"])
calc_service = ProfitCalculatorService()
routing_service = RoutingService()


@router.post("/profit", response_model=ProfitCalculationResponse, status_code=status.HTTP_200_OK)
async def calculate_load_profit(
    payload: ProfitCalculationRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> ProfitCalculationResponse:
    """Computes exact dispatch profit, net RPM, fuel cost, and tenant target comparison."""
    gross = payload.gross_rate_usd
    loaded_mi = payload.loaded_miles
    deadhead_mi = payload.deadhead_miles

    routing_source = "direct_input"

    # If load_id provided, load parameters from domain model
    if payload.load_id:
        load = await db.get(Load, payload.load_id)
        if load and load.organization_id == user.org_id:
            gross = gross if gross is not None else (float(load.target_rate) if load.target_rate else None)
            if loaded_mi is None:
                # Calculate from stops or use direct load miles
                stops = sorted(load.stops, key=lambda s: s.stop_sequence)
                if len(stops) >= 2:
                    origin = stops[0]
                    dest = stops[-1]
                    route_res = routing_service.calculate_route(
                        origin_city=origin.city,
                        origin_state=origin.state,
                        dest_city=dest.city,
                        dest_state=dest.state,
                    )
                    loaded_mi = route_res.loaded_miles
                    routing_source = route_res.source

    # Fuel price resolution
    fuel_service = FuelPriceService(tenant_override_price=payload.diesel_price_per_gal)
    fuel_rec = fuel_service.get_current_fuel_price()

    result = calc_service.calculate(
        gross_rate_usd=gross,
        loaded_miles=loaded_mi,
        deadhead_miles=deadhead_mi,
        diesel_price_per_gal=fuel_rec.price_per_gallon,
        truck_mpg=payload.truck_mpg,
        other_cost_per_mile=payload.other_cost_per_mile,
        target_min_rpm=payload.target_min_rpm,
        target_margin_pct=payload.target_margin_pct,
        fuel_source=fuel_rec.source,
        routing_source=routing_source,
    )

    return ProfitCalculationResponse(
        gross_rate_usd=result.gross_rate_usd,
        loaded_miles=result.loaded_miles,
        deadhead_miles=result.deadhead_miles,
        total_miles=result.total_miles,
        gross_rpm=result.gross_rpm,
        all_in_rpm=result.all_in_rpm,
        diesel_price_per_gal=result.diesel_price_per_gal,
        truck_mpg=result.truck_mpg,
        fuel_gallons=result.fuel_gallons,
        est_fuel_cost=result.est_fuel_cost,
        other_cost_per_mile=result.other_cost_per_mile,
        est_other_cost=result.est_other_cost,
        total_cost=result.total_cost,
        net_profit=result.net_profit,
        net_rpm=result.net_rpm,
        margin_pct=result.margin_pct,
        verdict=result.verdict,
        target_min_rpm=result.target_min_rpm,
        target_margin_pct=result.target_margin_pct,
        assumptions=result.assumptions,
    )
