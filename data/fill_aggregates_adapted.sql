-- Демонстрационное заполнение таблицы aggregates.
-- source_unit_number заполнен только для двигателей и используется для связи с NASA C-MAPSS.

INSERT INTO aggregates
(aircraft_id, serial_number, position, model, manufacturer, installation_date, total_cycles, status, source_unit_number, aggregate_type)
SELECT aircraft_id, 'RA89001-ENG-01', 'Левый двигатель', 'SaM146', 'PowerJet', '2013-03-15'::date, 2950, 'В эксплуатации', 1, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-89001'
UNION ALL
SELECT aircraft_id, 'RA89001-ENG-02', 'Правый двигатель', 'SaM146', 'PowerJet', '2013-03-15'::date, 2877, 'В эксплуатации', 2, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-89001'
UNION ALL
SELECT aircraft_id, 'RA89001-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2013-04-20'::date, 2851, 'Требует проверки', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-89001'
UNION ALL
SELECT aircraft_id, 'RA89001-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2013-04-20'::date, 2895, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-89001'
UNION ALL
SELECT aircraft_id, 'RA89001-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2013-04-20'::date, 2967, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-89001'
UNION ALL
SELECT aircraft_id, 'RA89001-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2013-04-20'::date, 2660, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-89001'
UNION ALL
SELECT aircraft_id, 'RA89001-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2013-04-20'::date, 2734, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-89001'
UNION ALL
SELECT aircraft_id, 'RA89001-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2013-04-20'::date, 2848, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-89001'
UNION ALL
SELECT aircraft_id, 'RA89001-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2013-04-20'::date, 2767, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-89001'
UNION ALL
SELECT aircraft_id, 'RA89001-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2013-04-20'::date, 2762, 'Требует проверки', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-89001'
UNION ALL
SELECT aircraft_id, 'RA89002-ENG-01', 'Левый двигатель', 'SaM146', 'PowerJet', '2015-03-15'::date, 2034, 'В эксплуатации', 3, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-89002'
UNION ALL
SELECT aircraft_id, 'RA89002-ENG-02', 'Правый двигатель', 'SaM146', 'PowerJet', '2015-03-15'::date, 2152, 'В эксплуатации', 4, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-89002'
UNION ALL
SELECT aircraft_id, 'RA89002-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2015-04-20'::date, 1837, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-89002'
UNION ALL
SELECT aircraft_id, 'RA89002-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2015-04-20'::date, 2088, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-89002'
UNION ALL
SELECT aircraft_id, 'RA89002-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2015-04-20'::date, 2044, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-89002'
UNION ALL
SELECT aircraft_id, 'RA89002-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2015-04-20'::date, 1885, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-89002'
UNION ALL
SELECT aircraft_id, 'RA89002-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2015-04-20'::date, 1897, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-89002'
UNION ALL
SELECT aircraft_id, 'RA89002-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2015-04-20'::date, 2146, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-89002'
UNION ALL
SELECT aircraft_id, 'RA89002-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2015-04-20'::date, 1854, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-89002'
UNION ALL
SELECT aircraft_id, 'RA89002-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2015-04-20'::date, 2087, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-89002'
UNION ALL
SELECT aircraft_id, 'RA89003-ENG-01', 'Левый двигатель', 'SaM146', 'PowerJet', '2015-03-15'::date, 1961, 'В эксплуатации', 5, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-89003'
UNION ALL
SELECT aircraft_id, 'RA89003-ENG-02', 'Правый двигатель', 'SaM146', 'PowerJet', '2015-03-15'::date, 1942, 'На техническом обслуживании', 6, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-89003'
UNION ALL
SELECT aircraft_id, 'RA89003-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2015-04-20'::date, 1910, 'На техническом обслуживании', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-89003'
UNION ALL
SELECT aircraft_id, 'RA89003-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2015-04-20'::date, 1866, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-89003'
UNION ALL
SELECT aircraft_id, 'RA89003-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2015-04-20'::date, 1712, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-89003'
UNION ALL
SELECT aircraft_id, 'RA89003-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2015-04-20'::date, 1803, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-89003'
UNION ALL
SELECT aircraft_id, 'RA89003-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2015-04-20'::date, 1852, 'На техническом обслуживании', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-89003'
UNION ALL
SELECT aircraft_id, 'RA89003-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2015-04-20'::date, 1867, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-89003'
UNION ALL
SELECT aircraft_id, 'RA89003-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2015-04-20'::date, 1728, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-89003'
UNION ALL
SELECT aircraft_id, 'RA89003-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2015-04-20'::date, 1841, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-89003'
UNION ALL
SELECT aircraft_id, 'RA89004-ENG-01', 'Левый двигатель', 'SaM146', 'PowerJet', '2016-03-15'::date, 2187, 'В эксплуатации', 7, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-89004'
UNION ALL
SELECT aircraft_id, 'RA89004-ENG-02', 'Правый двигатель', 'SaM146', 'PowerJet', '2016-03-15'::date, 2025, 'В эксплуатации', 8, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-89004'
UNION ALL
SELECT aircraft_id, 'RA89004-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2016-04-20'::date, 2080, 'Требует проверки', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-89004'
UNION ALL
SELECT aircraft_id, 'RA89004-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2016-04-20'::date, 1873, 'Требует проверки', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-89004'
UNION ALL
SELECT aircraft_id, 'RA89004-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2016-04-20'::date, 2078, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-89004'
UNION ALL
SELECT aircraft_id, 'RA89004-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2016-04-20'::date, 1964, 'Требует проверки', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-89004'
UNION ALL
SELECT aircraft_id, 'RA89004-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2016-04-20'::date, 1912, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-89004'
UNION ALL
SELECT aircraft_id, 'RA89004-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2016-04-20'::date, 1972, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-89004'
UNION ALL
SELECT aircraft_id, 'RA89004-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2016-04-20'::date, 2000, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-89004'
UNION ALL
SELECT aircraft_id, 'RA89004-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2016-04-20'::date, 2001, 'Требует проверки', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-89004'
UNION ALL
SELECT aircraft_id, 'RA64010-ENG-01', 'Левый двигатель', 'ПС-90А', 'Авиадвигатель', '2008-03-15'::date, 4119, 'В эксплуатации', 9, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-64010'
UNION ALL
SELECT aircraft_id, 'RA64010-ENG-02', 'Правый двигатель', 'ПС-90А', 'Авиадвигатель', '2008-03-15'::date, 4051, 'Требует проверки', 10, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-64010'
UNION ALL
SELECT aircraft_id, 'RA64010-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2008-04-20'::date, 3987, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-64010'
UNION ALL
SELECT aircraft_id, 'RA64010-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2008-04-20'::date, 4057, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-64010'
UNION ALL
SELECT aircraft_id, 'RA64010-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2008-04-20'::date, 4060, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-64010'
UNION ALL
SELECT aircraft_id, 'RA64010-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2008-04-20'::date, 3899, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-64010'
UNION ALL
SELECT aircraft_id, 'RA64010-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2008-04-20'::date, 4095, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-64010'
UNION ALL
SELECT aircraft_id, 'RA64010-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2008-04-20'::date, 3910, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-64010'
UNION ALL
SELECT aircraft_id, 'RA64010-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2008-04-20'::date, 3926, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-64010'
UNION ALL
SELECT aircraft_id, 'RA64010-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2008-04-20'::date, 3817, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-64010'
UNION ALL
SELECT aircraft_id, 'RA64032-ENG-01', 'Левый двигатель', 'ПС-90А', 'Авиадвигатель', '2009-03-15'::date, 3263, 'На диагностике', 11, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-64032'
UNION ALL
SELECT aircraft_id, 'RA64032-ENG-02', 'Правый двигатель', 'ПС-90А', 'Авиадвигатель', '2009-03-15'::date, 3220, 'В эксплуатации', 12, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-64032'
UNION ALL
SELECT aircraft_id, 'RA64032-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2009-04-20'::date, 3224, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-64032'
UNION ALL
SELECT aircraft_id, 'RA64032-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2009-04-20'::date, 3414, 'На диагностике', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-64032'
UNION ALL
SELECT aircraft_id, 'RA64032-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2009-04-20'::date, 3282, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-64032'
UNION ALL
SELECT aircraft_id, 'RA64032-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2009-04-20'::date, 3355, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-64032'
UNION ALL
SELECT aircraft_id, 'RA64032-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2009-04-20'::date, 3263, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-64032'
UNION ALL
SELECT aircraft_id, 'RA64032-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2009-04-20'::date, 3241, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-64032'
UNION ALL
SELECT aircraft_id, 'RA64032-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2009-04-20'::date, 3158, 'На диагностике', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-64032'
UNION ALL
SELECT aircraft_id, 'RA64032-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2009-04-20'::date, 3367, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-64032'
UNION ALL
SELECT aircraft_id, 'RA64524-ENG-01', 'Левый двигатель', 'ПС-90А', 'Авиадвигатель', '2010-03-15'::date, 3594, 'В эксплуатации', 13, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-64524'
UNION ALL
SELECT aircraft_id, 'RA64524-ENG-02', 'Правый двигатель', 'ПС-90А', 'Авиадвигатель', '2010-03-15'::date, 3617, 'В эксплуатации', 14, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-64524'
UNION ALL
SELECT aircraft_id, 'RA64524-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2010-04-20'::date, 3467, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-64524'
UNION ALL
SELECT aircraft_id, 'RA64524-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2010-04-20'::date, 3699, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-64524'
UNION ALL
SELECT aircraft_id, 'RA64524-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2010-04-20'::date, 3526, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-64524'
UNION ALL
SELECT aircraft_id, 'RA64524-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2010-04-20'::date, 3647, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-64524'
UNION ALL
SELECT aircraft_id, 'RA64524-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2010-04-20'::date, 3611, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-64524'
UNION ALL
SELECT aircraft_id, 'RA64524-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2010-04-20'::date, 3493, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-64524'
UNION ALL
SELECT aircraft_id, 'RA64524-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2010-04-20'::date, 3650, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-64524'
UNION ALL
SELECT aircraft_id, 'RA64524-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2010-04-20'::date, 3385, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-64524'
UNION ALL
SELECT aircraft_id, 'RA61701-ENG-01', 'Левый двигатель', 'Д-436-148', 'Мотор Сич', '2010-03-15'::date, 3956, 'В эксплуатации', 15, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-61701'
UNION ALL
SELECT aircraft_id, 'RA61701-ENG-02', 'Правый двигатель', 'Д-436-148', 'Мотор Сич', '2010-03-15'::date, 3949, 'В эксплуатации', 16, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-61701'
UNION ALL
SELECT aircraft_id, 'RA61701-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2010-04-20'::date, 4009, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-61701'
UNION ALL
SELECT aircraft_id, 'RA61701-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2010-04-20'::date, 4054, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-61701'
UNION ALL
SELECT aircraft_id, 'RA61701-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2010-04-20'::date, 3900, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-61701'
UNION ALL
SELECT aircraft_id, 'RA61701-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2010-04-20'::date, 3981, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-61701'
UNION ALL
SELECT aircraft_id, 'RA61701-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2010-04-20'::date, 3815, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-61701'
UNION ALL
SELECT aircraft_id, 'RA61701-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2010-04-20'::date, 3869, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-61701'
UNION ALL
SELECT aircraft_id, 'RA61701-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2010-04-20'::date, 3945, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-61701'
UNION ALL
SELECT aircraft_id, 'RA61701-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2010-04-20'::date, 3965, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-61701'
UNION ALL
SELECT aircraft_id, 'RA61702-ENG-01', 'Левый двигатель', 'Д-436-148', 'Мотор Сич', '2011-03-15'::date, 3581, 'Требует проверки', 17, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-61702'
UNION ALL
SELECT aircraft_id, 'RA61702-ENG-02', 'Правый двигатель', 'Д-436-148', 'Мотор Сич', '2011-03-15'::date, 3439, 'На техническом обслуживании', 18, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-61702'
UNION ALL
SELECT aircraft_id, 'RA61702-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2011-04-20'::date, 3295, 'На техническом обслуживании', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-61702'
UNION ALL
SELECT aircraft_id, 'RA61702-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2011-04-20'::date, 3317, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-61702'
UNION ALL
SELECT aircraft_id, 'RA61702-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2011-04-20'::date, 3553, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-61702'
UNION ALL
SELECT aircraft_id, 'RA61702-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2011-04-20'::date, 3474, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-61702'
UNION ALL
SELECT aircraft_id, 'RA61702-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2011-04-20'::date, 3330, 'На техническом обслуживании', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-61702'
UNION ALL
SELECT aircraft_id, 'RA61702-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2011-04-20'::date, 3376, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-61702'
UNION ALL
SELECT aircraft_id, 'RA61702-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2011-04-20'::date, 3557, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-61702'
UNION ALL
SELECT aircraft_id, 'RA61702-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2011-04-20'::date, 3592, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-61702'
UNION ALL
SELECT aircraft_id, 'RA73051-ENG-01', 'Левый двигатель', 'ПД-14', 'ОДК', '2022-03-15'::date, 799, 'В эксплуатации', 19, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-73051'
UNION ALL
SELECT aircraft_id, 'RA73051-ENG-02', 'Правый двигатель', 'ПД-14', 'ОДК', '2022-03-15'::date, 768, 'В эксплуатации', 20, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-73051'
UNION ALL
SELECT aircraft_id, 'RA73051-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2022-04-20'::date, 708, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-73051'
UNION ALL
SELECT aircraft_id, 'RA73051-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2022-04-20'::date, 542, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-73051'
UNION ALL
SELECT aircraft_id, 'RA73051-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2022-04-20'::date, 572, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-73051'
UNION ALL
SELECT aircraft_id, 'RA73051-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2022-04-20'::date, 659, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-73051'
UNION ALL
SELECT aircraft_id, 'RA73051-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2022-04-20'::date, 592, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-73051'
UNION ALL
SELECT aircraft_id, 'RA73051-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2022-04-20'::date, 723, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-73051'
UNION ALL
SELECT aircraft_id, 'RA73051-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2022-04-20'::date, 515, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-73051'
UNION ALL
SELECT aircraft_id, 'RA73051-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2022-04-20'::date, 818, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-73051'
UNION ALL
SELECT aircraft_id, 'RA73002-ENG-01', 'Левый двигатель', 'ПД-14', 'ОДК', '2023-03-15'::date, 738, 'В эксплуатации', 21, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-73002'
UNION ALL
SELECT aircraft_id, 'RA73002-ENG-02', 'Правый двигатель', 'ПД-14', 'ОДК', '2023-03-15'::date, 684, 'В эксплуатации', 22, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-73002'
UNION ALL
SELECT aircraft_id, 'RA73002-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2023-04-20'::date, 615, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-73002'
UNION ALL
SELECT aircraft_id, 'RA73002-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2023-04-20'::date, 562, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-73002'
UNION ALL
SELECT aircraft_id, 'RA73002-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2023-04-20'::date, 632, 'Требует проверки', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-73002'
UNION ALL
SELECT aircraft_id, 'RA73002-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2023-04-20'::date, 551, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-73002'
UNION ALL
SELECT aircraft_id, 'RA73002-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2023-04-20'::date, 599, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-73002'
UNION ALL
SELECT aircraft_id, 'RA73002-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2023-04-20'::date, 523, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-73002'
UNION ALL
SELECT aircraft_id, 'RA73002-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2023-04-20'::date, 618, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-73002'
UNION ALL
SELECT aircraft_id, 'RA73002-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2023-04-20'::date, 685, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-73002'
UNION ALL
SELECT aircraft_id, 'RA96016-ENG-01', 'Двигатель №1', 'ПС-90А', 'Авиадвигатель', '2006-03-15'::date, 4489, 'В эксплуатации', 23, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA96016-ENG-02', 'Двигатель №2', 'ПС-90А', 'Авиадвигатель', '2006-03-15'::date, 4426, 'В эксплуатации', 24, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA96016-ENG-03', 'Двигатель №3', 'ПС-90А', 'Авиадвигатель', '2006-03-15'::date, 4321, 'В эксплуатации', 25, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA96016-ENG-04', 'Двигатель №4', 'ПС-90А', 'Авиадвигатель', '2006-03-15'::date, 4367, 'В эксплуатации', 26, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA96016-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2006-04-20'::date, 4391, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA96016-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2006-04-20'::date, 4414, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA96016-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2006-04-20'::date, 4243, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA96016-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2006-04-20'::date, 4348, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA96016-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2006-04-20'::date, 4197, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA96016-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2006-04-20'::date, 4444, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA96016-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2006-04-20'::date, 4346, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA96016-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2006-04-20'::date, 4433, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-96016'
UNION ALL
SELECT aircraft_id, 'RA76511-ENG-01', 'Двигатель №1', 'Д-30КП-2', 'ОДК-Пермские моторы', '2002-03-15'::date, 4654, 'На ремонте', 27, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-ENG-02', 'Двигатель №2', 'Д-30КП-2', 'ОДК-Пермские моторы', '2002-03-15'::date, 4631, 'В эксплуатации', 28, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-ENG-03', 'Двигатель №3', 'Д-30КП-2', 'ОДК-Пермские моторы', '2002-03-15'::date, 4729, 'На ремонте', 29, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-ENG-04', 'Двигатель №4', 'Д-30КП-2', 'ОДК-Пермские моторы', '2002-03-15'::date, 4693, 'В эксплуатации', 30, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2002-04-20'::date, 4806, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2002-04-20'::date, 4644, 'На ремонте', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2002-04-20'::date, 4810, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2002-04-20'::date, 4664, 'На ремонте', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2002-04-20'::date, 4632, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2002-04-20'::date, 4811, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2002-04-20'::date, 4693, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2002-04-20'::date, 4816, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA76511-CARGO-01', 'Грузовая рампа и погрузочное оборудование', 'Грузовая система Ил-76ТД', 'Ильюшин', '2002-05-10'::date, 4818, 'На ремонте', NULL, 'Грузовая система' FROM aircraft WHERE tail_number = 'RA-76511'
UNION ALL
SELECT aircraft_id, 'RA85185-ENG-01', 'Левый двигатель', 'CFM56-5B', 'CFM International', '2012-03-15'::date, 2719, 'В эксплуатации', 31, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-85185'
UNION ALL
SELECT aircraft_id, 'RA85185-ENG-02', 'Правый двигатель', 'CFM56-5B', 'CFM International', '2012-03-15'::date, 2724, 'В эксплуатации', 32, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-85185'
UNION ALL
SELECT aircraft_id, 'RA85185-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2012-04-20'::date, 2595, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-85185'
UNION ALL
SELECT aircraft_id, 'RA85185-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2012-04-20'::date, 2607, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-85185'
UNION ALL
SELECT aircraft_id, 'RA85185-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2012-04-20'::date, 2558, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-85185'
UNION ALL
SELECT aircraft_id, 'RA85185-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2012-04-20'::date, 2769, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-85185'
UNION ALL
SELECT aircraft_id, 'RA85185-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2012-04-20'::date, 2685, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-85185'
UNION ALL
SELECT aircraft_id, 'RA85185-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2012-04-20'::date, 2658, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-85185'
UNION ALL
SELECT aircraft_id, 'RA85185-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2012-04-20'::date, 2661, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-85185'
UNION ALL
SELECT aircraft_id, 'RA85185-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2012-04-20'::date, 2610, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-85185'
UNION ALL
SELECT aircraft_id, 'RA85186-ENG-01', 'Левый двигатель', 'V2500', 'International Aero Engines', '2015-03-15'::date, 2735, 'В эксплуатации', 33, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-85186'
UNION ALL
SELECT aircraft_id, 'RA85186-ENG-02', 'Правый двигатель', 'V2500', 'International Aero Engines', '2015-03-15'::date, 2768, 'Требует проверки', 34, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-85186'
UNION ALL
SELECT aircraft_id, 'RA85186-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2015-04-20'::date, 2705, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-85186'
UNION ALL
SELECT aircraft_id, 'RA85186-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2015-04-20'::date, 2756, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-85186'
UNION ALL
SELECT aircraft_id, 'RA85186-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2015-04-20'::date, 2699, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-85186'
UNION ALL
SELECT aircraft_id, 'RA85186-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2015-04-20'::date, 2884, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-85186'
UNION ALL
SELECT aircraft_id, 'RA85186-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2015-04-20'::date, 2915, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-85186'
UNION ALL
SELECT aircraft_id, 'RA85186-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2015-04-20'::date, 2791, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-85186'
UNION ALL
SELECT aircraft_id, 'RA85186-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2015-04-20'::date, 2879, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-85186'
UNION ALL
SELECT aircraft_id, 'RA85186-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2015-04-20'::date, 2655, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-85186'
UNION ALL
SELECT aircraft_id, 'RA67251-ENG-01', 'Левый двигатель', 'CFM56-7B', 'CFM International', '2011-03-15'::date, 3529, 'В эксплуатации', 35, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-67251'
UNION ALL
SELECT aircraft_id, 'RA67251-ENG-02', 'Правый двигатель', 'CFM56-7B', 'CFM International', '2011-03-15'::date, 3449, 'В эксплуатации', 36, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-67251'
UNION ALL
SELECT aircraft_id, 'RA67251-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2011-04-20'::date, 3444, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-67251'
UNION ALL
SELECT aircraft_id, 'RA67251-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2011-04-20'::date, 3403, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-67251'
UNION ALL
SELECT aircraft_id, 'RA67251-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2011-04-20'::date, 3469, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-67251'
UNION ALL
SELECT aircraft_id, 'RA67251-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2011-04-20'::date, 3347, 'Требует проверки', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-67251'
UNION ALL
SELECT aircraft_id, 'RA67251-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2011-04-20'::date, 3284, 'Требует проверки', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-67251'
UNION ALL
SELECT aircraft_id, 'RA67251-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2011-04-20'::date, 3392, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-67251'
UNION ALL
SELECT aircraft_id, 'RA67251-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2011-04-20'::date, 3423, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-67251'
UNION ALL
SELECT aircraft_id, 'RA67251-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2011-04-20'::date, 3516, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-67251'
UNION ALL
SELECT aircraft_id, 'RA67252-ENG-01', 'Левый двигатель', 'CFM56-7B', 'CFM International', '2013-03-15'::date, 2825, 'На диагностике', 37, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-67252'
UNION ALL
SELECT aircraft_id, 'RA67252-ENG-02', 'Правый двигатель', 'CFM56-7B', 'CFM International', '2013-03-15'::date, 2700, 'В эксплуатации', 38, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-67252'
UNION ALL
SELECT aircraft_id, 'RA67252-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2013-04-20'::date, 2546, 'Требует проверки', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-67252'
UNION ALL
SELECT aircraft_id, 'RA67252-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2013-04-20'::date, 2707, 'На диагностике', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-67252'
UNION ALL
SELECT aircraft_id, 'RA67252-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2013-04-20'::date, 2519, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-67252'
UNION ALL
SELECT aircraft_id, 'RA67252-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2013-04-20'::date, 2618, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-67252'
UNION ALL
SELECT aircraft_id, 'RA67252-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2013-04-20'::date, 2780, 'Требует проверки', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-67252'
UNION ALL
SELECT aircraft_id, 'RA67252-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2013-04-20'::date, 2505, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-67252'
UNION ALL
SELECT aircraft_id, 'RA67252-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2013-04-20'::date, 2794, 'На диагностике', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-67252'
UNION ALL
SELECT aircraft_id, 'RA67252-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2013-04-20'::date, 2734, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-67252'
UNION ALL
SELECT aircraft_id, 'RA82045-ENG-01', 'Левый двигатель', 'CF34-10E', 'GE Aviation', '2016-03-15'::date, 2406, 'В эксплуатации', 39, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-82045'
UNION ALL
SELECT aircraft_id, 'RA82045-ENG-02', 'Правый двигатель', 'CF34-10E', 'GE Aviation', '2016-03-15'::date, 2459, 'В эксплуатации', 40, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-82045'
UNION ALL
SELECT aircraft_id, 'RA82045-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2016-04-20'::date, 2323, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-82045'
UNION ALL
SELECT aircraft_id, 'RA82045-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2016-04-20'::date, 2510, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-82045'
UNION ALL
SELECT aircraft_id, 'RA82045-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2016-04-20'::date, 2230, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-82045'
UNION ALL
SELECT aircraft_id, 'RA82045-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2016-04-20'::date, 2385, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-82045'
UNION ALL
SELECT aircraft_id, 'RA82045-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2016-04-20'::date, 2262, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-82045'
UNION ALL
SELECT aircraft_id, 'RA82045-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2016-04-20'::date, 2507, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-82045'
UNION ALL
SELECT aircraft_id, 'RA82045-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2016-04-20'::date, 2342, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-82045'
UNION ALL
SELECT aircraft_id, 'RA82045-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2016-04-20'::date, 2317, 'Требует проверки', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-82045'
UNION ALL
SELECT aircraft_id, 'RA82046-ENG-01', 'Левый двигатель', 'CF34-10E', 'GE Aviation', '2018-03-15'::date, 1407, 'В эксплуатации', 41, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-82046'
UNION ALL
SELECT aircraft_id, 'RA82046-ENG-02', 'Правый двигатель', 'CF34-10E', 'GE Aviation', '2018-03-15'::date, 1513, 'В эксплуатации', 42, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-82046'
UNION ALL
SELECT aircraft_id, 'RA82046-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2018-04-20'::date, 1504, 'В эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-82046'
UNION ALL
SELECT aircraft_id, 'RA82046-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2018-04-20'::date, 1448, 'В эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-82046'
UNION ALL
SELECT aircraft_id, 'RA82046-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2018-04-20'::date, 1519, 'В эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-82046'
UNION ALL
SELECT aircraft_id, 'RA82046-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2018-04-20'::date, 1517, 'В эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-82046'
UNION ALL
SELECT aircraft_id, 'RA82046-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2018-04-20'::date, 1318, 'В эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-82046'
UNION ALL
SELECT aircraft_id, 'RA82046-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2018-04-20'::date, 1336, 'В эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-82046'
UNION ALL
SELECT aircraft_id, 'RA82046-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2018-04-20'::date, 1264, 'В эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-82046'
UNION ALL
SELECT aircraft_id, 'RA82046-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2018-04-20'::date, 1425, 'В эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-82046'
UNION ALL
SELECT aircraft_id, 'RA31130-ENG-01', 'Левый двигатель', 'Д-436ТП', 'Мотор Сич', '2007-03-15'::date, 4829, 'Выведен из эксплуатации', 43, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-31130'
UNION ALL
SELECT aircraft_id, 'RA31130-ENG-02', 'Правый двигатель', 'Д-436ТП', 'Мотор Сич', '2007-03-15'::date, 4852, 'Выведен из эксплуатации', 44, 'Двигатель' FROM aircraft WHERE tail_number = 'RA-31130'
UNION ALL
SELECT aircraft_id, 'RA31130-APU-01', 'Хвостовой отсек', 'Вспомогательная силовая установка', 'Honeywell / Safran', '2007-04-20'::date, 4859, 'Выведен из эксплуатации', NULL, 'ВСУ' FROM aircraft WHERE tail_number = 'RA-31130'
UNION ALL
SELECT aircraft_id, 'RA31130-HYD-01', 'Бортовая система', 'Бортовая гидросистема', 'Parker Aerospace / Liebherr', '2007-04-20'::date, 4697, 'Выведен из эксплуатации', NULL, 'Гидросистема' FROM aircraft WHERE tail_number = 'RA-31130'
UNION ALL
SELECT aircraft_id, 'RA31130-FUEL-01', 'Крыльевые и центральные баки', 'Система подачи и хранения топлива', 'Zodiac Aerospace / Eaton', '2007-04-20'::date, 4706, 'Выведен из эксплуатации', NULL, 'Топливная система' FROM aircraft WHERE tail_number = 'RA-31130'
UNION ALL
SELECT aircraft_id, 'RA31130-GEAR-01', 'Носовая и основные стойки', 'Носовая и основные стойки шасси', 'Safran Landing Systems', '2007-04-20'::date, 4945, 'Выведен из эксплуатации', NULL, 'Шасси' FROM aircraft WHERE tail_number = 'RA-31130'
UNION ALL
SELECT aircraft_id, 'RA31130-ACS-01', 'Бортовая система', 'Система кондиционирования и наддува', 'Liebherr Aerospace', '2007-04-20'::date, 4897, 'Выведен из эксплуатации', NULL, 'Система кондиционирования' FROM aircraft WHERE tail_number = 'RA-31130'
UNION ALL
SELECT aircraft_id, 'RA31130-ELEC-01', 'Бортовая система', 'Система электроснабжения', 'Thales / Collins Aerospace', '2007-04-20'::date, 4733, 'Выведен из эксплуатации', NULL, 'Электросистема' FROM aircraft WHERE tail_number = 'RA-31130'
UNION ALL
SELECT aircraft_id, 'RA31130-AVN-01', 'Комплекс БРЭО', 'Комплекс БРЭО', 'Thales / Honeywell', '2007-04-20'::date, 4830, 'Выведен из эксплуатации', NULL, 'Авионика' FROM aircraft WHERE tail_number = 'RA-31130'
UNION ALL
SELECT aircraft_id, 'RA31130-ANTIICE-01', 'Крыло и воздухозаборники', 'Система защиты от обледенения', 'Goodrich / Liebherr', '2007-04-20'::date, 4925, 'Выведен из эксплуатации', NULL, 'Противообледенительная система' FROM aircraft WHERE tail_number = 'RA-31130';

