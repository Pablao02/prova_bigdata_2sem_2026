# 1. Base oficial: Spark 3.5.1, Java 17 e Python 3.10 (Ubuntu 22.04)
FROM apache/spark:3.5.1-scala2.12-java17-python3-ubuntu

# Root apenas durante a montagem da imagem
USER root

# 2. Diretório de trabalho
WORKDIR /app

# 3. Variáveis de ambiente do Python e do Spark
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SPARK_HOME=/opt/spark \
    SPARK_LOCAL_IP=127.0.0.1 \
    SPARK_LOCAL_HOSTNAME=localhost \
    PYSPARK_PYTHON=python3 \
    PYSPARK_DRIVER_PYTHON=python3 \
    PYTHONPATH=/app:/opt/spark/python:/opt/spark/python/lib/py4j-0.10.9.7-src.zip \
    PATH=/opt/spark/bin:$PATH

# 4. Dependências: lista e pacotes baixados previamente
COPY requirements.txt .
COPY wheels/ /tmp/wheels/

# 5. Instalação offline (não consulta o PyPI)
RUN grep -vi '^pyspark==' requirements.txt > /tmp/requirements-docker.txt
RUN python3 -m pip install --no-cache-dir --no-index \
    --find-links=/tmp/wheels -r /tmp/requirements-docker.txt

# 6. Código do projeto, com escrita liberada para o usuário spark
COPY --chown=spark:spark . .
RUN chown spark:spark /app

USER spark

# 7. Execução padrão: o run.sh controla os estágios de src/pipeline.py
CMD ["bash", "/app/run.sh"]