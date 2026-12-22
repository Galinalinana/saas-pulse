# SaaSPulse

An end-to-end batch data pipeline for a fictional SaaS subscription company. It calculates monthly recurring revenue (MRR) from simulated billing data, and deliberately injects bad data to show that the pipeline catches it.

## Planned data flow

Python generator → Postgres → Google Cloud Storage → BigQuery → dbt (staging → marts) → MRR, scheduled daily with Airflow

## Status

Work in progress. Currently setting up the local environment.
