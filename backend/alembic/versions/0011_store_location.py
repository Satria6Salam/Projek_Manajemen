"""Lokasi toko (lat/lon + sumber) dan cache pencarian alamat.

Revision ID: 0011_store_location
Revises: 0010_ocr_learning
Create Date: 2026-11-29
"""
from alembic import op
import sqlalchemy as sa

revision = "0011_store_location"
down_revision = "0010_ocr_learning"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("receipts") as batch:
        batch.add_column(sa.Column("merchant_lat", sa.Float(), nullable=True))
        batch.add_column(sa.Column("merchant_lon", sa.Float(), nullable=True))
        batch.add_column(sa.Column("location_source", sa.String(length=20), nullable=True))
    op.create_table(
        "geocode_cache",
        sa.Column("query", sa.String(length=400), primary_key=True),
        sa.Column("lat", sa.Float(), nullable=True),
        sa.Column("lon", sa.Float(), nullable=True),
        sa.Column("display_name", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("geocode_cache")
    with op.batch_alter_table("receipts") as batch:
        batch.drop_column("location_source")
        batch.drop_column("merchant_lon")
        batch.drop_column("merchant_lat")
