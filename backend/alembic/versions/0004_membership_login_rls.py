"""Allow pre-tenant membership SELECT during login via app.user_id while keeping writes tenant-isolated."""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0004_membership_login_rls"
down_revision: str | None = "0003_steps04_08_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation_membership ON membership;")
    op.execute(
        """
        CREATE POLICY tenant_isolation_membership_select ON membership
            FOR SELECT
            USING (
                organization_id = NULLIF(current_setting('app.org_id', true), '')::uuid
                OR user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
            );
        """
    )
    op.execute(
        """
        CREATE POLICY tenant_isolation_membership_write ON membership
            FOR ALL
            USING (organization_id = NULLIF(current_setting('app.org_id', true), '')::uuid)
            WITH CHECK (organization_id = NULLIF(current_setting('app.org_id', true), '')::uuid);
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation_membership_write ON membership;")
    op.execute("DROP POLICY IF EXISTS tenant_isolation_membership_select ON membership;")
    op.execute(
        """
        CREATE POLICY tenant_isolation_membership ON membership
            FOR ALL
            USING (organization_id = NULLIF(current_setting('app.org_id', true), '')::uuid)
            WITH CHECK (organization_id = NULLIF(current_setting('app.org_id', true), '')::uuid);
        """
    )
