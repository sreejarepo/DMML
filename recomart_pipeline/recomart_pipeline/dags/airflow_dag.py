from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG(
    dag_id="recomart_retailrocket_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule_interval=None,
    catchup=False,
) as dag:
    ingest = BashOperator(task_id="ingest", bash_command="python src/ingest.py")
    validate = BashOperator(task_id="validate", bash_command="python src/validate.py")
    prepare = BashOperator(task_id="prepare", bash_command="python src/prepare.py")
    feature_engineering = BashOperator(task_id="feature_engineering", bash_command="python src/feature_engineering.py")
    train = BashOperator(task_id="train", bash_command="python src/train.py")

    ingest >> validate >> prepare >> feature_engineering >> train
