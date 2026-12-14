# FOMC Gold Presser
XAUUSD · M1 · magic 26121501 · 8 trades a year at most

## How it works
On Fed meeting days with a press conference, it follows a strong gold move that builds in the first 20 minutes of the press conference (14:30-14:50 New York).

## Rules as coded
1. Days: a fixed table of FOMC press-conference days (74 tested days 2016-2026 from the Fed's own pages, plus 2026-12-09 and the Fed's published 2027 schedule).
2. A = mean M1 true range (bid) of 12:00-13:59 New York, the two hours before the 14:00 statement.
3. Q0 = the open of the 14:30 New York M1 bar; q = the close of the 14:49 bar minus Q0.
4. At 14:50 New York: if |q| ≥ 3 × A [InpThresholdA=3.0, InpDecisionMinute=50], buy (q > 0) or sell (q < 0) at market. Entries only until 14:55.
5. Stop = the opposite extreme of 14:30-14:50 (bid), but at least 2 × A from the fill [InpMinStopA=2.0]. Target 2R [InpTargetR=2.0].
6. Time exit 16:00 New York [InpExitMinute=120]. One trade per meeting, no re-entry, no trail.
7. New York time from the broker clock (live) [InpServerUtcOffsetHours=0 in the tester]. Risk [InpRiskPercent=0.5] % of the balance; lots round down.

## In this profile
- 0.5% risk. A new EA written 2026-12-15 from the frozen research rules.
- MT5 check (Exness gold, 2021-2026): the same 44 trades as the research replay, same days and directions (+7.8%, PF 2.73).

## Known weaknesses
- Only about 6-8 trades a year; the research replay used Dukascopy prices and found 2016-2023 weak.
- The 2027 dates are tentative (the Fed confirms each meeting at the one before); the table must be updated for 2028. The journal warns when the table has ended.
- FTMO funded accounts forbid trading 2 minutes around high-impact news; 14:50 is 20 minutes after the press conference starts, so check the firm's current rules.
