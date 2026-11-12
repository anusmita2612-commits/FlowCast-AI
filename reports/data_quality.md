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
- Weather labels include mixed case and aliases; canonicalize labels before joining weather to traffic.
- Weather observations use DD/MM/YYYY timestamps; the traffic log stores date and time in separate fields.
- This report profiles source defects; it does not itself write a quarantine or cleaned dataset. Model preparation aligns timestamps, forward-fills predictor gaps using past values only, and masks unavailable targets. Database seeding separately reports duplicate and missing-key counts.