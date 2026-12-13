from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
    CREATE SCHEMA fraudguard;
    SET LOCAL search_path=fraudguard,public;
    CREATE TABLE guest_sessions(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),token_hash text UNIQUE NOT NULL,created_at timestamptz DEFAULT now(),expires_at timestamptz NOT NULL);
    CREATE INDEX expiry ON guest_sessions(expires_at);
    CREATE TABLE batches(id uuid PRIMARY KEY, session_id uuid NOT NULL REFERENCES guest_sessions ON DELETE CASCADE,total_rows int NOT NULL,flagged_rows int NOT NULL,created_at timestamptz DEFAULT now(),UNIQUE(session_id,id));
    CREATE INDEX batch_time ON batches(session_id,created_at);
    CREATE TABLE transactions(id uuid PRIMARY KEY,session_id uuid NOT NULL REFERENCES guest_sessions ON DELETE CASCADE,batch_id uuid,batch_row_number int,transaction_type text NOT NULL,amount numeric(12,2) NOT NULL CHECK(amount>=0),source text NOT NULL CHECK(source IN ('simulator','csv')),created_at timestamptz DEFAULT now(),FOREIGN KEY(session_id,batch_id) REFERENCES batches(session_id,id) ON DELETE CASCADE, UNIQUE(batch_id,batch_row_number));
    CREATE INDEX tx_time ON transactions(session_id,created_at,id);
    CREATE INDEX tx_type ON transactions(session_id,transaction_type);
    CREATE TABLE model_versions(version text PRIMARY KEY,algorithm text,feature_schema_version text,calibration_method text,threshold float8,artifact_checksum text,metrics jsonb,created_at timestamptz DEFAULT now());
    CREATE TABLE predictions(id uuid PRIMARY KEY,transaction_id uuid NOT NULL UNIQUE REFERENCES transactions ON DELETE CASCADE,model_version text NOT NULL REFERENCES model_versions,fraud_probability float8 CHECK(fraud_probability BETWEEN 0 AND 1),risk_score float8,decision_threshold float8,flagged_for_review boolean,explanation jsonb,warnings jsonb,created_at timestamptz DEFAULT now());
    CREATE INDEX review ON predictions(flagged_for_review,risk_score);
    CREATE TABLE idempotency_keys(session_id uuid REFERENCES guest_sessions ON DELETE CASCADE,endpoint text,key text,hash text,result uuid,PRIMARY KEY(session_id,endpoint,key));
    """)


def downgrade():
    op.execute("DROP SCHEMA fraudguard CASCADE")
