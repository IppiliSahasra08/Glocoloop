import sqlite3

conn = sqlite3.connect("data/glucoloop.db")

query = """
SELECT
    patient_id,
    ROUND(AVG(glucose_mg_dl), 2) AS avg_glucose,
    MIN(glucose_mg_dl) AS min_glucose,
    MAX(glucose_mg_dl) AS max_glucose,
    COUNT(*) AS total_readings
FROM glucose_readings
GROUP BY patient_id
ORDER BY avg_glucose DESC;
"""

print(conn.execute(query).fetchall())

conn.close()