-- Modelo dimensional (estrela) do MercadoFacil

CREATE TABLE dim_produto (
    sk_produto      INTEGER        PRIMARY KEY,
    product_id      INTEGER        NOT NULL UNIQUE,
    titulo          VARCHAR(200)   NOT NULL,
    categoria       VARCHAR(60)    NOT NULL,
    marca           VARCHAR(60)    NOT NULL,
    preco_catalogo  DECIMAL(10,2)  NOT NULL
);

CREATE TABLE dim_usuario (
    sk_usuario  INTEGER  PRIMARY KEY,
    user_id     INTEGER  NOT NULL UNIQUE
);

CREATE TABLE dim_data (
    sk_data  INTEGER   PRIMARY KEY,  -- AAAAMMDD, em UTC
    data     DATE      NOT NULL UNIQUE,
    ano      SMALLINT  NOT NULL,
    mes      SMALLINT  NOT NULL,
    dia      SMALLINT  NOT NULL
);

CREATE TABLE dim_tipo_evento (
    sk_tipo_evento  SMALLINT     PRIMARY KEY,
    event_type      VARCHAR(20)  NOT NULL UNIQUE
);

CREATE TABLE fato_evento (
    event_id        VARCHAR(20)    PRIMARY KEY,
    sk_data         INTEGER        NOT NULL REFERENCES dim_data (sk_data),
    sk_produto      INTEGER        NOT NULL REFERENCES dim_produto (sk_produto),
    sk_usuario      INTEGER        NOT NULL REFERENCES dim_usuario (sk_usuario),
    sk_tipo_evento  SMALLINT       NOT NULL REFERENCES dim_tipo_evento (sk_tipo_evento),
    data_hora_utc   TIMESTAMP      NOT NULL,
    preco_evento    DECIMAL(10,2)  NOT NULL
);

-- Consulta de exemplo: receita por categoria
SELECT p.categoria, SUM(f.preco_evento) AS receita
FROM fato_evento f
JOIN dim_produto p     ON p.sk_produto = f.sk_produto
JOIN dim_tipo_evento t ON t.sk_tipo_evento = f.sk_tipo_evento
WHERE t.event_type = 'purchase'
GROUP BY p.categoria
ORDER BY receita DESC, p.categoria;
