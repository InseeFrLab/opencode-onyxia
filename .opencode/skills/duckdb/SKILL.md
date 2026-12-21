---
name: duckdb
description: DuckDB on Onyxia — exploratory analysis of S3/MinIO data without downloading (SUMMARIZE, null rates, cardinalities, duplicates, distributions, temporal coverage, EDA report) and syntax lookup (installed catalog, official docs search). Load on first contact with a dataset, to profile a Parquet/CSV file, or on a DuckDB SQL error. (keywords: explorer, profiler, doublons, distribution, doc duckdb, erreur SQL duckdb)
license: MIT
metadata:
  upstream: duckdb/duckdb-skills@44dfbbb
  adapted: onyxia
---

# DuckDB on Onyxia: exploratory analysis and syntax lookup

duckdb is available in every Onyxia interactive service and reads Parquet/CSV
**directly on S3, lazily** (predicate & projection pushdown). Never download a
dataset to explore it; never load it whole into pandas "just to look".

## 1. Connect duckdb to MinIO (credentials from the environment)

```sql
-- duckdb CLI or any client; httpfs ships with recent duckdb
INSTALL httpfs; LOAD httpfs;
CREATE OR REPLACE SECRET onyxia (
    TYPE S3,
    KEY_ID   getenv('AWS_ACCESS_KEY_ID'),
    SECRET   getenv('AWS_SECRET_ACCESS_KEY'),
    SESSION_TOKEN getenv('AWS_SESSION_TOKEN'),
    ENDPOINT getenv('AWS_S3_ENDPOINT'),
    URL_STYLE 'path'
);
```

**The platform usually pre-provisions this already**: a persistent secret `s3_onyxia_connection`
(scope `s3://`) makes plain `s3://...` paths work in the DuckDB CLI. Check with
`SELECT name, persistent FROM duckdb_secrets();`, and create the temporary secret above when it is missing or
stale (403). Never create an S3 secret with `PROVIDER credential_chain` alone or an unscoped region secret:
it ignores the MinIO endpoint (or targets AWS) and *shadows* the working secret — see
`references/s3-explore.md`.

In Python, `duckdb.connect()` then run the same SQL (or use
`duckdb.sql(...)`). In R, `DBI::dbConnect(duckdb::duckdb())` then `dbExecute()`
the same statements. A 403 error here = expired 7-day token → see the
`onyxia-storage-s3` skill (or run its `scripts/check_s3.sh`).

## 2. First contact — cheap, metadata-level checks first

```sql
-- schema without scanning data
DESCRIBE SELECT * FROM 's3://<bucket>/<path>/*.parquet';

-- row count (metadata-only on Parquet)
SELECT count(*) FROM 's3://<bucket>/<path>/*.parquet';

-- one-command profile: min/max/avg/std, approx_unique, null %, quartiles per column
SUMMARIZE SELECT * FROM 's3://<bucket>/<path>/*.parquet';
```

`SUMMARIZE` answers most of the EDA checklist in one scan. For very wide/large
data, `SUMMARIZE` a projection (`SELECT col1, col2, ...`) or a sample first.

## 3. EDA checklist (report these, in this order)

1. **Shape & schema**: rows, columns, types; do the types match the docs
   (dates stored as strings? codes as integers with lost leading zeros?).
2. **Missingness**: null rate per column (from `SUMMARIZE`); columns > 50% null.
3. **Duplicates & keys**: `SELECT count(*) - count(DISTINCT <candidate_key>)`;
   report candidate primary keys (approx_unique ≈ row count).
4. **Cardinalities**: near-constant columns; high-cardinality categoricals.
5. **Distributions**: numeric quartiles/outliers (from `SUMMARIZE`); for
   categoricals, `SELECT col, count(*) FROM ... GROUP BY 1 ORDER BY 2 DESC LIMIT 20`.
6. **Temporal coverage** (if any date column): `min`, `max`, gaps —
   `SELECT date_trunc('month', d), count(*) ... GROUP BY 1 ORDER BY 1`.
7. **Cross-field sanity**: totals that should add up, impossible values
   (negative ages, end < start).

## 4. Sampling — when the data is too big for pandas/ggplot

```sql
-- reproducible ~1% sample, materialized locally for plotting
COPY (SELECT * FROM 's3://<bucket>/<path>/*.parquet'
      USING SAMPLE 1 PERCENT (bernoulli, 42))
TO 'sample.parquet' (FORMAT parquet);
```

Aggregate in duckdb, plot the aggregate; only sample when you truly need
row-level plots. In Python, `duckdb.sql("...").pl()` / `.df()` hands the
(small) result to polars/pandas.

## 5. Automated profile + report

- `scripts/profile_parquet.py <s3://bucket/path.parquet>` prints a full profile
  (schema, counts, null rates, SUMMARIZE, top values of categoricals) — use it
  as the first pass, then dig where it flags something.
- For a shareable report, put the findings in a Quarto document
  (see the `quarto-publication` skill), one section per checklist item, with
  the SQL used — that makes the EDA reproducible.

## 6. More recipes (load only when needed)

- `references/friendly-sql.md` — idiomatic DuckDB SQL (`GROUP BY ALL`, `QUALIFY`, `PIVOT`, `ASOF`, top-N...).
- `references/safe-query.md` — bound the output first (size guard) and sandboxed local/S3 queries.
- `references/s3-explore.md` — list a prefix, Parquet row counts from metadata, preview any format (`read_any`).
- `references/convert.md` — CSV/Excel/JSON <-> Parquet, partitioned writes, writing to S3.

## 7. Syntax lookup — never guess DuckDB syntax

Two tiers, cheapest first.

### 7.1 The installed DuckDB's own catalog (offline, exact for this version)

The CLI on Onyxia is older than the current docs (check `duckdb --version`; the docs describe DuckDB 2.0),
so confirm that a feature exists *here* before using it:

```sql
-- signature, description, examples of a function (many rows = overloads)
SELECT DISTINCT function_name, function_type, parameters, description, examples
FROM duckdb_functions() WHERE function_name ILIKE 'arg_max';
-- settings / extensions / keywords
SELECT name, description, value FROM duckdb_settings() WHERE name ILIKE '%memory%';
SELECT extension_name, installed, loaded, description FROM duckdb_extensions();
SELECT * FROM duckdb_keywords() WHERE keyword_name ILIKE 'qualify';
```

Error messages usually contain a hint (`Did you mean ...`, `Candidate functions`): read them first.

### 7.2 Official docs + blog search (BM25 full-text index)

```bash
uv run --no-project --with duckdb python -I scripts/search_docs.py "<keywords or function name>" \
    [--version 2.0|blog|all] [--limit 6] [--max-chars 1200] [--refresh]
```

(Path relative to this skill's directory.) It uses a recent DuckDB through `uv` because the hosted index
cannot be opened by the older preinstalled CLI. Prints the best chunks as `### section — page (version)`, URL,
text. Default `--version 2.0` = documentation; `blog` = background articles; `all` = both.

- **Search terms**: extract the technical nouns and function names (`"top n per group"` -> `arg_max max_by qualify`);
  a function name alone works best. Retry with fewer or different words if exit code is 3 (no match).
- **Cost**: ~6 KB of output for 6 chunks; lower `--limit` / `--max-chars` if you only need a signature.
- **Network**: needs outbound HTTPS to `duckdb.org` and PyPI (first run downloads the `duckdb` package and the
  index, cached 2 days in `~/.cache/duckdb-docs/`). Only your search keywords are involved; no project data
  is sent. Exit code 2 = index unavailable: say so and fall back to tier 1; do not retry in a loop.

### 7.3 Answering

1. Lead with the answer (a working snippet), then cite the doc URL.
2. If the docs describe a 2.0 feature that tier 1 does not list for the installed version, say so and give
   the older equivalent instead of a query that will fail.
3. Test the snippet on a small input before using it in a pipeline (`references/safe-query.md`).

## Pitfalls

- `getenv()` works in the duckdb CLI; from Python/R, passing credentials via
  `CREATE SECRET` with literal values read from `os.environ` is fine **in
  memory** but never write them to a file or notebook output.
- Globs (`/*.parquet`) unify partitioned datasets; add
  `hive_partitioning = true` to `read_parquet(...)` when partition columns are in paths.
- CSV on S3: `read_csv('s3://...', sample_size = -1)` for robust type
  inference; prefer converting to Parquet early (see `onyxia-storage-s3`).
