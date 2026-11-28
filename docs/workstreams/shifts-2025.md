# Test of the XAU/USD investment dates in 2025

Next in the workstream · [Yearly replay from 2020 to 2023](shifts-2020-2023.md)

The 20 moving average returns **22.97 %**, against **26.45 %** for the median alternative calendar. Among the 89 alternatives, 68 do better and 21 do worse. The observed calendar ranks **69th out of 90** by decreasing return.

The test circularly shifts the positions by 0 to 311 days, keeping prices at their historical dates. Shift zero reproduces the observed journal. Of the 312 rotations, 222 split a holding at the year boundaries and are excluded. The 90 retained calendars are distinct. Each keeps 237 days invested at one ounce, the same holding durations, 15 round trips and 9 USD of simulated costs on 5,000 initial USD.

The alternatives return between 12.59 % and 55.21 %. They overlap and reuse the yearly calendar known in hindsight. This ranking describes the relative quality of the dates over 2025. It does not estimate a probability of future outperformance.

The yearly journal was reproduced. For each rotation, an independent computation added up the changes between successive opens during the invested days, valued the last day at its close and deducted the costs. The 90 returns match those of the simulator.

```shell
uv run python experiments/shifts_2025.py .tmp/dukascopy/XAUUSD_2024_daily_ohlcv.csv .tmp/dukascopy/XAUUSD_2025_daily_ohlcv.csv
```

[Results per shift, with return and drawdown](shifts-2025.csv) · [Protocol and price sources](backtests-2025.md)
