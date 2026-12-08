"""Synthetic data for the AI/BI workshop (Distribuidora Brasil). Used by 01_Setup_and_Agenda."""

def statements(FQ):
    # Data generator for the AI/BI workshop: a Brazilian B2B distributor of AB InBev, PepsiCo and Mondelez products.
    # This file is embedded into 01_Setup_and_Agenda (FILE_CONTENT) and also used by the local test harness.
    # It expects FQ (quoted catalog.schema) and spark in scope.

    DATA_END = "2026-11-30"

    def u(*parts):
        """Deterministic uniform [0,1) from a hash of SQL expressions; parts starting with '#' are string salts."""
        exprs = [("'" + x[1:] + "'") if x.startswith("#") else x for x in parts]
        return "(pmod(abs(hash(" + ", ".join(exprs) + ")), 1000000) / 1000000.0)"

    DATAGEN_SQL = [
    ("stg_suppliers", f"""
    SELECT * FROM VALUES
      (1, 'AB InBev', 'Ambev - Sao Paulo, SP', 30),
      (2, 'PepsiCo', 'PepsiCo do Brasil - Sao Paulo, SP', 45),
      (3, 'Mondelez', 'Mondelez Brasil - Curitiba, PR', 60)
    AS t(supplier_key, supplier_name, supplier_office, supplier_payment_terms_days)"""),

    ("stg_products", f"""
    SELECT * FROM VALUES
      ( 1,'AMB-BRA-350','Brahma Chopp Lata 350ml cx12','Brahma','Beer',1,'12 x 350ml',38.90,0.80,10),
      ( 2,'AMB-SKO-350','Skol Pilsen Lata 350ml cx12','Skol','Beer',1,'12 x 350ml',36.90,0.80,10),
      ( 3,'AMB-BUD-350','Budweiser Lata 350ml cx12','Budweiser','Beer',1,'12 x 350ml',46.90,0.79,6),
      ( 4,'AMB-STE-330','Stella Artois Long Neck 330ml cx24','Stella Artois','Beer',1,'24 x 330ml',139.90,0.77,4),
      ( 5,'AMB-COR-330','Corona Extra Long Neck 330ml cx24','Corona','Beer',1,'24 x 330ml',149.90,0.77,4),
      ( 6,'AMB-MIC-330','Michelob Ultra Long Neck 330ml cx24','Michelob Ultra','Beer',1,'24 x 330ml',134.90,0.77,3),
      ( 7,'AMB-SPA-350','Spaten Lata 350ml cx12','Spaten','Beer',1,'12 x 350ml',49.90,0.79,4),
      ( 8,'AMB-ORI-600','Original Garrafa 600ml cx24','Original','Beer',1,'24 x 600ml',189.90,0.78,4),
      ( 9,'AMB-BRZ-350','Brahma Zero Lata 350ml cx12','Brahma','Beer',1,'12 x 350ml',41.90,0.79,2),
      (10,'AMB-GUA-2L','Guarana Antarctica 2L cx6','Guarana Antarctica','Soft Drinks',1,'6 x 2L',47.90,0.76,7),
      (11,'AMB-GUA-350','Guarana Antarctica Lata 350ml cx12','Guarana Antarctica','Soft Drinks',1,'12 x 350ml',34.90,0.76,5),
      (13,'PEP-PEP-2L','Pepsi 2L cx6','Pepsi','Soft Drinks',2,'6 x 2L',44.90,0.76,6),
      (14,'PEP-PBK-350','Pepsi Black Lata 350ml cx12','Pepsi','Soft Drinks',2,'12 x 350ml',33.90,0.76,4),
      (15,'PEP-GAT-500','Gatorade Limao 500ml cx6','Gatorade','Isotonics & Water',2,'6 x 500ml',35.90,0.72,5),
      (16,'PEP-H2O-500','H2OH! Limao 500ml cx12','H2OH!','Isotonics & Water',2,'12 x 500ml',47.90,0.73,3),
      (17,'PEP-LAY-80','Lay''s Classica 80g cx24','Lay''s','Salty Snacks',2,'24 x 80g',215.90,0.69,4),
      (18,'PEP-DOR-75','Doritos Queijo Nacho 75g cx24','Doritos','Salty Snacks',2,'24 x 75g',229.90,0.68,5),
      (19,'PEP-RUF-76','Ruffles Original 76g cx24','Ruffles','Salty Snacks',2,'24 x 76g',215.90,0.69,4),
      (20,'PEP-CHE-45','Cheetos Requeijao 45g cx40','Cheetos','Salty Snacks',2,'40 x 45g',179.90,0.69,4),
      (21,'PEP-FAN-59','Fandangos Presunto 59g cx30','Fandangos','Salty Snacks',2,'30 x 59g',159.90,0.70,3),
      (22,'PEP-TDY-200','Toddynho 200ml cx27','Toddynho','Powdered & Breakfast',2,'27 x 200ml',62.90,0.72,4),
      (23,'PEP-TOD-370','Toddy Achocolatado 370g cx12','Toddy','Powdered & Breakfast',2,'12 x 370g',149.90,0.73,3),
      (24,'PEP-QUA-250','Quaker Aveia em Flocos 250g cx12','Quaker','Powdered & Breakfast',2,'12 x 250g',99.90,0.72,2),
      (25,'MDZ-ORE-90','Oreo Original 90g cx48','Oreo','Biscuits',3,'48 x 90g',189.90,0.71,5),
      (26,'MDZ-CLS-144','Club Social Original 144g cx24','Club Social','Biscuits',3,'24 x 144g',159.90,0.72,4),
      (27,'MDZ-BEL-75','Belvita Cereais 75g cx30','Belvita','Biscuits',3,'30 x 75g',149.90,0.72,2),
      (28,'MDZ-LAC-80','Lacta Ao Leite 80g cx17','Lacta','Chocolate',3,'17 x 80g',119.90,0.67,5),
      (29,'MDZ-DIA-80','Diamante Negro 80g cx17','Diamante Negro','Chocolate',3,'17 x 80g',122.90,0.67,3),
      (30,'MDZ-BIS-100','Bis Xtra Ao Leite 100g cx40','Bis','Chocolate',3,'40 x 100g',289.90,0.66,4),
      (31,'MDZ-SON-1K','Sonho de Valsa Bombom 1kg cx5','Sonho de Valsa','Chocolate',3,'5 x 1kg',319.90,0.66,2),
      (32,'MDZ-TOB-100','Toblerone 100g cx20','Toblerone','Chocolate',3,'20 x 100g',239.90,0.65,2),
      (33,'MDZ-OVO-180','Ovo de Pascoa Lacta 180g cx6','Lacta','Chocolate',3,'6 x 180g',359.90,0.62,8),
      (34,'MDZ-TRI-8','Trident Menta 8g display 21un','Trident','Confectionery',3,'21 x 8g',47.90,0.64,5),
      (35,'MDZ-HAL-28','Halls Extra Forte 28g display 21un','Halls','Confectionery',3,'21 x 28g',44.90,0.64,5),
      (36,'MDZ-TAN-18','Tang Laranja 18g display 15un','Tang','Powdered & Breakfast',3,'15 x 18g',19.90,0.68,4)
    AS t(product_key, sku, product_name, brand, category, supplier_key, pack_size, list_price_case, cost_ratio, base_weight)"""),

    ("stg_states", f"""
    SELECT * FROM VALUES
      ('SP','Sao Paulo','Southeast',22.0,1,2),('RJ','Rio de Janeiro','Southeast',9.0,3,2),('MG','Minas Gerais','Southeast',10.0,2,2),
      ('ES','Espirito Santo','Southeast',2.0,2,3),('PR','Parana','South',6.0,4,3),('SC','Santa Catarina','South',4.0,4,3),
      ('RS','Rio Grande do Sul','South',6.0,4,3),('BA','Bahia','Northeast',6.0,5,4),('PE','Pernambuco','Northeast',4.0,5,3),
      ('CE','Ceara','Northeast',4.0,5,4),('MA','Maranhao','Northeast',2.0,5,5),('PB','Paraiba','Northeast',1.5,5,4),
      ('RN','Rio Grande do Norte','Northeast',1.5,5,4),('AL','Alagoas','Northeast',1.0,5,4),('SE','Sergipe','Northeast',1.0,5,4),
      ('PI','Piaui','Northeast',1.0,5,5),('GO','Goias','Central-West',3.5,6,2),('DF','Distrito Federal','Central-West',2.0,6,2),
      ('MT','Mato Grosso','Central-West',2.0,6,4),('MS','Mato Grosso do Sul','Central-West',1.5,6,4),('TO','Tocantins','North',0.7,6,5),
      ('PA','Para','North',3.0,7,5),('AM','Amazonas','North',2.0,7,3),('RO','Rondonia','North',0.8,7,6),
      ('AC','Acre','North',0.4,7,7),('AP','Amapa','North',0.3,7,7),('RR','Roraima','North',0.3,7,7)
    AS t(state_code, state_name, region, customer_weight, dc_key, lead_time_days)"""),

    ("stg_cities", f"""
    SELECT * FROM VALUES
      ('SP','Sao Paulo',0.50),('SP','Campinas',0.15),('SP','Ribeirao Preto',0.10),('SP','Santos',0.10),('SP','Sao Jose dos Campos',0.15),
      ('RJ','Rio de Janeiro',0.75),('RJ','Niteroi',0.25),('MG','Belo Horizonte',0.60),('MG','Uberlandia',0.20),('MG','Juiz de Fora',0.20),
      ('ES','Vitoria',1.0),('PR','Curitiba',0.65),('PR','Londrina',0.35),('SC','Florianopolis',0.50),('SC','Joinville',0.50),
      ('RS','Porto Alegre',0.70),('RS','Caxias do Sul',0.30),('BA','Salvador',0.70),('BA','Feira de Santana',0.30),
      ('PE','Recife',0.75),('PE','Caruaru',0.25),('CE','Fortaleza',0.80),('CE','Juazeiro do Norte',0.20),('MA','Sao Luis',1.0),
      ('PB','Joao Pessoa',1.0),('RN','Natal',1.0),('AL','Maceio',1.0),('SE','Aracaju',1.0),('PI','Teresina',1.0),
      ('GO','Goiania',0.70),('GO','Anapolis',0.30),('DF','Brasilia',1.0),('MT','Cuiaba',1.0),('MS','Campo Grande',1.0),
      ('TO','Palmas',1.0),('PA','Belem',1.0),('AM','Manaus',1.0),('RO','Porto Velho',1.0),('AC','Rio Branco',1.0),
      ('AP','Macapa',1.0),('RR','Boa Vista',1.0)
    AS t(state_code, city, city_weight)"""),

    ("stg_distribution_centers", f"""
    SELECT * FROM VALUES
      (1,'CD Jundiai','Jundiai','SP','Southeast',0.05),(2,'CD Contagem','Contagem','MG','Southeast',0.07),
      (3,'CD Duque de Caxias','Duque de Caxias','RJ','Southeast',0.09),(4,'CD Curitiba','Curitiba','PR','South',0.05),
      (5,'CD Recife','Recife','PE','Northeast',0.11),(6,'CD Goiania','Goiania','GO','Central-West',0.08),
      (7,'CD Manaus','Manaus','AM','North',0.17)
    AS t(dc_key, dc_name, dc_city, dc_state, dc_region, base_late_rate)"""),

    ("stg_sales_reps", f"""
    WITH r AS (SELECT region, n FROM VALUES ('Southeast',16),('South',6),('Northeast',9),('Central-West',5),('North',4) AS t(region, n)),
    s AS (SELECT region, slot FROM r LATERAL VIEW explode(sequence(0, n - 1)) x AS slot)
    SELECT row_number() OVER (ORDER BY region, slot) AS rep_key, region, slot,
           concat(element_at(array('Ana','Bruno','Carla','Diego','Eduarda','Felipe','Gabriela','Henrique','Isabela','Joao',
                                   'Larissa','Marcos','Natalia','Otavio','Paula','Rafael','Sofia','Thiago','Vanessa','Lucas'),
                             CAST(pmod(abs(hash(region, slot, 'f')), 20) + 1 AS INT)), ' ',
                  element_at(array('Silva','Santos','Oliveira','Souza','Costa','Pereira','Almeida','Ferreira','Ribeiro','Carvalho',
                                   'Gomes','Martins','Araujo','Lima','Barbosa','Rocha'),
                             CAST(pmod(abs(hash(region, slot, 'l')), 16) + 1 AS INT))) AS rep_name
    FROM s"""),

    ("stg_customers", f"""
    WITH base AS (
      SELECT id AS customer_key, {u('id', '#ch')} AS u_ch, {u('id', '#tier')} AS u_tier, {u('id', '#st')} AS u_st,
             {u('id', '#city')} AS u_city, {u('id', '#on')} AS u_on, {u('id', '#churn')} AS u_churn, {u('id', '#pay')} AS u_pay
      FROM range(1, 5001)),
    ch AS (
      SELECT *, CASE WHEN u_ch < 0.30 THEN 'Supermarket' WHEN u_ch < 0.50 THEN 'Convenience Store'
                     WHEN u_ch < 0.80 THEN 'Bar & Restaurant' WHEN u_ch < 0.88 THEN 'Cash & Carry' ELSE 'Pharmacy' END AS channel
      FROM base),
    tiered AS (
      SELECT *, CASE
         WHEN channel IN ('Supermarket', 'Cash & Carry') THEN CASE WHEN u_tier < 0.08 THEN 'Key Account' WHEN u_tier < 0.43 THEN 'Mid-Market' ELSE 'Independent' END
         WHEN channel = 'Pharmacy' THEN CASE WHEN u_tier < 0.03 THEN 'Key Account' WHEN u_tier < 0.28 THEN 'Mid-Market' ELSE 'Independent' END
         WHEN channel = 'Convenience Store' THEN CASE WHEN u_tier < 0.01 THEN 'Key Account' WHEN u_tier < 0.21 THEN 'Mid-Market' ELSE 'Independent' END
         ELSE CASE WHEN u_tier < 0.15 THEN 'Mid-Market' ELSE 'Independent' END END AS customer_tier
      FROM ch),
    st AS (
      SELECT state_code, region, SUM(customer_weight) OVER (ORDER BY state_code) / SUM(customer_weight) OVER () AS hi,
             (SUM(customer_weight) OVER (ORDER BY state_code) - customer_weight) / SUM(customer_weight) OVER () AS lo
      FROM {FQ}.stg_states),
    ct AS (
      SELECT state_code, city, SUM(city_weight) OVER (PARTITION BY state_code ORDER BY city) AS hi,
             SUM(city_weight) OVER (PARTITION BY state_code ORDER BY city) - city_weight AS lo
      FROM {FQ}.stg_cities),
    placed AS (
      SELECT t.*, st.state_code, st.region, ct.city
      FROM tiered t
      JOIN st ON t.u_st >= st.lo AND t.u_st < st.hi
      JOIN ct ON ct.state_code = st.state_code AND t.u_city >= ct.lo AND t.u_city < ct.hi),
    reps AS (SELECT region, slot, rep_key, rep_name, COUNT(*) OVER (PARTITION BY region) AS n FROM {FQ}.stg_sales_reps)
    SELECT p.customer_key,
           concat(CASE p.channel
                    WHEN 'Supermarket' THEN element_at(array('Supermercado','Mercado','Supermercados'), CAST(pmod(abs(hash(p.customer_key, 1)), 3) + 1 AS INT))
                    WHEN 'Convenience Store' THEN element_at(array('Conveniencia','Emporio','Minimercado'), CAST(pmod(abs(hash(p.customer_key, 1)), 3) + 1 AS INT))
                    WHEN 'Bar & Restaurant' THEN element_at(array('Bar do','Restaurante','Boteco','Lanchonete','Choperia'), CAST(pmod(abs(hash(p.customer_key, 1)), 5) + 1 AS INT))
                    WHEN 'Cash & Carry' THEN element_at(array('Atacado','Atacarejo','Distribuidora'), CAST(pmod(abs(hash(p.customer_key, 1)), 3) + 1 AS INT))
                    ELSE element_at(array('Drogaria','Farmacia'), CAST(pmod(abs(hash(p.customer_key, 1)), 2) + 1 AS INT)) END, ' ',
                  element_at(array('Silva','Santos','Oliveira','Souza','Costa','Pereira','Almeida','Ferreira','Ribeiro','Carvalho','Gomes',
                                   'Martins','Araujo','Lima','Barbosa','Rocha','Bom Preco','Estrela','Popular','Sao Jorge','Boa Vista',
                                   'Nova Era','Primavera','Central','Real','Ideal','Uniao','Progresso'),
                             CAST(pmod(abs(hash(p.customer_key, 2)), 28) + 1 AS INT)),
                  ' ', CAST(p.customer_key AS STRING)) AS customer_name,
           p.channel, p.customer_tier, p.city, p.state_code, p.region, r.rep_key, r.rep_name AS sales_rep,
           CAST(CASE p.customer_tier WHEN 'Key Account' THEN 500000 WHEN 'Mid-Market' THEN 80000 ELSE 15000 END * (0.7 + p.u_pay) AS DECIMAL(12,2)) AS credit_limit,
           CASE p.customer_tier WHEN 'Key Account' THEN 60 WHEN 'Mid-Market' THEN 45 ELSE IF(p.u_pay < 0.5, 28, 35) END AS payment_terms_days,
           CASE WHEN p.u_pay < 0.80 THEN 'On time' WHEN p.u_pay < 0.95 THEN 'Slow' ELSE 'At risk' END AS payment_behavior,
           CASE WHEN p.u_on < 0.70 THEN date_add(DATE'2015-01-01', CAST(p.u_on / 0.70 * 2900 AS INT))
                ELSE date_add(DATE'2023-01-01', CAST((p.u_on - 0.70) / 0.30 * 1390 AS INT)) END AS onboard_date,
           CASE WHEN p.u_churn < 0.08 THEN date_add(DATE'2023-06-01', CAST(p.u_churn / 0.08 * 1240 AS INT)) END AS churn_date
    FROM placed p
    JOIN reps r ON r.region = p.region AND r.slot = pmod(abs(hash(p.customer_key, 'rep')), r.n)"""),

    ("stg_orders", f"""
    WITH m AS (SELECT explode(sequence(DATE'2023-01-01', DATE'2026-11-01', INTERVAL 1 MONTH)) AS order_month),
    cm AS (
      SELECT c.customer_key, c.customer_tier, c.channel, c.state_code, c.rep_key, m.order_month,
             months_between(m.order_month, DATE'2023-01-01') AS mi,
             CASE c.customer_tier WHEN 'Key Account' THEN 12 WHEN 'Mid-Market' THEN 4 ELSE 1.6 END
               * CASE c.channel WHEN 'Bar & Restaurant' THEN 1.5 WHEN 'Pharmacy' THEN 0.8 ELSE 1.0 END AS lambda
      FROM {FQ}.stg_customers c CROSS JOIN m
      WHERE m.order_month >= date_trunc('MONTH', c.onboard_date) AND (c.churn_date IS NULL OR m.order_month < c.churn_date)),
    n AS (SELECT *, CAST(FLOOR(lambda * (0.55 + 0.9 * {u('customer_key', 'order_month', '#n')})) AS INT) AS n_orders FROM cm),
    o AS (
      SELECT customer_key, customer_tier, channel, state_code, rep_key, order_month, mi, seq
      FROM n LATERAL VIEW explode(sequence(1, greatest(n_orders, 1))) x AS seq
      WHERE n_orders >= 1),
    d AS (
      SELECT o.*, CAST(o.customer_key * 100000 + o.mi * 100 + o.seq AS BIGINT) AS order_key,
             date_add(o.order_month, CAST(pmod(abs(hash(o.customer_key, o.order_month, o.seq)), day(last_day(o.order_month))) AS INT)) AS order_date,
             {u('o.customer_key', 'o.order_month', 'o.seq', '#s')} AS u_s, {u('o.customer_key', 'o.order_month', 'o.seq', '#c')} AS u_c
      FROM o)
    SELECT d.order_key, d.customer_key, d.order_date, s.dc_key, d.rep_key,
           CASE WHEN d.u_c < 0.50 THEN 'Frota Propria' WHEN d.u_c < 0.70 THEN 'Braspress' WHEN d.u_c < 0.88 THEN 'JSL Logistica' ELSE 'Jadlog' END AS carrier,
           CASE WHEN d.customer_tier = 'Key Account' AND d.u_s < 0.70 THEN 'EDI'
                WHEN d.u_s < 0.20 + 0.30 * d.mi / 46 THEN 'B2B Portal' ELSE 'Sales Rep' END AS order_channel,
           CASE WHEN pmod(abs(hash(d.order_key, 'x')), 100) < 2 THEN 'Cancelled'
                WHEN d.order_date > date_sub(DATE'{DATA_END}', 2) THEN 'Open'
                WHEN d.order_date > date_sub(DATE'{DATA_END}', 6) THEN 'Shipped'
                ELSE 'Delivered' END AS order_status
    FROM d JOIN {FQ}.stg_states s ON s.state_code = d.state_code"""),

    ("stg_order_lines", f"""
    WITH aff AS (
      SELECT * FROM VALUES
       ('Supermarket','Beer',1.0),('Supermarket','Soft Drinks',1.0),('Supermarket','Isotonics & Water',1.0),('Supermarket','Salty Snacks',1.0),
       ('Supermarket','Biscuits',1.0),('Supermarket','Chocolate',1.0),('Supermarket','Confectionery',1.0),('Supermarket','Powdered & Breakfast',1.0),
       ('Convenience Store','Beer',1.3),('Convenience Store','Soft Drinks',1.2),('Convenience Store','Isotonics & Water',1.2),('Convenience Store','Salty Snacks',1.3),
       ('Convenience Store','Biscuits',0.8),('Convenience Store','Chocolate',1.0),('Convenience Store','Confectionery',1.3),('Convenience Store','Powdered & Breakfast',0.5),
       ('Bar & Restaurant','Beer',3.0),('Bar & Restaurant','Soft Drinks',1.5),('Bar & Restaurant','Isotonics & Water',0.6),('Bar & Restaurant','Salty Snacks',1.0),
       ('Bar & Restaurant','Biscuits',0.1),('Bar & Restaurant','Chocolate',0.2),('Bar & Restaurant','Confectionery',0.4),('Bar & Restaurant','Powdered & Breakfast',0.05),
       ('Cash & Carry','Beer',1.2),('Cash & Carry','Soft Drinks',1.1),('Cash & Carry','Isotonics & Water',0.9),('Cash & Carry','Salty Snacks',1.0),
       ('Cash & Carry','Biscuits',1.2),('Cash & Carry','Chocolate',1.0),('Cash & Carry','Confectionery',0.9),('Cash & Carry','Powdered & Breakfast',1.3),
       ('Pharmacy','Beer',0.0),('Pharmacy','Soft Drinks',0.3),('Pharmacy','Isotonics & Water',1.5),('Pharmacy','Salty Snacks',0.2),
       ('Pharmacy','Biscuits',0.4),('Pharmacy','Chocolate',0.6),('Pharmacy','Confectionery',2.5),('Pharmacy','Powdered & Breakfast',0.6)
      AS t(channel, category, affinity)),
    pick AS (
      SELECT a.channel, p.product_key,
             SUM(p.base_weight * a.affinity) OVER (PARTITION BY a.channel ORDER BY p.product_key) / SUM(p.base_weight * a.affinity) OVER (PARTITION BY a.channel) AS hi,
             (SUM(p.base_weight * a.affinity) OVER (PARTITION BY a.channel ORDER BY p.product_key) - p.base_weight * a.affinity)
               / SUM(p.base_weight * a.affinity) OVER (PARTITION BY a.channel) AS lo
      FROM {FQ}.stg_products p JOIN aff a ON a.category = p.category WHERE a.affinity > 0),
    season AS (
      SELECT category, m AS month_num, element_at(f, m) AS season_factor FROM (
        SELECT * FROM VALUES
         ('Beer', array(1.30,1.35,1.05,0.95,0.90,0.85,0.85,0.90,0.95,1.05,1.15,1.40)),
         ('Soft Drinks', array(1.25,1.20,1.05,0.95,0.90,0.85,0.85,0.90,0.95,1.05,1.10,1.30)),
         ('Isotonics & Water', array(1.30,1.25,1.10,0.95,0.85,0.75,0.75,0.85,1.00,1.10,1.20,1.25)),
         ('Salty Snacks', array(1.05,1.10,1.00,0.95,0.95,1.00,1.00,0.95,0.95,1.00,1.00,1.10)),
         ('Biscuits', array(0.95,1.00,1.05,1.05,1.05,1.00,1.05,1.00,0.95,0.95,0.95,1.00)),
         ('Chocolate', array(0.85,0.95,1.60,1.50,0.95,1.00,1.00,0.95,0.95,1.15,1.00,1.20)),
         ('Confectionery', array(1.00,1.00,1.00,1.00,1.05,1.05,1.05,1.00,1.00,1.10,1.00,1.05)),
         ('Powdered & Breakfast', array(0.90,0.90,1.00,1.05,1.10,1.20,1.20,1.10,1.00,0.95,0.90,0.90))
        AS t(category, f)) LATERAL VIEW explode(sequence(1, 12)) x AS m),
    ord AS (
      SELECT o.*, c.channel, c.customer_tier, s.region, s.lead_time_days, dc.base_late_rate,
             CAST(FLOOR(CASE c.customer_tier WHEN 'Key Account' THEN 12 WHEN 'Mid-Market' THEN 7 ELSE 4 END
                        * CASE c.channel WHEN 'Bar & Restaurant' THEN 0.8 ELSE 1.0 END
                        * (0.6 + 0.8 * {u('o.order_key', '#nl')})) AS INT) AS n_lines
      FROM {FQ}.stg_orders o JOIN {FQ}.stg_customers c USING (customer_key) JOIN {FQ}.stg_states s ON s.state_code = c.state_code
      JOIN {FQ}.stg_distribution_centers dc ON dc.dc_key = o.dc_key),
    l AS (
      SELECT ord.*, line_number, {u('ord.order_key', 'line_number', '#p')} AS u_p
      FROM ord LATERAL VIEW explode(sequence(1, greatest(n_lines, 1))) x AS line_number),
    lp AS (
      SELECT l.*, p.product_key, p.category, p.supplier_key, p.list_price_case, p.cost_ratio,
             row_number() OVER (PARTITION BY l.order_key, p.product_key ORDER BY l.line_number) AS dup
      FROM l JOIN pick ON pick.channel = l.channel AND l.u_p >= pick.lo AND l.u_p < pick.hi
      JOIN {FQ}.stg_products p ON p.product_key = pick.product_key),
    calc AS (
      SELECT lp.*, se.season_factor,
             year(lp.order_date) - 2023 AS yi,
             months_between(date_trunc('MONTH', lp.order_date), DATE'2023-01-01') AS mi,
             CASE WHEN lp.category IN ('Beer', 'Salty Snacks') AND lp.order_date BETWEEN DATE'2026-06-01' AND DATE'2026-07-31' THEN 1.35 ELSE 1.0 END AS event_factor,
             {u('lp.order_key', 'lp.product_key', '#q')} AS u_q, {u('lp.order_key', 'lp.product_key', '#d')} AS u_d,
             {u('lp.order_key', 'lp.product_key', '#late')} AS u_late, {u('lp.order_key', 'lp.product_key', '#so')} AS u_so,
             {u('lp.order_key', 'lp.product_key', '#ret')} AS u_ret,
             pmod(abs(hash(lp.supplier_key, date_trunc('MONTH', lp.order_date))), 10) < 3 AS supplier_promo
      FROM lp JOIN season se ON se.category = lp.category AND se.month_num = month(lp.order_date)
      WHERE lp.dup = 1 AND (lp.product_key <> 33 OR month(lp.order_date) IN (2, 3, 4))),
    q AS (
      SELECT calc.*,
             CAST(greatest(1, ROUND(CASE customer_tier WHEN 'Key Account' THEN 35 WHEN 'Mid-Market' THEN 10 ELSE 3 END
                   * season_factor * event_factor * (1 + 0.06 * mi / 12) * sqrt(80 / list_price_case) * (0.5 + u_q))) AS INT) AS quantity_cases,
             ROUND(list_price_case * (1 + 0.055 * yi) * CASE customer_tier WHEN 'Key Account' THEN 0.94 WHEN 'Mid-Market' THEN 0.97 ELSE 1.0 END, 2) AS unit_price,
             ROUND(CASE customer_tier WHEN 'Key Account' THEN 0.04 WHEN 'Mid-Market' THEN 0.02 ELSE 0.0 END
                   + IF(supplier_promo, 0.08, 0.0) + 0.02 * u_d, 3) AS discount_pct,
             ROUND(list_price_case * cost_ratio * (1 + 0.05 * yi), 2) AS unit_cost,
             date_add(order_date, lead_time_days) AS promised_date,
             u_late < base_late_rate * CASE carrier WHEN 'Frota Propria' THEN 0.8 WHEN 'Braspress' THEN 1.0 WHEN 'JSL Logistica' THEN 1.1 ELSE 1.4 END
                      * CASE month(order_date) WHEN 12 THEN 1.8 WHEN 2 THEN 1.3 ELSE 1.0 END      -- Christmas peak, Carnival
                      -- operational events: CD Recife loses its main carrier contract (Feb-May 2026);
                      -- CD Manaus opens a river-route hub (from Jul 2025)
                      * CASE WHEN dc_key = 5 AND order_date BETWEEN DATE'2026-02-01' AND DATE'2026-05-31' THEN 3.0
                             WHEN dc_key = 7 AND order_date >= DATE'2025-07-01' THEN 0.45 ELSE 1.0 END AS is_late,
             u_so < CASE WHEN category = 'Chocolate' AND month(order_date) IN (3, 4) THEN 0.10
                         WHEN category = 'Beer' AND month(order_date) IN (12, 1) THEN 0.06 ELSE 0.035 END
                    * CASE dc_key WHEN 7 THEN 2.2 WHEN 5 THEN 1.5 WHEN 3 THEN 1.2 ELSE 1.0 END AS is_short
      FROM calc)
    SELECT order_key, line_number, product_key, supplier_key, customer_key, dc_key, order_date,
           quantity_cases, unit_price, discount_pct,
           CAST(quantity_cases * unit_price AS DECIMAL(14,2)) AS gross_amount,
           CAST(ROUND(quantity_cases * unit_price * (1 - discount_pct), 2) AS DECIMAL(14,2)) AS net_amount,
           CAST(quantity_cases * unit_cost AS DECIMAL(14,2)) AS cost_amount,
           promised_date,
           CASE WHEN order_status = 'Delivered'
                THEN date_add(promised_date, IF(is_late, 1 + CAST(pmod(abs(hash(order_key, product_key, 'dl')), 4) AS INT), -CAST(pmod(abs(hash(order_key, product_key, 'e')), 2) AS INT))) END AS delivery_date,
           CASE WHEN order_status = 'Cancelled' THEN 0
                WHEN order_status = 'Delivered' THEN IF(is_short, CAST(FLOOR(quantity_cases * (0.5 + 0.45 * u_q)) AS INT), quantity_cases) END AS delivered_cases,
           CASE WHEN order_status = 'Delivered' AND u_ret < IF(category = 'Beer', 0.05, 0.03)
                THEN greatest(1, CAST(FLOOR(quantity_cases * (0.1 + 0.3 * u_ret / 0.05)) AS INT)) ELSE 0 END AS returned_cases,
           order_status AS line_status
    FROM q"""),

    ("stg_sales_targets", f"""
    WITH months AS (SELECT explode(sequence(DATE'2023-01-01', DATE'2026-11-01', INTERVAL 1 MONTH)) AS target_month),
    regions AS (SELECT DISTINCT region FROM {FQ}.stg_states),
    act AS (
      SELECT s.region, CAST(date_trunc('MONTH', l.order_date) AS DATE) AS m, SUM(l.net_amount) AS net
      FROM {FQ}.stg_order_lines l JOIN {FQ}.stg_customers c USING (customer_key) JOIN {FQ}.stg_states s ON s.state_code = c.state_code
      WHERE l.line_status <> 'Cancelled' GROUP BY 1, 2)
    SELECT r.region, mo.target_month,
           CAST(ROUND(CASE WHEN year(mo.target_month) = 2023 THEN a0.net * (0.97 + 0.10 * {u('r.region', 'mo.target_month')})
                           ELSE ly.net * (CASE r.region WHEN 'Northeast' THEN 1.24 WHEN 'Southeast' THEN 1.17 ELSE 1.13 END + 0.08 * {u('r.region', 'mo.target_month')}) END, -3) AS DECIMAL(16,2)) AS target_net_revenue
    FROM regions r CROSS JOIN months mo
    LEFT JOIN act a0 ON a0.region = r.region AND a0.m = mo.target_month
    LEFT JOIN act ly ON ly.region = r.region AND ly.m = add_months(mo.target_month, -12)"""),

    ("stg_invoices", f"""
    WITH inv AS (
      SELECT l.order_key, l.customer_key, MAX(l.delivery_date) AS invoice_date,
             SUM(l.net_amount * l.delivered_cases / l.quantity_cases) AS amount
      FROM {FQ}.stg_order_lines l WHERE l.line_status = 'Delivered' GROUP BY 1, 2)
    SELECT i.order_key AS invoice_key, i.order_key, i.customer_key, i.invoice_date,
           date_add(i.invoice_date, c.payment_terms_days) AS due_date,
           CAST(ROUND(i.amount, 2) AS DECIMAL(14,2)) AS invoice_amount,
           CASE WHEN date_add(i.invoice_date, c.payment_terms_days + d.delay) <= DATE'{DATA_END}' AND NOT d.never
                THEN date_add(i.invoice_date, c.payment_terms_days + d.delay) END AS paid_date
    FROM inv i JOIN {FQ}.stg_customers c USING (customer_key)
    CROSS JOIN LATERAL (
      SELECT CASE c.payment_behavior
               WHEN 'On time' THEN CAST(-5 + 7 * {u('i.order_key', '#pd')} AS INT)
               WHEN 'Slow' THEN CAST(5 + 35 * {u('i.order_key', '#pd')} AS INT)
               ELSE CAST(30 + 60 * {u('i.order_key', '#pd')} AS INT) END AS delay,
             c.payment_behavior = 'At risk' AND {u('i.order_key', '#nv')} < 0.25 AS never) d"""),

    ("stg_ar_balance_snapshots", f"""
    WITH me AS (SELECT last_day(m) AS snapshot_date FROM (SELECT explode(sequence(DATE'2023-01-01', DATE'2026-11-01', INTERVAL 1 MONTH)) AS m)),
    open_at AS (
      SELECT i.customer_key, me.snapshot_date, i.invoice_amount, i.due_date
      FROM {FQ}.stg_invoices i JOIN me ON i.invoice_date <= me.snapshot_date
       AND (i.paid_date IS NULL OR i.paid_date > me.snapshot_date)
       AND me.snapshot_date <= last_day(coalesce(add_months(i.paid_date, 1), DATE'{DATA_END}')))
    SELECT customer_key, snapshot_date,
           CAST(SUM(invoice_amount) AS DECIMAL(16,2)) AS open_receivables,
           CAST(SUM(IF(due_date < snapshot_date, invoice_amount, 0)) AS DECIMAL(16,2)) AS overdue_receivables,
           CAST(SUM(IF(due_date < date_sub(snapshot_date, 60), invoice_amount, 0)) AS DECIMAL(16,2)) AS overdue_60_plus
    FROM open_at GROUP BY 1, 2"""),


    ]

    # ---- the 5 workshop tables (everything else above is staging and gets dropped) ----
    FINAL_SQL = [
    ("customers", f"""
    SELECT c.customer_key, c.customer_name, c.channel, c.customer_tier, c.city, c.state_code, s.state_name, c.region,
           c.sales_rep, c.credit_limit, c.payment_terms_days, c.onboard_date
    FROM {FQ}.stg_customers c JOIN {FQ}.stg_states s USING (state_code)"""),
    ("products", f"""
    SELECT p.product_key, p.sku, p.product_name, p.brand, p.category, s.supplier_name AS supplier, p.pack_size, p.list_price_case
    FROM {FQ}.stg_products p JOIN {FQ}.stg_suppliers s USING (supplier_key)"""),
    ("sales", f"""
    SELECT l.order_key, l.line_number, l.order_date, l.customer_key, l.product_key,
           dc.dc_name AS distribution_center, o.carrier, o.order_channel, l.line_status AS status,
           l.quantity_cases, l.unit_price, l.discount_pct, l.gross_amount, l.net_amount, l.cost_amount,
           l.promised_date, l.delivery_date, l.delivered_cases, l.returned_cases
    FROM {FQ}.stg_order_lines l
    JOIN {FQ}.stg_orders o USING (order_key)
    JOIN {FQ}.stg_distribution_centers dc ON dc.dc_key = l.dc_key"""),
    ("sales_targets", f"SELECT * FROM {FQ}.stg_sales_targets"),
    ("receivables_snapshots", f"SELECT * FROM {FQ}.stg_ar_balance_snapshots"),
    ]
    return DATAGEN_SQL, FINAL_SQL
