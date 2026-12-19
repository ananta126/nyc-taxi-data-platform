

import duckdb
import pandas as pd
pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)

con = duckdb.connect()

source = "data/raw/yellow_tripdata_2025-01.parquet"

query = f"""

Select
    VendorID,
    RatecodeID,
    tpep_pickup_datetime,
    tpep_dropoff_datetime,
    trip_distance,
    fare_amount,
    total_amount,

    date_diff(
        'minute',
        tpep_pickup_datetime,
        tpep_dropoff_datetime
    ) as duration_minutes,

    PULocationID,
    DOLocationID

FROM read_parquet('{source}')
where trip_distance > 100
and RatecodeID = 5
order by trip_distance desc



"""

result = con.execute(query).fetchdf()

# Export results
result.to_csv("data/export_results/vendor_anomaly_analysis.csv", index=False)
print(result.head(20).to_string(index=False))
print("\nReport saved successfully!")

