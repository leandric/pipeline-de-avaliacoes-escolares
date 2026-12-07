FROM apache/airflow:3.4.0-python3.12

# Instala os pacotes das DAGs durante a build.
# Fixar o apache-airflow impede que o pip troque a versão do Airflow sem querer.
COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" -r /requirements.txt
