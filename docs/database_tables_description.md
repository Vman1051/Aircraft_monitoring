# Описание таблиц базы данных

Ниже приведено описание основных таблиц базы данных интеллектуальной системы мониторинга технического состояния воздушных судов. Для полей типа `TEXT`, `DATE`, `TIMESTAMP`, `BOOLEAN` и `JSONB` размер в таблицах не указывается, так как он не задается как фиксированная длина поля.

Таблица `aircraft` приведена в таблице 3.1.

**Таблица 3.1 - aircraft (Воздушные суда)**

| Наименование поля | Ключ | Вид данных | Размер |
|---|---:|---|---:|
| aircraft_id | PK | INT |  |
| tail_number |  | VARCHAR | 20 |
| model |  | VARCHAR | 100 |
| manufacturer |  | VARCHAR | 100 |
| aircraft_type |  | VARCHAR | 50 |
| year_of_manufacture |  | INT |  |
| status |  | VARCHAR | 50 |

Таблица `aggregates` приведена в таблице 3.2.

**Таблица 3.2 - aggregates (Агрегаты воздушных судов)**

| Наименование поля | Ключ | Вид данных | Размер |
|---|---:|---|---:|
| aggregate_id | PK | INT |  |
| aircraft_id | FK | INT |  |
| serial_number |  | VARCHAR | 50 |
| position |  | VARCHAR | 50 |
| model |  | VARCHAR | 100 |
| manufacturer |  | VARCHAR | 100 |
| installation_date |  | DATE |  |
| total_cycles |  | INT |  |
| status |  | VARCHAR | 50 |
| source_unit_number |  | INT |  |
| aggregate_type |  | VARCHAR | 100 |

Таблица `telemetry_records` приведена в таблице 3.3.

**Таблица 3.3 - telemetry_records (Телеметрические записи)**

| Наименование поля | Ключ | Вид данных | Размер |
|---|---:|---|---:|
| telemetry_id | PK | INT |  |
| aggregate_id | FK | INT |  |
| cycle_number |  | INT |  |
| operational_setting_1 |  | NUMERIC | 10,4 |
| operational_setting_2 |  | NUMERIC | 10,4 |
| operational_setting_3 |  | NUMERIC | 10,4 |
| sensor_1 |  | NUMERIC | 10,4 |
| sensor_2 |  | NUMERIC | 10,4 |
| sensor_3 |  | NUMERIC | 10,4 |
| sensor_4 |  | NUMERIC | 10,4 |
| sensor_5 |  | NUMERIC | 10,4 |
| sensor_6 |  | NUMERIC | 10,4 |
| sensor_7 |  | NUMERIC | 10,4 |
| sensor_8 |  | NUMERIC | 10,4 |
| sensor_9 |  | NUMERIC | 10,4 |
| sensor_10 |  | NUMERIC | 10,4 |
| sensor_11 |  | NUMERIC | 10,4 |
| sensor_12 |  | NUMERIC | 10,4 |
| sensor_13 |  | NUMERIC | 10,4 |
| sensor_14 |  | NUMERIC | 10,4 |
| sensor_15 |  | NUMERIC | 10,4 |
| sensor_16 |  | NUMERIC | 10,4 |
| sensor_17 |  | NUMERIC | 10,4 |
| sensor_18 |  | NUMERIC | 10,4 |
| sensor_19 |  | NUMERIC | 10,4 |
| sensor_20 |  | NUMERIC | 10,4 |
| sensor_21 |  | NUMERIC | 10,4 |

Таблица `flights` приведена в таблице 3.4.

**Таблица 3.4 - flights (Рейсы)**

| Наименование поля | Ключ | Вид данных | Размер |
|---|---:|---|---:|
| flight_id | PK | INT |  |
| aircraft_id | FK | INT |  |
| flight_number |  | VARCHAR | 20 |
| departure_airport |  | VARCHAR | 100 |
| arrival_airport |  | VARCHAR | 100 |
| departure_time |  | TIMESTAMP |  |
| arrival_time |  | TIMESTAMP |  |
| flight_hours |  | NUMERIC | 6,2 |
| weather_conditions |  | VARCHAR | 100 |
| status |  | VARCHAR | 50 |

Таблица `failure_events` приведена в таблице 3.5.

**Таблица 3.5 - failure_events (Отказы и неисправности)**

| Наименование поля | Ключ | Вид данных | Размер |
|---|---:|---|---:|
| failure_id | PK | INT |  |
| aircraft_id | FK | INT |  |
| aggregate_id | FK | INT |  |
| failure_date |  | DATE |  |
| failure_type |  | VARCHAR | 100 |
| severity |  | VARCHAR | 50 |
| description |  | TEXT |  |
| status |  | VARCHAR | 50 |
| flight_id | FK | INT |  |
| flight_phase |  | VARCHAR | 50 |

Таблица `maintenance_events` приведена в таблице 3.6.

**Таблица 3.6 - maintenance_events (Мероприятия технического обслуживания)**

| Наименование поля | Ключ | Вид данных | Размер |
|---|---:|---|---:|
| maintenance_id | PK | INT |  |
| aircraft_id | FK | INT |  |
| aggregate_id | FK | INT |  |
| maintenance_type |  | VARCHAR | 100 |
| maintenance_reason |  | VARCHAR | 200 |
| planned_date |  | DATE |  |
| completed_date |  | DATE |  |
| description |  | TEXT |  |
| result |  | TEXT |  |
| status |  | VARCHAR | 50 |
| failure_id | FK | INT |  |

Таблица `analysis_results` приведена в таблице 3.7.

**Таблица 3.7 - analysis_results (Результаты ML-анализа)**

| Наименование поля | Ключ | Вид данных | Размер |
|---|---:|---|---:|
| analysis_id | PK | INT |  |
| aggregate_id | FK | INT |  |
| telemetry_id | FK | INT |  |
| cycle_number |  | INT |  |
| predicted_rul |  | INT |  |
| prediction_error |  | INT |  |
| rul_status |  | VARCHAR | 50 |
| anomaly_detected |  | BOOLEAN |  |
| anomaly_score |  | NUMERIC | 10,4 |
| model_name |  | VARCHAR | 100 |
| model_version |  | VARCHAR | 50 |
| explanation |  | TEXT |  |
| created_at |  | TIMESTAMP |  |

Таблица `ai_explanations` приведена в таблице 3.8.

**Таблица 3.8 - ai_explanations (AI-пояснения)**

| Наименование поля | Ключ | Вид данных | Размер |
|---|---:|---|---:|
| ai_explanation_id | PK | INT |  |
| source_table |  | VARCHAR | 100 |
| source_id |  | INT |  |
| alert_type |  | VARCHAR | 100 |
| severity |  | VARCHAR | 50 |
| aircraft_id | FK | INT |  |
| aggregate_id | FK | INT |  |
| question |  | TEXT |  |
| prompt |  | TEXT |  |
| answer |  | TEXT |  |
| model_name |  | VARCHAR | 100 |
| created_by |  | VARCHAR | 100 |
| created_at |  | TIMESTAMP |  |
| created_by_user_id | FK | INT |  |

Поля `source_table` и `source_id` используются как универсальная логическая ссылка на объект, для которого сформировано AI-пояснение.

Таблица `tasks` приведена в таблице 3.9.

**Таблица 3.9 - tasks (Задачи workflow)**

| Наименование поля | Ключ | Вид данных | Размер |
|---|---:|---|---:|
| task_id | PK | INT |  |
| source_table |  | VARCHAR | 100 |
| source_id |  | INT |  |
| ai_explanation_id | FK | INT |  |
| aircraft_id | FK | INT |  |
| aggregate_id | FK | INT |  |
| title |  | VARCHAR | 200 |
| description |  | TEXT |  |
| priority |  | VARCHAR | 50 |
| status |  | VARCHAR | 50 |
| assigned_to |  | VARCHAR | 100 |
| created_by |  | VARCHAR | 100 |
| due_date |  | DATE |  |
| completed_at |  | TIMESTAMP |  |
| created_at |  | TIMESTAMP |  |
| updated_at |  | TIMESTAMP |  |
| completion_result |  | TEXT |  |
| source_resolution |  | VARCHAR | 100 |
| assigned_user_id | FK | INT |  |
| created_by_user_id | FK | INT |  |

Поля `source_table` и `source_id` используются как универсальная логическая ссылка на исходное событие, по которому создана задача.

Таблица `audit_logs` приведена в таблице 3.10.

**Таблица 3.10 - audit_logs (Журнал действий)**

| Наименование поля | Ключ | Вид данных | Размер |
|---|---:|---|---:|
| audit_id | PK | INT |  |
| entity_type |  | VARCHAR | 50 |
| entity_id |  | INT |  |
| action |  | VARCHAR | 100 |
| field_name |  | VARCHAR | 100 |
| old_value |  | VARCHAR | 500 |
| new_value |  | VARCHAR | 500 |
| actor |  | VARCHAR | 100 |
| comment |  | TEXT |  |
| details |  | JSONB |  |
| created_at |  | TIMESTAMP |  |
| actor_user_id | FK | INT |  |

Поля `entity_type` и `entity_id` используются как универсальная логическая ссылка на объект, над которым было выполнено действие.

Таблица `users` приведена в таблице 3.11.

**Таблица 3.11 - users (Пользователи системы)**

| Наименование поля | Ключ | Вид данных | Размер |
|---|---:|---|---:|
| user_id | PK | INT |  |
| username |  | VARCHAR | 50 |
| full_name |  | VARCHAR | 100 |
| password_hash |  | VARCHAR | 255 |
| role |  | VARCHAR | 30 |
| is_active |  | BOOLEAN |  |
| created_at |  | TIMESTAMP |  |
