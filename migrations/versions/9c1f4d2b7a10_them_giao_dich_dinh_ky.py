"""them giao dich dinh ky

Revision ID: 9c1f4d2b7a10
Revises: 6a186b278893
Create Date: 2026-11-21 16:45:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9c1f4d2b7a10'
down_revision = '6a186b278893'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'recurring_transactions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('category_id', sa.Integer(), nullable=False),
        sa.Column('type', sa.String(length=7), nullable=False),
        sa.Column('amount', sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column('note', sa.String(length=255), nullable=True),
        sa.Column('payment_method', sa.String(length=20), nullable=False),
        sa.Column('day_of_month', sa.Integer(), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('last_run', sa.Date(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "type IN ('income', 'expense')", name='ck_recurring_type'
        ),
        sa.CheckConstraint('amount > 0', name='ck_recurring_amount_positive'),
        sa.CheckConstraint(
            "payment_method IN ('cash', 'bank', 'card', 'ewallet')",
            name='ck_recurring_payment_method',
        ),
        sa.CheckConstraint(
            'day_of_month BETWEEN 1 AND 28', name='ck_recurring_day_of_month'
        ),
        sa.ForeignKeyConstraint(
            ['category_id'], ['categories.id'], ondelete='RESTRICT'
        ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('recurring_transactions', schema=None) as batch_op:
        batch_op.create_index(
            'ix_recurring_user_active', ['user_id', 'is_active'], unique=False
        )


def downgrade():
    with op.batch_alter_table('recurring_transactions', schema=None) as batch_op:
        batch_op.drop_index('ix_recurring_user_active')

    op.drop_table('recurring_transactions')
