#!/bin/bash
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" <<-EOSQL
    CREATE DATABASE urbanintel;
    CREATE DATABASE airflow;
    \c urbanintel
    CREATE EXTENSION IF NOT EXISTS postgis;
EOSQL
