"""initial"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op
revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table("users", sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("email", sa.String(255), nullable=False), sa.Column("full_name", sa.String(255), nullable=False), sa.Column("hashed_password", sa.String(255)), sa.Column("oauth_provider", sa.String(64)), sa.Column("oauth_subject", sa.String(255)), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")))
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table("jobs", sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("owner_id", sa.Uuid(), sa.ForeignKey("users.id")), sa.Column("title", sa.String(255), nullable=False), sa.Column("description", sa.Text(), nullable=False), sa.Column("required_skills", sa.Text(), nullable=False), sa.Column("status", sa.String(32), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")))
    op.create_table("candidates", sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("email", sa.String(255), nullable=False), sa.Column("full_name", sa.String(255), nullable=False), sa.Column("resume_key", sa.String(512)), sa.Column("resume_text", sa.Text(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")))
    op.create_table("applications", sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("job_id", sa.Uuid(), sa.ForeignKey("jobs.id")), sa.Column("candidate_id", sa.Uuid(), sa.ForeignKey("candidates.id")), sa.Column("status", sa.String(32), nullable=False), sa.Column("rank_score", sa.Float()), sa.Column("rank_rationale", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")))
    op.create_table("interviews", sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("application_id", sa.Uuid(), sa.ForeignKey("applications.id"), unique=True), sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=False), sa.Column("status", sa.String(32), nullable=False))
    op.create_table("funnel_events", sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("job_id", sa.Uuid(), sa.ForeignKey("jobs.id")), sa.Column("stage", sa.String(64), nullable=False), sa.Column("count", sa.Integer(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")))

def downgrade() -> None:
    for t in ["funnel_events", "interviews", "applications", "candidates", "jobs", "users"]:
        op.drop_table(t)
