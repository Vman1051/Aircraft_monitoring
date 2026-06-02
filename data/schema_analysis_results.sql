CREATE TABLE IF NOT EXISTS analysis_results (
    analysis_id SERIAL PRIMARY KEY,
    aggregate_id INT NOT NULL REFERENCES aggregates(aggregate_id) ON DELETE CASCADE,
    telemetry_id INT REFERENCES telemetry_records(telemetry_id) ON DELETE SET NULL,
    cycle_number INT NOT NULL,
    predicted_rul INT NOT NULL,
    prediction_error INT,
    rul_status VARCHAR(50),
    anomaly_detected BOOLEAN DEFAULT FALSE NOT NULL,
    anomaly_score NUMERIC(10, 4),
    model_name VARCHAR(100),
    model_version VARCHAR(50),
    explanation TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_analysis_results_aggregate_id
ON analysis_results(aggregate_id);

CREATE INDEX IF NOT EXISTS idx_analysis_results_telemetry_id
ON analysis_results(telemetry_id);

CREATE INDEX IF NOT EXISTS idx_analysis_results_created_at
ON analysis_results(created_at);

CREATE INDEX IF NOT EXISTS idx_analysis_results_rul_status
ON analysis_results(rul_status);
