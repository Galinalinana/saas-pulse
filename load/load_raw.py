"""Load the extracted files from Cloud Storage into the BigQuery raw dataset."""

import os

from dotenv import load_dotenv
from google.cloud import bigquery

DATASET = "saaspulse_raw"

# Every column is loaded as STRING, exactly as it is in the files.
# The dbt staging models convert the types.
COLUMNS = {
    "accounts": ["account_id", "name", "country", "created_at", "updated_at"],
    "plans": ["plan_id", "name", "created_at", "updated_at"],
    "plan_prices": ["plan_price_id", "plan_id", "interval_months", "price",
                    "created_at", "updated_at"],
    "subscriptions": ["subscription_id", "account_id", "plan_price_id", "started_at",
                      "canceled_at", "ended_at", "created_at", "updated_at"],
    "invoices": ["invoice_id", "subscription_id", "period_start", "period_end", "amount",
                 "currency", "status", "created_at", "updated_at"],
    "payments": ["payment_id", "invoice_id", "attempt_number", "attempted_at", "amount",
                 "status", "created_at", "updated_at"],
}


def load_table(client, bucket_name, table):
    """Replace a raw table with the rows of all its files. Return the number of rows."""
    source = f"gs://{bucket_name}/raw/{table}/*.jsonl"
    target = f"{client.project}.{DATASET}.{table}"
    job_config = bigquery.LoadJobConfig(
        schema=[bigquery.SchemaField(column, "STRING") for column in COLUMNS[table]],
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    job = client.load_table_from_uri(source, target, job_config=job_config)
    job.result()
    return job.output_rows


def main():
    load_dotenv()
    client = bigquery.Client()

    for table in COLUMNS:
        row_count = load_table(client, os.environ["GCS_BUCKET"], table)
        print(f"{table}: {row_count} rows")


if __name__ == "__main__":
    main()
