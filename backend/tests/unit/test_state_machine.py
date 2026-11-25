"""Property-based and unit tests for LoadStateMachine using Hypothesis."""

from __future__ import annotations

import uuid

import pytest
from app.core.state_machine import (
    TERMINAL_STATUSES,
    VALID_STATUSES,
    InvalidTransitionError,
    LoadStateMachine,
)
from hypothesis import given
from hypothesis import strategies as st

status_strategy = st.sampled_from(VALID_STATUSES)
role_strategy = st.sampled_from(["viewer", "dispatcher", "admin", "owner", "superuser"])


def test_terminal_statuses_have_no_allowed_transitions() -> None:
    for terminal in TERMINAL_STATUSES:
        allowed = LoadStateMachine.get_allowed_transitions(terminal, user_role="superuser")
        assert allowed == []
        with pytest.raises(InvalidTransitionError) as exc_info:
            LoadStateMachine.validate_transition(
                terminal, "new", user_role="superuser", reason="Override"
            )
        assert "terminal" in exc_info.value.detail


@given(current=status_strategy)
def test_self_transition_always_fails(current: str) -> None:
    with pytest.raises(InvalidTransitionError) as exc_info:
        LoadStateMachine.validate_transition(
            current,
            current,
            carrier_id=uuid.uuid4(),
            linehaul_amount=1000.0,
            has_active_assignment=True,
            user_role="superuser",
            reason="Self transition",
        )
    assert "already in this status" in exc_info.value.detail or "terminal" in exc_info.value.detail


@given(role=st.sampled_from(["viewer", "dispatcher"]))
def test_non_supervisor_cannot_reverse_transition(role: str) -> None:
    # Picked_up -> Booked
    with pytest.raises(InvalidTransitionError) as exc_info:
        LoadStateMachine.validate_transition(
            "picked_up",
            "booked",
            user_role=role,
            reason="Dispatcher trying to backtrack",
        )
    assert "requires supervisor role" in exc_info.value.detail


def test_supervisor_reverse_requires_valid_reason() -> None:
    # Without reason
    with pytest.raises(InvalidTransitionError) as exc_info:
        LoadStateMachine.validate_transition(
            "booked",
            "negotiating",
            user_role="admin",
            reason="",
        )
    assert "audit reason" in exc_info.value.detail

    # With valid reason -> passes
    LoadStateMachine.validate_transition(
        "booked",
        "negotiating",
        user_role="admin",
        reason="Rate renegotiation requested by shipper",
    )


def test_booked_guard_requires_carrier_and_linehaul() -> None:
    org_carrier_id = uuid.uuid4()

    # Missing carrier
    with pytest.raises(InvalidTransitionError) as exc_info:
        LoadStateMachine.validate_transition(
            "negotiating",
            "booked",
            carrier_id=None,
            linehaul_amount=2500.0,
            user_role="dispatcher",
        )
    assert "without an assigned carrier" in exc_info.value.detail

    # Missing linehaul amount
    with pytest.raises(InvalidTransitionError) as exc_info:
        LoadStateMachine.validate_transition(
            "negotiating",
            "booked",
            carrier_id=org_carrier_id,
            linehaul_amount=None,
            user_role="dispatcher",
        )
    assert "without an approved linehaul" in exc_info.value.detail

    # Zero or negative linehaul amount
    with pytest.raises(InvalidTransitionError) as exc_info:
        LoadStateMachine.validate_transition(
            "negotiating",
            "booked",
            carrier_id=org_carrier_id,
            linehaul_amount=0.0,
            user_role="dispatcher",
        )
    assert "without an approved linehaul" in exc_info.value.detail

    # Valid -> passes
    LoadStateMachine.validate_transition(
        "negotiating",
        "booked",
        carrier_id=org_carrier_id,
        linehaul_amount=2500.0,
        user_role="dispatcher",
    )


def test_picked_up_guard_requires_active_assignment() -> None:
    # Without assignment
    with pytest.raises(InvalidTransitionError) as exc_info:
        LoadStateMachine.validate_transition(
            "booked",
            "picked_up",
            has_active_assignment=False,
            user_role="dispatcher",
        )
    assert "without an active driver assignment" in exc_info.value.detail

    # With assignment -> passes
    LoadStateMachine.validate_transition(
        "booked",
        "picked_up",
        has_active_assignment=True,
        user_role="dispatcher",
    )


def test_full_happy_path_lifecycle() -> None:
    """Test standard sequential forward progression from new to paid."""
    carrier_id = uuid.uuid4()

    # new -> negotiating
    LoadStateMachine.validate_transition("new", "negotiating", user_role="dispatcher")
    # negotiating -> booked
    LoadStateMachine.validate_transition(
        "negotiating",
        "booked",
        carrier_id=carrier_id,
        linehaul_amount=3000.0,
        user_role="dispatcher",
    )
    # booked -> picked_up
    LoadStateMachine.validate_transition(
        "booked",
        "picked_up",
        has_active_assignment=True,
        user_role="dispatcher",
    )
    # picked_up -> in_transit
    LoadStateMachine.validate_transition("picked_up", "in_transit", user_role="dispatcher")
    # in_transit -> delivered
    LoadStateMachine.validate_transition("in_transit", "delivered", user_role="dispatcher")
    # delivered -> invoiced
    LoadStateMachine.validate_transition("delivered", "invoiced", user_role="dispatcher")
    # invoiced -> paid
    LoadStateMachine.validate_transition("invoiced", "paid", user_role="dispatcher")
