from alembic import op
import sqlalchemy as sa

revision = "0002_shared_api_rate_limits"
down_revision = "0001_trip_ownership"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if "api_rate_limits" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table(
            "api_rate_limits",
            sa.Column("user_id", sa.String(length=255), nullable=False),
            sa.Column("bucket", sa.String(length=80), nullable=False),
            sa.Column("window_start", sa.Integer(), nullable=False),
            sa.Column("request_count", sa.Integer(), nullable=False),
            sa.PrimaryKeyConstraint("user_id", "bucket", "window_start"),
        )


def downgrade() -> None:
    if "api_rate_limits" in sa.inspect(op.get_bind()).get_table_names():
        op.drop_table("api_rate_limits")
