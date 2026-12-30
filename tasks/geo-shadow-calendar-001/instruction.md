Two photographs, `/workspace/A.png` and `/workspace/B.png`, show the same square
in Husum, Germany (54.477235° N, 9.050917° E) from a fixed camera. A was taken
on 2025-06-22 at 10:00. B was taken later in the same year. Use UTC+02:00
throughout, regardless of daylight saving time.

Use the shadows in the two photos to infer the date and time of B.

Write `/workspace/answer.json` as a single UTF-8 JSON object of at most 4096 bytes
with exactly one key, `timestamp`. Its value must be a valid Gregorian date and
24-hour time in the exact zero-padded format `YYYY-MM-DD HH:MM`. Do not include
seconds, a timezone suffix, duplicate keys or other fields.

Score 1 if both the absolute calendar-date error is at most 3 days and the
absolute difference in minutes since midnight is at most 60 minutes. Both
limits are inclusive. Compare date and clock time separately, without wrapping
at midnight. Missing or invalid answers score 0.
