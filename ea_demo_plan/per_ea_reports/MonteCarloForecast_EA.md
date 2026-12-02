# Review: MonteCarloForecast_EA

Source: `ea_pkg/EAs/MonteCarloForecast_EA.mq5` (1370 lines, read in full; the dashboard drawing calls L1048-1160 were checked for logic and contain only display code)
Manual: `ea_pkg/Manuals/MonteCarloForecast_EA__MTRADERS_MonteCarloForecast_EA_Manual_TH.pdf` (2 pages, scanned; read visually at 200 dpi)

## 1. Identity

- `#property version "2.00"` (L8). "MTRADERS / OlympusCipher Monte Carlo EA" (L6). Ported from a Pine Script v6 indicator by OlympusCipher (L4).
- Strategy type: **trend-following / time-series momentum, presented as a Monte Carlo forecast.** It has a symmetric ATR bracket (1:1 RR by default) and closes and reverses on an opposite signal.

Entry logic in plain words:
1. On each **new bar** (L1354-1365), `RunMonteCarloForecast()` (L256-675) runs. It takes the last `lookback=200` log returns (L275-285), computes their mean (drift) and standard deviation (L289-297), and simulates `pathCount=2000` paths for `horizon=40` bars. It uses Gaussian returns via Box-Muller (L175-180, L369) or resampled historical returns (L372-374). The RNG is **re-seeded with the same seed on every run** (L342).
2. Targets are `close ± 2.5×ATR(50)` (L304-310).
3. Trade rule (L1217-1218):
   - **BUY** if P(end above start) ≥ `InpMinProbBuySell` (56%), and P(touch up target) > P(touch down target), and median outcome > start.
   - **SELL** mirrors this.
4. If a signal fires and an opposite position exists, the EA closes it and opens the new direction (L1234-1238, L1250-1254). If a same-direction position exists, it does nothing.

**What the signal actually is (derivation from the code; worth knowing).** In the default Gaussian + drift mode, each path's 40-bar log return is Normal(40μ, σ√40). So P(end higher) ≈ Φ(√40·μ/σ), and both "touch" ordering and "median > start" reduce to the sign of μ when the targets are symmetric. The rule is therefore essentially:

> mean(200-bar log returns) / stdev ≥ Φ⁻¹(0.56)/√40 ≈ 0.0239

This is equivalent to: the last 200-bar log price change ≥ about 4.8 single-bar σ, or about 0.34σ of a 200-bar random walk. In other words, it is a **200-bar momentum filter**. The 2000-path simulation adds only Monte Carlo noise, and because the seed is fixed (L342) that noise is the same deterministic offset every bar. The EA's own historical backtest confirms this reading: it uses the closed-form version, `z = mean·√horizon/vol`, then `NormCDF` (L781-782).

## 2. Inputs (all, with defaults)

**Trading & risk**

| Input | Default | Note |
|---|---|---|
| InpTradeMode | TRADE_AUTO | **live trading is ON by default** |
| InpLotSize | 0.01 | fixed lot |
| InpMinProbBuySell | 56.0 | ≈ z ≥ 0.151 |
| InpSignalCooldown | 10 | **only used in the on-chart historical stats (L712, L760), not in live trading** |
| InpUseTargetSLTP | true | SL/TP = MC ATR targets |
| InpStopLossPts / InpTakeProfitPts | 400 / 800 | used only if InpUseTargetSLTP=false |
| InpUseTrailing | true | |
| InpTrailStartPts / InpTrailStepPts | 300 / 100 | **raw points, symbol-dependent** (see 3) |
| InpMagicNumber | 777888 | |

**Simulation**

| Input | Default | Note |
|---|---|---|
| rngSeed | 10 | |
| retModel | GAUSSIAN | |
| pathCount | 2000 | the manual says 1000 |
| horizon | 40 | |
| lookback | 200 | |
| keepDrift | true | **must stay true**: if false, the drift is removed and P(up) ≈ 50%, so trades essentially never fire (L290, L374) |
| tickMode | false | |
| InpHistoryBars | 800 | |

**Visuals:** zoneCount 30, histWidth 14, showHist/showHeat/showCone true, drawPaths 20, showSigArrows true, InpAutoFitScale true. The last one **fixes the chart's vertical scale** (L648-650).

**Targets:** InpTgtMode TGT_ATR, InpUpTgtATR 2.5, InpDnTgtATR 2.5, upTgtPct/dnTgtPct 2.0, userLevel 0.

**Colors / panels:** cLow, cHigh, cUp, cDown, cMedian, cBand, InpShowMCTable true, InpShowDash true, InpDashX 14, InpDashY 24, InpDashWidth 440, InpDashFontSize 8.

Risky or important defaults:
- Auto trading is on.
- The trailing points are not scaled to the symbol.
- Up and down ATR multiples are used as TP and SL in a fixed direction. If they are set asymmetrically (the manual shows 2.5/2.0), buys get RR 1.25 and sells get RR 0.8 (L1241-1242 vs L1257-1258).

## 3. Risk & money management

- **Lot sizing:** fixed `InpLotSize` (L1245, L1261). There is no %-risk sizing and no volume min/max/step normalization.
- **Hard SL at entry: YES with default settings.** Buy SL = `g_dnTarget` = close − 2.5·ATR50, normalized (L1241). There is a fallback to ask − 300 points if the SL is invalid (L1243). TP = close + 2.5·ATR50 (L1242), so **RR is about 1:1 before spread**.
  - **Bug (asymmetric fallback):** with `InpUseTargetSLTP=false` and `InpStopLossPts=0`, a **BUY is sent with no SL**, because `sl=0.0` fails the `sl>=ask` check at L1243. A SELL in the same case gets bid+300 points (L1259).
  - Conversely, `InpTakeProfitPts=0` gives a buy a forced TP at ask+600 points (L1244) but leaves a sell with no TP (L1260).
  - The 300/600 point fallbacks are hard-coded in points.
- **Trailing (L1166-1207):** once profit ≥ 300 points, SL = Bid − 300 points (the start distance is also the trail distance), moved in steps of more than 100 points, only forward. It is filtered by symbol and magic.
  - Effect depends on the symbol (inference from point sizes):
    - EURUSD 5-digit: 30 pips, comparable to the 2.5×ATR bracket on H1/H4.
    - 2-digit XAUUSD: $3, which turns every trade into "break-even at +$3, then a $3 trail" and dominates the outcome.
  - There is no freeze-level check.
- **Break-even / partial close:** none (other than the trailing effect above).
- **Grid / martingale / lot multiplier / averaging down / recovery / hedging / adding to losers: NO.** At most one position per symbol+magic (`GetOpenPos`, L992-1010). Opposite signals close first, then reverse.
- **Max positions:** 1 per symbol+magic.
- **Daily loss / equity / drawdown guard:** none.
- **Max spread filter:** none. `SYMBOL_SPREAD` is read only for dashboard display (L1071, L1079).
- **Slippage/deviation:** not set (CTrade default). Filling mode is not set (CTrade default FOK). Inference: this may be rejected on IOC-only brokers.
- **Session / news / Friday close:** none.
- **Re-entry:** there is no live cooldown. After an SL or TP, the EA re-enters on the next bar if the momentum condition still holds, which in a persistent trend is almost always.
- **Magic & symbol filtering:** correct for positions (L999-1000, L1179-1180) and deal stats (L964-965). **It is safe alongside other EAs** as long as each instance has a unique magic.
  - Side effects on the chart: it changes the chart (grid off, chart shift, fixed scale; L1274-1278, L648) and creates many objects. Run it on its own chart.

## 4. Execution realism

- **Signal timing:** computed once per new bar (L1354-1365). `CopyRates(…,0,…)` includes the just-opened bar 0, with roughly one tick (L263), so the "start price" is the new bar's open. **No look-ahead.** The historical stats use `CopyRates(…,1,…)`, which is closed bars only (L707).
- **Trailing runs every tick** (L1346). Strategy Tester results depend on the tick model, so use "Every tick based on real ticks" or at least "1 minute OHLC".
- **Retcode / error checks:** none. `trade.PositionClose` (L1236, L1252) is not checked before `hasPos=false` and the reverse order. Inference: on a hedging account, if the close fails, the EA can end up holding both a buy and a sell.
- **Stops level:** not checked. SL/TP are normalized to digits (L1241-1260), but not to tick size.
- **Tester performance (inference):**
  - Every new bar runs `BuildHistoricalBacktest` (about 800×200 loops plus the signal list) and a 2000×40 simulation, and recreates hundreds of chart objects.
  - Every tick and **every 1-second timer event** (L1286, L1309-1319) runs `HistorySelect(0,now)` over the whole deal history (L957) and redraws the panels.
  - Backtests will be very slow, and the 1-second timer is simulated in the tester.
- **The dashboard's "historical win rate" does not describe the live strategy:**
  - The historical signals (L785-786) use a different rule: analytic z plus `close>prevClose`, no touch/median test, a 10-bar cooldown, and several signals can overlap.
  - They ignore spread and commission, use SL-first on same-bar hits (conservative), and ignore trailing.
  - They cover only the last 800 bars.
- **Netting vs hedging:** the logic assumes one position. It works on both, with the PositionClose caveat above.

## 5. Bugs / red flags (verified in code)

1. The "Monte Carlo probability" is a re-labelled 200-bar momentum z-score (L289-297, L369, L1217). The fixed seed per run (L342) means the simulation adds no information. This is not a defect, but the marketing overstates it.
2. Buy without SL is possible when `InpUseTargetSLTP=false` and `InpStopLossPts=0` (L1241, L1243). The SL/TP fallbacks are asymmetric between buy and sell (L1243-1244 vs L1259-1260).
3. The trailing distances are in raw points and default to 300/100 (L42-43). On 2-digit gold, crypto or indices this becomes a very tight trail that changes the strategy's character.
4. `InpSignalCooldown` has no effect on live trading. It only affects the historical arrows and stats (L712, L760).
5. There are no retcode checks. `PositionClose` failures are ignored before the reverse (L1236-1245, L1252-1261).
6. Asymmetric `InpUpTgtATR`/`InpDnTgtATR` gives buys and sells different RR, because the up and down targets serve as TP or SL depending on direction (L1241-1242, L1257-1258).
7. The dashboard's historical win rate and PF use a different rule from live trading and include no costs (L714-824 vs L1217).
8. Heavy per-tick and per-second work: full-history `HistorySelect` on every tick and every timer tick (L957, L1146, L1309-1319, L1351-1352).

## 6. Manual (2 scanned pages, translated)

What it says:
- Overview: an EA built from OlympusCipher's indicator. It simulates up to 2,000 paths from log returns and real volatility to estimate the chance of closing higher or lower, percentile bands and the chance of touching the targets. It mentions the Box-Muller Gaussian and Historical Resample models, and a backtest of 800 bars with arrows, win rate and points.
- "TP/SL set automatically from the ▲/▼ Monte Carlo targets": matches L1241-1242.
- Visual guide and dashboard sections: these match the code.
- Inputs table: InpTradeMode auto, lot 0.01, MinProb 56%, cooldown 10 bars ("minimum bars to avoid repeated signals"), UseTargetSLTP true, SL/TP 400/800, trailing true ("starts at 300 points, steps every 100"), magic 777888, seed 10, Gaussian, **pathCount 1000**, horizon 40 (5-300), lookback 200, keepDrift true, **zoneCount/histWidth 24/35**, ATR(50) mode ("suits every timeframe"), **Up/Dn ATR 2.5 / 2.0**, **DashWidth 465**/font 8.
- Tips:
  - Use the "most likely zone" as a short-term TP target.
  - Raise MinProb from 56 to **60-65** for "more accurate" signals.
  - Use signals-only mode as a manual analysis tool.
- Install: copy the **.ex5** into MQL5\Experts. The manual never mentions the .mq5.

**No symbol or timeframe is recommended. No risk-per-trade or account-size guidance. No backtest results.**

Discrepancies and unsupported claims:
- Defaults differ from the code: pathCount 1000 vs **2000** (L49), zoneCount/histWidth 24/35 vs **30/14** (L57-58), DnTgtATR 2.0 vs **2.5** (L69), DashWidth 465 vs **440** (L85). This suggests the manual and the .ex5 may come from a different build than this .mq5.
- "Cooldown avoids repeated signals" is true for chart arrows only. **Live trading has no cooldown** (L1212-1264).
- "Most likely zone as TP" is advice for manual trading. The EA's TP is the ▲/▼ ATR target, not the peak zone.
- "Raising MinProb to 60-65 gives more accurate signals" is unsupported, with no evidence given. It just raises the momentum threshold to z ≥ 0.25-0.39.
- The "Historical & Live Signals" arrows exist only for historical signals. Live trades draw no arrows, and the historical rule differs from the live rule.
- "ATR(50) suits every timeframe" is plausible for the targets, but the trailing stop is in fixed points and is not ATR-based.

## 7. Demo-test recommendation

The EA is symbol-agnostic. These suggestions are **inference** based on it being a 200-bar momentum system with a 1:1 ATR bracket and point-based trailing.

**Candidate A:** EURUSD, H4
- InpTradeMode=TRADE_AUTO, InpLotSize=0.01, InpMinProbBuySell=56, InpUseTargetSLTP=true, InpTgtMode=TGT_ATR, InpUpTgtATR=2.5, InpDnTgtATR=2.5 (keep symmetric), InpUseTrailing=true, InpTrailStartPts=300, InpTrailStepPts=100 (30/10 pips on 5-digit FX, a sensible scale), keepDrift=true, retModel=GAUSSIAN, pathCount=2000, horizon=40, lookback=200, InpMagicNumber=777888.
- Rationale: a momentum filter on a liquid, low-spread major. On H4, 2.5×ATR50 is wide enough that spread is small relative to it.
- Demo risk: size the lot so that 2.5×ATR50 equals about 0.5-1% of the demo balance. The SL distance is shown as the ▼ target on the panel.

**Candidate B:** XAUUSD, H1
- Same as A, but with **InpUseTrailing=false** (the point-based trail is far too tight for gold) and InpMinProbBuySell=60 (the manual's tip). InpLotSize=0.01, symmetric 2.5/2.5 ATR targets.
- Rationale: tests the pure MC bracket on a trending instrument. Check the broker's gold digits first.
- Demo risk: 0.01 lot, about 0.5-1% per trade at the 2.5×ATR SL.

Tester notes: use "Every tick based on real ticks". Expect very slow runs, because of the full-history `HistorySelect` on every tick and timer event. Consider `InpShowDash=false` and `InpShowMCTable=false` (inference: this skips the history scan, L1017-1021) and `showHist/showHeat/showCone=false`.

Scores:
- **Robustness: 3/5.** In substance it is a simple, low-parameter time-series momentum rule with symmetric ATR exits, which is a known effect, with no look-ahead and closed-bar logic. Points are lost for no cooldown or regime filter, for re-entering every bar, and for point-based trailing that changes behaviour across symbols.
- **Risk control: 3/5.** An SL is always attached by default, there is one position per symbol and magic, no martingale or grid, and filtering is correct. But it uses a fixed lot, has no daily loss, equity or spread guards, no retcode checks, and SL can be missing for buys with some non-default settings.
- **Demo-test at all?** **Yes.** Among the two reviewed here it is the better first candidate. Run it with symmetric ATR targets and InpUseTargetSLTP=true.

## 8. Evidence gaps

- The manual has no backtest or forward results, and no symbol, timeframe or risk recommendation.
- The manual's defaults differ from the source in four inputs, so the shipped .ex5 may not match this .mq5. Check the input dialog in MT5 after loading the .ex5.
- The on-chart historical win rate is not comparable to live trading (different rule, no costs).
- Whether FOK filling and broker stops levels are accepted is unverified; it needs demo journal evidence.
- "Monte Carlo accuracy" claims cannot be tested. The simulation reduces to a deterministic momentum statistic.
