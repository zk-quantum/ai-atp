"""Initial database schema

Revision ID: 001_initial
Revises:
Create Date: 2025-01-22 01:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create custom enum types
    op.execute("CREATE TYPE user_role AS ENUM ('portfolio_manager', 'quant_developer', 'compliance_officer', 'admin')")
    op.execute("CREATE TYPE trade_status AS ENUM ('pending', 'submitted', 'filled', 'partially_filled', 'cancelled', 'rejected', 'failed')")
    op.execute("CREATE TYPE trade_direction AS ENUM ('buy', 'sell')")
    op.execute("CREATE TYPE signal_strength AS ENUM ('weak', 'moderate', 'strong', 'very_strong')")

    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('hashed_password', sa.String(), nullable=False),
        sa.Column('role', postgresql.ENUM('portfolio_manager', 'quant_developer', 'compliance_officer', 'admin', name='user_role'), nullable=False),
        sa.Column('risk_tolerance', sa.Float(), nullable=False),
        sa.Column('max_position_size', sa.Float(), nullable=False),
        sa.Column('enabled_strategies', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('last_login', sa.DateTime(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_user_email', 'users', ['email'], unique=True)
    op.create_index('idx_user_active', 'users', ['is_active'])

    # Create signals table
    op.create_table(
        'signals',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('symbol', sa.String(), nullable=False),
        sa.Column('direction', sa.String(), nullable=False),
        sa.Column('strength', postgresql.ENUM('weak', 'moderate', 'strong', 'very_strong', name='signal_strength'), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('target_entry', sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column('target_exit', sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column('stop_loss', sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column('model_name', sa.String(), nullable=False),
        sa.Column('model_version', sa.String(), nullable=False),
        sa.Column('features_used', sa.JSON(), nullable=True),
        sa.Column('expert_id', sa.Integer(), nullable=True),
        sa.Column('expert_activation', sa.Float(), nullable=True),
        sa.Column('explanation', sa.Text(), nullable=True),
        sa.Column('feature_importance', sa.JSON(), nullable=True),
        sa.Column('backtested_sharpe', sa.Float(), nullable=True),
        sa.Column('historical_accuracy', sa.Float(), nullable=True),
        sa.Column('generated_at', sa.DateTime(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_signal_symbol_generated', 'signals', ['symbol', 'generated_at'])
    op.create_index('idx_signal_model', 'signals', ['model_name'])
    op.create_index('idx_signal_confidence', 'signals', ['confidence'])

    # Create trades table
    op.create_table(
        'trades',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('symbol', sa.String(), nullable=False),
        sa.Column('direction', postgresql.ENUM('buy', 'sell', name='trade_direction'), nullable=False),
        sa.Column('quantity', sa.Numeric(precision=20, scale=8), nullable=False),
        sa.Column('entry_price', sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column('exit_price', sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column('stop_loss', sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column('take_profit', sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column('status', postgresql.ENUM('pending', 'submitted', 'filled', 'partially_filled', 'cancelled', 'rejected', 'failed', name='trade_status'), nullable=False),
        sa.Column('filled_quantity', sa.Numeric(precision=20, scale=8), nullable=False),
        sa.Column('average_fill_price', sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column('signal_id', sa.String(), nullable=True),
        sa.Column('strategy_name', sa.String(), nullable=True),
        sa.Column('confidence_score', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('submitted_at', sa.DateTime(), nullable=True),
        sa.Column('filled_at', sa.DateTime(), nullable=True),
        sa.Column('risk_score', sa.Float(), nullable=False),
        sa.Column('max_loss', sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column('execution_venue', sa.String(), nullable=True),
        sa.Column('order_id', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['signal_id'], ['signals.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_trade_user_symbol', 'trades', ['user_id', 'symbol'])
    op.create_index('idx_trade_status_created', 'trades', ['status', 'created_at'])
    op.create_index('idx_trade_signal', 'trades', ['signal_id'])

    # Create portfolios table
    op.create_table(
        'portfolios',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('cash_balance', sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column('positions', sa.JSON(), nullable=True),
        sa.Column('total_value', sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column('daily_pnl', sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column('total_pnl', sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column('var_95', sa.Numeric(precision=20, scale=2), nullable=True),
        sa.Column('sharpe_ratio', sa.Float(), nullable=True),
        sa.Column('max_drawdown', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('last_updated', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_portfolio_user', 'portfolios', ['user_id'])


def downgrade() -> None:
    op.drop_table('portfolios')
    op.drop_table('trades')
    op.drop_table('signals')
    op.drop_table('users')

    op.execute("DROP TYPE IF EXISTS signal_strength")
    op.execute("DROP TYPE IF EXISTS trade_direction")
    op.execute("DROP TYPE IF EXISTS trade_status")
    op.execute("DROP TYPE IF EXISTS user_role")
