INSERT INTO customers (full_name, email, phone)
VALUES
    ('Tendai Moyo',     'tendai.moyo@gmaill.com',     '+263771000001'),
    ('Rudo Chikwanha',  'rudo.chikwanha@gmaill.com',  '+263772000002'),
    ('Farai Ndlovu',    'farai.ndlovu@gmaill.com',    '+263773000003'),
    ('Nyasha Mutasa',   'nyasha.mutasa@gmaill.com',   '+263774000004');  -- never sends: shows in query (c)

INSERT INTO recipients (customer_id, full_name, phone, country_code)
VALUES
    (1, 'Chipo Moyo',        '+263775100001', 'ZW'),  
    (1, 'Blessing Sibanda',  '+263775100002', 'ZW'),  
    (2, 'Tatenda Chikwanha', '+263775200001', 'ZW'),  
    (3, 'Kudzai Ndlovu',     '+263775300001', 'ZW'),  
    (4, 'Simba Mutasa',      '+263775400001', 'ZW');  


INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at, updated_at)
VALUES
    (1, 1,   10.00,  2.00,   12.00, 'PAID',      now() - interval '20 hours',   now() - interval '19 hours'),
    (1, 2,  100.00,  3.00,  103.00, 'PAID',      now() - interval '30 hours',   now() - interval '29 hours'),
    (1, 1,  250.00,  7.50,  257.50, 'PENDING',   now() - interval '3 hours',    now() - interval '3 hours'),  -- stuck (a)
    (1, 2,   66.67,  2.00,   68.67, 'PENDING',   now() - interval '10 minutes', now() - interval '10 minutes'), -- recent, not stuck
    (1, 1,  500.00, 15.00,  515.00, 'PAID',      now() - interval '40 days',    now() - interval '40 days'),  -- last month
    (2, 3, 1000.00, 30.00, 1030.00, 'PAID',      now() - interval '6 hours',    now() - interval '5 hours'),
    (2, 3,   50.00,  2.00,   52.00, 'FAILED',    now() - interval '8 hours',    now() - interval '8 hours'),
    (2, 3,  120.00,  3.60,  123.60, 'PENDING',   now() - interval '2 hours',    now() - interval '2 hours'),  -- stuck (a)
    (2, 3,  200.00,  6.00,  206.00, 'CANCELLED', now() - interval '12 hours',   now() - interval '11 hours'),
    (3, 4,   75.00,  2.25,   77.25, 'PAID',      now() - interval '4 hours',    now() - interval '4 hours'),
    (3, 4,  800.00, 24.00,  824.00, 'PAID',      now() - interval '35 days',    now() - interval '35 days'),  -- last month
    (3, 4,   35.00,  2.00,   37.00, 'PENDING',   now() - interval '26 hours',   now() - interval '26 hours'); -- stuck (a)
