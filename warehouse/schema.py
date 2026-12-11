"""Database schema definitions for the marketing analytical warehouse."""

SCHEMA_STATEMENTS = [
    # Creatives generated (static ads, UGC video, scripts)
    """
    CREATE TABLE IF NOT EXISTS creatives (
        creative_id VARCHAR PRIMARY KEY,
        brand_name VARCHAR,
        brand_url VARCHAR,
        creative_type VARCHAR, -- 'static_image', 'ugc_video', 'script'
        headline VARCHAR,
        body_copy VARCHAR,
        angle_type VARCHAR,    -- 'pain_agitation', 'social_proof', 'contrarian', etc.
        file_path VARCHAR,
        prompt_used VARCHAR,
        quality_score FLOAT,   -- Evaluator grade (1-10)
        status VARCHAR,        -- 'draft', 'approved', 'deployed', 'archived'
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # Ad Campaigns & Placements (Write tracking)
    """
    CREATE TABLE IF NOT EXISTS ad_deployments (
        deployment_id VARCHAR PRIMARY KEY,
        creative_id VARCHAR REFERENCES creatives(creative_id),
        platform VARCHAR,      -- 'meta', 'google'
        campaign_id VARCHAR,
        adset_id VARCHAR,
        external_ad_id VARCHAR,
        status VARCHAR,        -- 'ACTIVE', 'PAUSED'
        deployed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # Performance & Customer LTV (Airbyte / ETL sync target)
    """
    CREATE TABLE IF NOT EXISTS performance_metrics (
        metric_id VARCHAR PRIMARY KEY,
        external_ad_id VARCHAR,
        date DATE,
        impressions BIGINT,
        clicks BIGINT,
        spend_usd DECIMAL(12, 2),
        conversions INT,
        revenue_usd DECIMAL(12, 2),
        avg_customer_ltv DECIMAL(12, 2),
        synced_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # Swipe Vault for Inspiration & Winning Copy
    """
    CREATE TABLE IF NOT EXISTS swipe_vault (
        swipe_id VARCHAR PRIMARY KEY,
        brand VARCHAR,
        niche VARCHAR,
        hook VARCHAR,
        full_copy VARCHAR,
        format VARCHAR,
        notes VARCHAR,
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # Section Help Text Store (for ? help icons & Admin customization)
    """
    CREATE TABLE IF NOT EXISTS section_help (
        help_id VARCHAR PRIMARY KEY,
        section_key VARCHAR NOT NULL,
        section_title VARCHAR NOT NULL,
        help_text VARCHAR NOT NULL,
        sort_order INT DEFAULT 0,
        is_default BOOLEAN DEFAULT FALSE,
        updated_by VARCHAR DEFAULT 'system',
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # LLM Usage History & Token Telemetry
    """
    CREATE TABLE IF NOT EXISTS llm_usage_logs (
        usage_id VARCHAR PRIMARY KEY,
        task_name VARCHAR NOT NULL,
        brand_or_target VARCHAR,
        model VARCHAR NOT NULL,
        prompt_tokens INT DEFAULT 0,
        completion_tokens INT DEFAULT 0,
        total_tokens INT DEFAULT 0,
        duration_ms DOUBLE DEFAULT 0,
        status VARCHAR DEFAULT 'success',
        error_message VARCHAR DEFAULT '',
        prompt_preview VARCHAR DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # AI Agents Execution History
    """
    CREATE TABLE IF NOT EXISTS ai_agent_runs (
        run_id VARCHAR PRIMARY KEY,
        agent_id VARCHAR NOT NULL,
        agent_name VARCHAR NOT NULL,
        role VARCHAR NOT NULL,
        section_key VARCHAR NOT NULL,
        goal_input VARCHAR DEFAULT '',
        status VARCHAR DEFAULT 'completed',
        summary_output VARCHAR DEFAULT '',
        duration_ms DOUBLE DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
]

