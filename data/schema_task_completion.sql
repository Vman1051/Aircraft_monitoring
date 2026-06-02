ALTER TABLE tasks
ADD COLUMN IF NOT EXISTS completion_result TEXT;

ALTER TABLE tasks
ADD COLUMN IF NOT EXISTS source_resolution VARCHAR(100);

CREATE INDEX IF NOT EXISTS idx_tasks_source_resolution
ON tasks(source_resolution);
