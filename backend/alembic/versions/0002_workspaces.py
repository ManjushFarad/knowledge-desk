from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_workspaces"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

LEGACY_WORKSPACE = "00000000-0000-0000-0000-000000000001"


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("username", sa.String(32), nullable=False),
        sa.Column("password_hash", sa.String(256), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=False)
    op.create_table(
        "workspaces",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_table(
        "workspace_collections",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workspace_id", "name", name="uq_workspace_collection_name"),
    )
    op.create_index("ix_workspace_collections_workspace_id", "workspace_collections", ["workspace_id"], unique=False)
    op.execute(f"INSERT INTO workspaces (id) VALUES ('{LEGACY_WORKSPACE}'::uuid)")
    op.add_column("documents", sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.execute(f"UPDATE documents SET workspace_id = '{LEGACY_WORKSPACE}'::uuid")
    op.alter_column("documents", "workspace_id", nullable=False)
    op.create_foreign_key("fk_documents_workspace_id", "documents", "workspaces", ["workspace_id"], ["id"], ondelete="CASCADE")
    op.drop_constraint("documents_file_hash_key", "documents", type_="unique")
    op.create_unique_constraint("uq_document_workspace_hash", "documents", ["workspace_id", "file_hash"])
    op.create_index("ix_documents_workspace_id", "documents", ["workspace_id"], unique=False)
    op.add_column("conversations", sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.execute(f"UPDATE conversations SET workspace_id = '{LEGACY_WORKSPACE}'::uuid")
    op.alter_column("conversations", "workspace_id", nullable=False)
    op.create_foreign_key("fk_conversations_workspace_id", "conversations", "workspaces", ["workspace_id"], ["id"], ondelete="CASCADE")
    op.create_index("ix_conversations_workspace_id", "conversations", ["workspace_id"], unique=False)
    op.execute("""
        INSERT INTO workspace_collections (workspace_id, name)
        SELECT DISTINCT workspace_id, collection_name FROM documents
        ON CONFLICT (workspace_id, name) DO NOTHING
    """)
    op.execute("""
        INSERT INTO workspace_collections (workspace_id, name)
        VALUES ('00000000-0000-0000-0000-000000000001', 'documents')
        ON CONFLICT (workspace_id, name) DO NOTHING
    """)


def downgrade() -> None:
    op.drop_index("ix_conversations_workspace_id", table_name="conversations")
    op.drop_constraint("fk_conversations_workspace_id", "conversations", type_="foreignkey")
    op.drop_column("conversations", "workspace_id")
    op.drop_index("ix_documents_workspace_id", table_name="documents")
    op.drop_constraint("uq_document_workspace_hash", "documents", type_="unique")
    op.create_unique_constraint("documents_file_hash_key", "documents", ["file_hash"])
    op.drop_constraint("fk_documents_workspace_id", "documents", type_="foreignkey")
    op.drop_column("documents", "workspace_id")
    op.drop_index("ix_workspace_collections_workspace_id", table_name="workspace_collections")
    op.drop_table("workspace_collections")
    op.drop_table("workspaces")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_table("users")
