"""Initial database schema

Revision ID: 001
Revises: 
Create Date: 2026-01-30 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('picture', sa.String(500), nullable=True),
        sa.Column('auth_provider', sa.Enum('EMAIL', 'GOOGLE', name='authprovider'), default='EMAIL'),
        sa.Column('password_hash', sa.String(255), nullable=True),
        sa.Column('salt', sa.String(64), nullable=True),
        sa.Column('google_id', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('is_verified', sa.Boolean, default=False),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column('last_login_at', sa.DateTime, nullable=True),
    )
    op.create_index('idx_users_email', 'users', ['email'])
    op.create_index('idx_users_google_id', 'users', ['google_id'])

    # Create user_sessions table
    op.create_table(
        'user_sessions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('token', sa.String(255), nullable=False, unique=True),
        sa.Column('device_info', sa.String(500), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime, nullable=False),
        sa.Column('last_active_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('is_active', sa.Boolean, default=True),
    )
    op.create_index('idx_sessions_user_id', 'user_sessions', ['user_id'])
    op.create_index('idx_sessions_token', 'user_sessions', ['token'])

    # Create resumes table
    op.create_table(
        'resumes',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('is_base_resume', sa.Boolean, default=False),
        sa.Column('raw_content', sa.Text, nullable=True),
        sa.Column('parsed_content', sqlite.JSON, nullable=True),
        sa.Column('file_path', sa.String(500), nullable=True),
        sa.Column('file_type', sa.String(50), nullable=True),
        sa.Column('ats_score', sa.Integer, nullable=True),
        sa.Column('keyword_coverage', sa.Integer, nullable=True),
        sa.Column('resume_health', sa.String(50), nullable=True),
        sa.Column('overall_grade', sa.String(10), nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('idx_resumes_user_id', 'resumes', ['user_id'])

    # Create resume_versions table
    op.create_table(
        'resume_versions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('resume_id', sa.String(36), sa.ForeignKey('resumes.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('tag', sa.Enum('CURRENT', 'FAVORITE', 'ARCHIVED', 'DRAFT', name='resumetag'), nullable=True),
        sa.Column('job_target', sa.String(255), nullable=True),
        sa.Column('company_target', sa.String(255), nullable=True),
        sa.Column('job_description', sa.Text, nullable=True),
        sa.Column('tailored_content', sa.Text, nullable=True),
        sa.Column('changes_made', sqlite.JSON, nullable=True),
        sa.Column('match_score', sa.Integer, nullable=True),
        sa.Column('missing_keywords', sqlite.JSON, nullable=True),
        sa.Column('suggestions', sqlite.JSON, nullable=True),
        sa.Column('file_path', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('idx_resume_versions_resume_id', 'resume_versions', ['resume_id'])

    # Create job_applications table
    op.create_table(
        'job_applications',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('resume_version_id', sa.String(36), sa.ForeignKey('resume_versions.id', ondelete='SET NULL'), nullable=True),
        sa.Column('company', sa.String(255), nullable=False),
        sa.Column('position', sa.String(255), nullable=False),
        sa.Column('location', sa.String(255), nullable=True),
        sa.Column('job_url', sa.String(500), nullable=True),
        sa.Column('job_description', sa.Text, nullable=True),
        sa.Column('salary_range', sa.String(100), nullable=True),
        sa.Column('status', sa.Enum('APPLIED', 'SCREENING', 'INTERVIEW', 'OFFER', 'REJECTED', 'WITHDRAWN', name='applicationstatus'), default='APPLIED'),
        sa.Column('applied_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('first_response_at', sa.DateTime, nullable=True),
        sa.Column('interview_at', sa.DateTime, nullable=True),
        sa.Column('offer_at', sa.DateTime, nullable=True),
        sa.Column('rejected_at', sa.DateTime, nullable=True),
        sa.Column('notes', sa.Text, nullable=True),
        sa.Column('contact_person', sa.String(255), nullable=True),
        sa.Column('contact_email', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('idx_job_applications_user_id', 'job_applications', ['user_id'])
    op.create_index('idx_job_applications_status', 'job_applications', ['status'])

    # Create activity_logs table
    op.create_table(
        'activity_logs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('activity_type', sa.Enum('RESUME_TAILORED', 'RESUME_CREATED', 'RESUME_UPDATED', 'JOB_APPLIED', 'REVIEW_COMPLETED', 'COVER_LETTER_GENERATED', 'SKILL_ADDED', 'LOGIN', 'LOGOUT', name='activitytype'), nullable=False),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('resume_id', sa.String(36), nullable=True),
        sa.Column('job_application_id', sa.String(36), nullable=True),
        sa.Column('metadata', sqlite.JSON, nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index('idx_activity_logs_user_id', 'activity_logs', ['user_id'])
    op.create_index('idx_activity_logs_created_at', 'activity_logs', ['created_at'])

    # Create dashboard_metrics table
    op.create_table(
        'dashboard_metrics',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('resumes_generated', sa.Integer, default=0),
        sa.Column('cover_letters_generated', sa.Integer, default=0),
        sa.Column('reviews_done', sa.Integer, default=0),
        sa.Column('applications_submitted', sa.Integer, default=0),
        sa.Column('interviews_landed', sa.Integer, default=0),
        sa.Column('success_rate', sa.Integer, default=0),
        sa.Column('ats_score', sa.Integer, nullable=True),
        sa.Column('keyword_coverage', sa.Integer, nullable=True),
        sa.Column('resume_health', sa.String(50), nullable=True),
        sa.Column('overall_grade', sa.String(10), nullable=True),
        sa.Column('funnel_data', sqlite.JSON, nullable=True),
        sa.Column('calculated_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # Create skills table
    op.create_table(
        'skills',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('name', sa.String(100), nullable=False, unique=True),
        sa.Column('category', sa.String(100), nullable=True),
        sa.Column('market_demand', sa.Integer, nullable=True),
        sa.Column('trend', sa.String(20), nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index('idx_skills_name', 'skills', ['name'])

    # Create keywords table
    op.create_table(
        'keywords',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('word', sa.String(100), nullable=False, unique=True),
        sa.Column('category', sa.String(100), nullable=True),
        sa.Column('weight', sa.Integer, default=1),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index('idx_keywords_word', 'keywords', ['word'])

    # Create resume_skills association table
    op.create_table(
        'resume_skills',
        sa.Column('resume_id', sa.String(36), sa.ForeignKey('resumes.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('skill_id', sa.String(36), sa.ForeignKey('skills.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('proficiency_level', sa.Integer, default=1),
        sa.Column('extracted_at', sa.DateTime, server_default=sa.func.now()),
    )

    # Create resume_keywords association table
    op.create_table(
        'resume_keywords',
        sa.Column('resume_id', sa.String(36), sa.ForeignKey('resumes.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('keyword_id', sa.String(36), sa.ForeignKey('keywords.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('frequency', sa.Integer, default=1),
        sa.Column('extracted_at', sa.DateTime, server_default=sa.func.now()),
    )

    # Create ai_insights table
    op.create_table(
        'ai_insights',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('insight_type', sa.Enum('TIP', 'INSIGHT', 'WARNING', 'ACHIEVEMENT', name='insighttype'), nullable=False),
        sa.Column('icon', sa.String(10), default='💡'),
        sa.Column('message', sa.Text, nullable=False),
        sa.Column('context_data', sqlite.JSON, nullable=True),
        sa.Column('is_read', sa.Boolean, default=False),
        sa.Column('is_dismissed', sa.Boolean, default=False),
        sa.Column('priority', sa.Integer, default=10),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('read_at', sa.DateTime, nullable=True),
    )
    op.create_index('idx_ai_insights_user_id', 'ai_insights', ['user_id'])

    # Create user_streaks table
    op.create_table(
        'user_streaks',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('current_streak', sa.Integer, default=0),
        sa.Column('longest_streak', sa.Integer, default=0),
        sa.Column('is_active', sa.Boolean, default=False),
        sa.Column('last_active_date', sa.DateTime, nullable=True),
        sa.Column('streak_started_at', sa.DateTime, nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # Create weekly_goals table
    op.create_table(
        'weekly_goals',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('target', sa.Integer, default=5),
        sa.Column('current', sa.Integer, default=0),
        sa.Column('label', sa.String(50), default='applications'),
        sa.Column('week_start', sa.DateTime, nullable=False),
        sa.Column('week_end', sa.DateTime, nullable=False),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('weekly_goals')
    op.drop_table('user_streaks')
    op.drop_table('ai_insights')
    op.drop_table('resume_keywords')
    op.drop_table('resume_skills')
    op.drop_table('keywords')
    op.drop_table('skills')
    op.drop_table('dashboard_metrics')
    op.drop_table('activity_logs')
    op.drop_table('job_applications')
    op.drop_table('resume_versions')
    op.drop_table('resumes')
    op.drop_table('user_sessions')
    op.drop_table('users')
    
    # Drop enum types
    op.execute('DROP TYPE IF EXISTS authprovider')
    op.execute('DROP TYPE IF EXISTS applicationstatus')
    op.execute('DROP TYPE IF EXISTS activitytype')
    op.execute('DROP TYPE IF EXISTS insighttype')
    op.execute('DROP TYPE IF EXISTS resumetag')