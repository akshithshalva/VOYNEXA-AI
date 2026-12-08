from alembic import op
import sqlalchemy as sa

revision = "0001_trip_ownership"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if "trips" not in existing_tables:
        op.create_table(
            "trips",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.String(length=255), nullable=False, server_default="local"),
            sa.Column("request", sa.Text(), nullable=False),
            sa.Column("origin", sa.String(length=255), nullable=False),
            sa.Column("destination", sa.String(length=255), nullable=False),
            sa.Column("days", sa.Integer(), nullable=False),
            sa.Column("travelers", sa.Integer(), nullable=False),
            sa.Column("budget", sa.Float(), nullable=False),
            sa.Column("result_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
    elif "user_id" not in {column["name"] for column in inspector.get_columns("trips")}:
        op.add_column(
            "trips",
            sa.Column("user_id", sa.String(length=255), nullable=False, server_default="local"),
        )

    inspector = sa.inspect(bind)
    if "ix_trips_user_id" not in {index["name"] for index in inspector.get_indexes("trips")}:
        op.create_index("ix_trips_user_id", "trips", ["user_id"])

    if "fare_observations" not in existing_tables:
        op.create_table(
            "fare_observations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("origin", sa.String(length=255), nullable=False),
            sa.Column("destination", sa.String(length=255), nullable=False),
            sa.Column("departure_date", sa.String(length=32), nullable=False),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("amount", sa.Float(), nullable=False),
            sa.Column("currency", sa.String(length=8), nullable=False),
            sa.Column("provider", sa.String(length=80), nullable=False),
            sa.Column("travelers", sa.Integer(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "fare_observations" in inspector.get_table_names():
        op.drop_table("fare_observations")
    if "trips" in inspector.get_table_names():
        indexes = {index["name"] for index in inspector.get_indexes("trips")}
        if "ix_trips_user_id" in indexes:
            op.drop_index("ix_trips_user_id", table_name="trips")
        op.drop_table("trips")
