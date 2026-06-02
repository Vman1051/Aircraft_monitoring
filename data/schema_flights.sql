CREATE TABLE IF NOT EXISTS flights (
    flight_id SERIAL PRIMARY KEY,
    aircraft_id INT NOT NULL REFERENCES aircraft(aircraft_id),
    flight_number VARCHAR(20),
    departure_airport VARCHAR(100),
    arrival_airport VARCHAR(100),
    departure_time TIMESTAMP,
    arrival_time TIMESTAMP,
    flight_hours NUMERIC(6, 2),
    weather_conditions VARCHAR(100),
    status VARCHAR(50) DEFAULT 'Выполнен'
);

CREATE INDEX IF NOT EXISTS idx_flights_aircraft_id
ON flights(aircraft_id);

CREATE INDEX IF NOT EXISTS idx_flights_departure_time
ON flights(departure_time);

ALTER TABLE failure_events
ADD COLUMN IF NOT EXISTS flight_id INT;

ALTER TABLE failure_events
ADD COLUMN IF NOT EXISTS flight_phase VARCHAR(50);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'fk_failure_events_flight_id'
    ) THEN
        ALTER TABLE failure_events
        ADD CONSTRAINT fk_failure_events_flight_id
        FOREIGN KEY (flight_id)
        REFERENCES flights(flight_id)
        ON DELETE SET NULL;
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_failure_events_flight_id
ON failure_events(flight_id);

CREATE INDEX IF NOT EXISTS idx_failure_events_flight_phase
ON failure_events(flight_phase);
