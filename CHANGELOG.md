# Changelog

## [1.2.1] - 2026-12-09 (batch 34, repo review)
- README: dated "Where it stands (9 Dec 2026)" line added.

## [1.2.0] - 2026-12-03 (batch 24)
- New section 9: a Tuya window camera tried in LocalTuya (connects and authenticates, reports no data points, never broadcasts so can't reconnect); verdict and lessons.

## [1.1.2] - 2026-12-02 (batch 23)
- **Correction:** the 1 Dec "no writes" at a 60 s scan interval was LocalTuya stuck "Unloading" (unit unavailable), not a fix. Measured after a restart: 262 rows/h vs ~465 before (~45 % fewer). Section 8 and the update note rewritten, with the lesson (check availability alongside a zero count).

## [1.1.1] - 2026-12-01 (batch 22)
- The scan-interval result now says what was measured (none in the first 2 minutes) and that a 24-hour row count will confirm it.

## [1.1.0] - 2026-12-01
- Section 8: scan interval 60 s stops LocalTuya polling (41 rows per 5 min → 0); manual DPs kept.

## [1.0.0] - 2026-10-27
- DP map (10 data points), method, findings, HA entity design, sleep → Cool automation, tinytuya status script (placeholders only).
