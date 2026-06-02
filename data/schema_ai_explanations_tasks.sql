CREATE TABLE IF NOT EXISTS ai_explanations (
    ai_explanation_id SERIAL PRIMARY KEY,
    source_table VARCHAR(100) NOT NULL,
    source_id INT NOT NULL,
    alert_type VARCHAR(100),
    severity VARCHAR(50),
    aircraft_id INT REFERENCES aircraft(aircraft_id) ON DELETE SET NULL,
    aggregate_id INT REFERENCES aggregates(aggregate_id) ON DELETE SET NULL,
    question TEXT,
    prompt TEXT NOT NULL,
    answer TEXT NOT NULL,
    model_name VARCHAR(100),
    created_by VARCHAR(100),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ai_explanations_source
ON ai_explanations(source_table, source_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_ai_explanations_aircraft_id
ON ai_explanations(aircraft_id);

CREATE INDEX IF NOT EXISTS idx_ai_explanations_aggregate_id
ON ai_explanations(aggregate_id);

CREATE INDEX IF NOT EXISTS idx_ai_explanations_created_at
ON ai_explanations(created_at);

CREATE TABLE IF NOT EXISTS tasks (
    task_id SERIAL PRIMARY KEY,
    source_table VARCHAR(100) NOT NULL,
    source_id INT NOT NULL,
    ai_explanation_id INT REFERENCES ai_explanations(ai_explanation_id) ON DELETE SET NULL,
    aircraft_id INT REFERENCES aircraft(aircraft_id) ON DELETE SET NULL,
    aggregate_id INT REFERENCES aggregates(aggregate_id) ON DELETE SET NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    priority VARCHAR(50) NOT NULL DEFAULT 'Средний',
    status VARCHAR(50) NOT NULL DEFAULT 'Открыта',
    assigned_to VARCHAR(100),
    created_by VARCHAR(100),
    due_date DATE,
    completion_result TEXT,
    source_resolution VARCHAR(100),
    completed_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_tasks_source
ON tasks(source_table, source_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_tasks_ai_explanation_id
ON tasks(ai_explanation_id);

CREATE INDEX IF NOT EXISTS idx_tasks_aircraft_id
ON tasks(aircraft_id);

CREATE INDEX IF NOT EXISTS idx_tasks_aggregate_id
ON tasks(aggregate_id);

CREATE INDEX IF NOT EXISTS idx_tasks_status
ON tasks(status);

CREATE INDEX IF NOT EXISTS idx_tasks_priority
ON tasks(priority);

CREATE INDEX IF NOT EXISTS idx_tasks_due_date
ON tasks(due_date);

CREATE INDEX IF NOT EXISTS idx_tasks_source_resolution
ON tasks(source_resolution);

CREATE INDEX IF NOT EXISTS idx_tasks_created_at
ON tasks(created_at);
