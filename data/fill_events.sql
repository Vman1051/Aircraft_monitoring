-- Demonstration events for the aircraft monitoring system.
-- The script is intended to be run only when failure_events and maintenance_events are empty.
-- It creates a traceable chain:
--   failure_events -> maintenance_events.failure_id
-- Planned maintenance rows may have failure_id = NULL.

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM failure_events) OR EXISTS (SELECT 1 FROM maintenance_events) THEN
        RAISE EXCEPTION 'failure_events and maintenance_events must be empty before running this seed script';
    END IF;
END $$;

WITH failure_candidates AS (
    SELECT
        a.aggregate_id,
        a.aircraft_id,
        ac.tail_number,
        a.serial_number,
        a.aggregate_type,
        a.position,
        a.model,
        a.status AS aggregate_status,
        (DATE '2026-04-01' + (a.aggregate_id % 45)::int) AS failure_date,
        CASE
            WHEN a.status = 'Требует проверки' AND a.aggregate_type = 'Двигатель' THEN 'Рост вибрации двигателя'
            WHEN a.status = 'Требует проверки' AND a.aggregate_type = 'Гидросистема' THEN 'Падение давления в гидросистеме'
            WHEN a.status = 'Требует проверки' AND a.aggregate_type = 'Шасси' THEN 'Повышенный износ узлов шасси'
            WHEN a.status = 'Требует проверки' AND a.aggregate_type = 'ВСУ' THEN 'Нестабильный запуск ВСУ'
            WHEN a.status = 'Требует проверки' AND a.aggregate_type = 'Система кондиционирования' THEN 'Отклонение параметров наддува'
            WHEN a.status = 'Требует проверки' AND a.aggregate_type = 'Топливная система' THEN 'Нестабильность подачи топлива'
            WHEN a.status = 'Требует проверки' AND a.aggregate_type = 'Противообледенительная система' THEN 'Снижение эффективности обогрева'
            WHEN a.status = 'Требует проверки' THEN 'Отклонение технических параметров'
            WHEN a.status = 'На диагностике' AND a.aggregate_type = 'Двигатель' THEN 'Нестабильные параметры двигателя'
            WHEN a.status = 'На диагностике' AND a.aggregate_type = 'Авионика' THEN 'Сбой диагностического канала БРЭО'
            WHEN a.status = 'На диагностике' THEN 'Требуется углубленная диагностика'
            WHEN a.status = 'На ремонте' AND a.aggregate_type = 'Двигатель' THEN 'Неисправность двигателя'
            WHEN a.status = 'На ремонте' AND a.aggregate_type = 'Шасси' THEN 'Неисправность механизма шасси'
            WHEN a.status = 'На ремонте' THEN 'Неисправность агрегата'
            WHEN a.status = 'Выведен из эксплуатации' THEN 'Исчерпан ресурс агрегата'
            ELSE 'Техническое отклонение'
        END AS failure_type,
        CASE
            WHEN a.status = 'Выведен из эксплуатации' THEN 'Критическая'
            WHEN a.status = 'На ремонте' THEN 'Высокая'
            WHEN a.status IN ('На диагностике', 'Требует проверки') THEN 'Средняя'
            ELSE 'Низкая'
        END AS severity
    FROM aggregates a
    JOIN aircraft ac ON ac.aircraft_id = a.aircraft_id
    WHERE a.status IN ('Требует проверки', 'На диагностике', 'На ремонте', 'Выведен из эксплуатации')
),
inserted_failures AS (
    INSERT INTO failure_events (
        aircraft_id,
        aggregate_id,
        failure_date,
        failure_type,
        severity,
        description,
        status
    )
    SELECT
        aircraft_id,
        aggregate_id,
        failure_date,
        failure_type,
        severity,
        concat(
            'На воздушном судне ', tail_number,
            ' зафиксировано событие для агрегата ', serial_number,
            ' (', aggregate_type, ', ', coalesce(position, 'позиция не указана'), '). ',
            'Модель агрегата: ', coalesce(model, 'не указана'), '. ',
            'Текущий статус агрегата: ', aggregate_status, '.'
        ),
        CASE
            WHEN aggregate_status = 'Выведен из эксплуатации' THEN 'Закрыт'
            WHEN aggregate_status IN ('На диагностике', 'На ремонте') THEN 'В работе'
            ELSE 'Обнаружен'
        END
    FROM failure_candidates
    RETURNING failure_id, aggregate_id, failure_date
),
maintenance_candidates AS (
    SELECT
        a.aggregate_id,
        a.aircraft_id,
        ac.tail_number,
        a.serial_number,
        a.aggregate_type,
        a.position,
        a.model,
        a.status AS aggregate_status,
        coalesce(f.failure_date, DATE '2026-04-01' + (a.aggregate_id % 45)::int) AS base_date,
        CASE
            WHEN a.status = 'Требует проверки' THEN 'Диагностика'
            WHEN a.status = 'На диагностике' THEN 'Диагностика'
            WHEN a.status = 'На ремонте' THEN 'Внеплановый ремонт'
            WHEN a.status = 'На техническом обслуживании' THEN 'Плановое ТО'
            WHEN a.status = 'Выведен из эксплуатации' THEN 'Списание агрегата'
            ELSE 'Техническое обслуживание'
        END AS maintenance_type,
        CASE
            WHEN a.status = 'Требует проверки' THEN 'Проверка выявленного отклонения'
            WHEN a.status = 'На диагностике' THEN 'Уточнение причины неисправности'
            WHEN a.status = 'На ремонте' THEN 'Устранение неисправности агрегата'
            WHEN a.status = 'На техническом обслуживании' THEN 'Регламентное обслуживание'
            WHEN a.status = 'Выведен из эксплуатации' THEN 'Исчерпание ресурса и вывод из эксплуатации'
            ELSE 'Контроль технического состояния'
        END AS maintenance_reason,
        CASE
            WHEN a.status = 'Выведен из эксплуатации' THEN 'Завершено'
            WHEN a.status IN ('На диагностике', 'На ремонте', 'На техническом обслуживании') THEN 'В процессе'
            ELSE 'Запланировано'
        END AS maintenance_status,
        CASE
            WHEN a.status = 'Выведен из эксплуатации' THEN 'Агрегат выведен из эксплуатации; требуется замена или списание.'
            ELSE NULL
        END AS result
    FROM aggregates a
    JOIN aircraft ac ON ac.aircraft_id = a.aircraft_id
    LEFT JOIN inserted_failures f ON f.aggregate_id = a.aggregate_id
    WHERE a.status <> 'В эксплуатации'
)
INSERT INTO maintenance_events (
    aircraft_id,
    aggregate_id,
    failure_id,
    maintenance_type,
    maintenance_reason,
    planned_date,
    completed_date,
    description,
    result,
    status
)
SELECT
    m.aircraft_id,
    m.aggregate_id,
    f.failure_id,
    m.maintenance_type,
    m.maintenance_reason,
    CASE
        WHEN m.aggregate_status = 'Требует проверки' THEN m.base_date + 1
        ELSE m.base_date
    END AS planned_date,
    CASE
        WHEN m.aggregate_status = 'Выведен из эксплуатации' THEN m.base_date + 3
        ELSE NULL
    END AS completed_date,
    concat(
        'Мероприятие сформировано для агрегата ', m.serial_number,
        ' на воздушном судне ', m.tail_number,
        ' (', m.aggregate_type, ', ', coalesce(m.position, 'позиция не указана'), '). ',
        'Модель агрегата: ', coalesce(m.model, 'не указана'), '. ',
        'Основание: ', m.maintenance_reason, '.'
    ) AS description,
    m.result,
    m.maintenance_status
FROM maintenance_candidates m
LEFT JOIN inserted_failures f ON f.aggregate_id = m.aggregate_id
ORDER BY m.aircraft_id, m.aggregate_id;
