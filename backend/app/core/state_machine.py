"""Pure Load State Machine.

Enforces valid status transitions, transition guards, and supervisor-only reverse transitions.
"""

from __future__ import annotations

import uuid

VALID_STATUSES: tuple[str, ...] = (
    "new",
    "negotiating",
    "booked",
    "picked_up",
    "in_transit",
    "delivered",
    "invoiced",
    "paid",
    "problem",
    "cancelled",
)

FORWARD_FLOW: dict[str, str] = {
    "new": "negotiating",
    "negotiating": "booked",
    "booked": "picked_up",
    "picked_up": "in_transit",
    "in_transit": "delivered",
    "delivered": "invoiced",
    "invoiced": "paid",
}

REVERSE_FLOW: dict[str, str] = {v: k for k, v in FORWARD_FLOW.items()}

TERMINAL_STATUSES: set[str] = {"paid", "cancelled"}

SUPERVISOR_ROLES: set[str] = {"admin", "owner", "superuser"}


class InvalidTransitionError(Exception):
    """Raised when a status transition is disallowed by state machine rules or guards."""

    def __init__(self, current_status: str, target_status: str, detail: str) -> None:
        self.current_status = current_status
        self.target_status = target_status
        self.detail = detail
        super().__init__(
            f"Cannot transition from '{current_status}' to '{target_status}': {detail}"
        )


class LoadStateMachine:
    """Pure domain state machine for load lifecycle transitions."""

    @classmethod
    def get_allowed_transitions(
        cls,
        current_status: str,
        *,
        user_role: str = "dispatcher",
        previous_status: str | None = None,
    ) -> list[str]:
        """Return the list of reachable target statuses from current_status."""
        if current_status in TERMINAL_STATUSES:
            return []

        allowed: list[str] = []

        # Forward transition
        if current_status in FORWARD_FLOW:
            allowed.append(FORWARD_FLOW[current_status])

        # Problem state
        if current_status != "problem":
            allowed.append("problem")
        else:
            if previous_status and previous_status in FORWARD_FLOW:
                allowed.append(previous_status)
            allowed.append("cancelled")

        # Cancellation (allowed prior to delivery)
        if current_status in {"new", "negotiating", "booked", "problem"}:
            if "cancelled" not in allowed:
                allowed.append("cancelled")

        # Reverse transition for supervisor roles
        if user_role in SUPERVISOR_ROLES and current_status in REVERSE_FLOW:
            rev = REVERSE_FLOW[current_status]
            if rev not in allowed:
                allowed.append(rev)

        return allowed

    @classmethod
    def validate_transition(
        cls,
        current_status: str,
        target_status: str,
        *,
        carrier_id: uuid.UUID | str | None = None,
        linehaul_amount: float | None = None,
        has_active_assignment: bool = False,
        has_required_documents: bool = True,
        user_role: str = "dispatcher",
        reason: str | None = None,
        previous_status: str | None = None,
    ) -> None:
        """Validate whether a transition is permitted and all guard requirements are met."""
        if current_status not in VALID_STATUSES:
            raise InvalidTransitionError(
                current_status, target_status, f"Current status '{current_status}' is unknown"
            )

        if target_status not in VALID_STATUSES:
            raise InvalidTransitionError(
                current_status, target_status, f"Target status '{target_status}' is unknown"
            )

        if current_status == target_status:
            raise InvalidTransitionError(
                current_status, target_status, "Load is already in this status"
            )

        if current_status in TERMINAL_STATUSES:
            raise InvalidTransitionError(
                current_status,
                target_status,
                f"Status '{current_status}' is terminal and cannot be changed",
            )

        # 1. Moving to problem
        if target_status == "problem":
            return

        # 2. Resuming from problem
        if current_status == "problem":
            if target_status == "cancelled":
                return
            if previous_status and target_status == previous_status:
                return
            if target_status in {"new", "negotiating", "booked"}:
                return
            detail_msg = (
                f"Cannot resume from problem to '{target_status}'; "
                f"expected previous status '{previous_status}' or 'cancelled'"
            )
            raise InvalidTransitionError(current_status, target_status, detail_msg)

        # 3. Cancellation
        if target_status == "cancelled":
            if current_status in {"picked_up", "in_transit", "delivered", "invoiced", "paid"}:
                detail_msg = (
                    f"Loads in '{current_status}' cannot be cancelled; "
                    "dispute or complete delivery instead"
                )
                raise InvalidTransitionError(current_status, target_status, detail_msg)
            return

        # 4. Reverse transition check
        is_reverse = REVERSE_FLOW.get(current_status) == target_status
        if is_reverse:
            if user_role not in SUPERVISOR_ROLES:
                detail_msg = (
                    f"Reverse transition from '{current_status}' to '{target_status}' "
                    "requires supervisor role (admin/owner/superuser)"
                )
                raise InvalidTransitionError(current_status, target_status, detail_msg)
            if not reason or len(reason.strip()) < 5:
                raise InvalidTransitionError(
                    current_status,
                    target_status,
                    "Reverse transitions require an audit reason of at least 5 characters",
                )
            return

        # 5. Normal Forward Transition Check
        expected_forward = FORWARD_FLOW.get(current_status)
        if target_status != expected_forward:
            raise InvalidTransitionError(
                current_status,
                target_status,
                f"Illegal transition path. Next expected status is '{expected_forward}'",
            )

        # 6. Guard Conditions
        if target_status == "booked":
            if not carrier_id:
                raise InvalidTransitionError(
                    current_status,
                    target_status,
                    "Cannot book load without an assigned carrier client",
                )
            if linehaul_amount is None or linehaul_amount <= 0:
                raise InvalidTransitionError(
                    current_status,
                    target_status,
                    "Cannot book load without an approved linehaul rate item > $0.00",
                )

        if target_status == "picked_up":
            if not has_active_assignment:
                raise InvalidTransitionError(
                    current_status,
                    target_status,
                    "Cannot mark load as picked_up without an active driver assignment",
                )

        if target_status == "invoiced":
            if not has_required_documents:
                raise InvalidTransitionError(
                    current_status,
                    target_status,
                    "Cannot mark load as invoiced without required confirmed documents (confirmed BOL and POD required)",
                )
