# Data quality report

## Source file inventory
- traffic_sensor_log.csv: 178468 rows
- weather_observations.csv: 10872 rows
- calendar_events.csv: 151 rows

## Known defect counts
- Null `traffic_volume`: 4387
- Null `avg_speed`: 4382
- Null `occupancy`: 4383
- Duplicate `(road_id, date, time)`: 1767
- Negative traffic volume: 241
- Speed > 200: 237
- Occupancy > 100: 234
- Blank `congestion_level`: 26883
- Null `temperature`: 167
- Null `visibility`: 111

## Notes
- Weather labels include mixed formatting like Clear/clear/CLEAR and Rain/rainy/RAIN, which must be harmonized to the canonical set {Clear, Cloudy, Rain, Fog}.
- Weather observations use DD/MM/YYYY timestamps; the traffic log stores a date and time field that must be normalized before merging.
- All invalid records are quarantined rather than silently dropped, and the pipeline reindexes to the corridor-wide 25x30-minute grid before imputation.