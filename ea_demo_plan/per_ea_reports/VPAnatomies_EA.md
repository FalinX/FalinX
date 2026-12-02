# VPAnatomies_EA — static review

Source: `ea_pkg/EAs/VPAnatomies_EA.mq5` (1760 lines, read in full). Manual: `ea_pkg/Manuals/VPAnatomies_EA__MTRADERS_VPAnatomies_EA_Manual_TH.pdf`. The manual is a 2-page scan, read visually.

## 1. Identity

- `#property version "1.10"`, "Copyright 2026, MTRADERS x Volume Profile Anatomies" (L6-8). It is a port of a Pine v6 script, according to the manual header.
- **Strategy type:** volume-profile shape classification. Depending on the shape it either reverts to the mean, follows momentum, or trades a value-area breakout.
- **Engine:**
  - Builds a **tick-volume** profile over the last `lookback=100` bars, split into 30 price rows (L345-396, `iTickVolume` at L373). Each bar's volume is spread across the rows it overlaps.
  - Value area is 70% around the raw POC (L251-274).
  - The profile is smoothed and a second peak is searched for. The shape is classified as (L276-343):
    - **Double Zone (4):** a second peak at least 0.60×POC, with a valley no higher than 0.70×(second peak).
    - **P (3):** POC position above 0.66 of the range.
    - **B (2):** POC position below 0.34.
    - **D (1):** anything else.
  - Momentum bias = close now ≥ close `lb-1` bars ago (L819-821, L932-934).
- **Entry logic**, from `EvaluateVPAnatomySignal`, using the signal bar's close c0, the previous close c1 and the bar's high/low (L694-764). The default is `VP_STRAT_ALL_ANATOMIES`:
  - **D:** BUY if the low reaches VAL+tol and the close is above VAL and above the previous close. SELL is the mirror at VAH (L746-752).
  - **P:** BUY if bias is up and price crosses above POC or rebounds off it. SELL if bias is down and price crosses below VAL (L732-738).
  - **B:** SELL if bias is down and price crosses below POC or rejects it. BUY if bias is up and price crosses above VAH (L739-745).
  - **Double Zone:** BUY on a bounce off the lower peak, SELL on a rejection at the upper peak (L753-761).
  - Other modes: TREND_PB (L713-720), MEAN_REV_D for D and Double Zone only (L722-730), VA_BREAKOUT (L706-711).
  - `tol = 1.25 × row step` (L702).
- Live: on the first tick of a new bar, the signal is evaluated at shift 1 and a market order is sent (L1700-1745).

## 2. Inputs (defaults)

**1. Trading and risk (L48-62)**

| Input | Default | Note |
|---|---|---|
| InpTradeMode | AUTO | or VISUAL only |
| InpStrategy | ALL_ANATOMIES | |
| InpLotSize | 0.01 | fixed |
| InpSignalCooldown | 5 | **used only in the on-chart simulator (L794). Ignored in live trading** |
| InpCloseOnOpposite | true | **if false, the EA can hold a BUY and a SELL at once (hedge)** |
| InpUseProfileSLTP | true | SL/TP = 0.35/0.70 × (profile high−low) |
| InpSL_RangeRatio / InpTP_RangeRatio | 0.35 / 0.70 | |
| InpStopLossPts / InpTakeProfitPts | 400 / 800 | used only if ProfileSLTP=false or the profile is invalid. **Setting 0 removes the SL** (L1137, L1160) |
| InpUseTrailing | true | **RISKY: trail distance is only 100 points** |
| InpTrailStartPts / InpTrailStepPts | 300 / 100 | |
| InpMaxSpreadPts | 50 | **will block all trades on 3-digit gold or BTC feeds (inference)** |
| InpMagicNumber | 668899 | unique within the package (checked by grep) |

**2. General (L65-75):** liveOn=true, galleryOn=false, lookback=100, rowsIn=30, wLive=22, placeIn=RIGHT, vaPctIn=70, showTable=true, showSignals=true, InpBacktestBars=500, InpRefreshMs=300.

**3. Classifier (L78-82):** smoothN=2, secondRatio=0.60, valleyRatio=0.70, posHi=0.66, posLo=0.34.

**4 and 5. Gallery, colours, dashboard (L85-98):** cosmetic.

## 3. Risk & money management

- **Lot sizing:** fixed `InpLotSize` (L1141, L1164). No %-risk and no normalisation to the volume min/max/step.
- **Hard SL at entry: yes with defaults.**
  - `slDist = max(0.35 × (hi−lo of last 100 bars), 80 points)` and `tpDist = max(0.70 × range, 120 points)` (L1126-1134, L1149-1157).
  - **The SL is a fraction of the range. It is not placed at VAH, VAL or POC**, even though the input label says "ใช้ระดับ VAH / VAL / POC ตั้ง SL และ TP" ("use VAH/VAL/POC to set SL/TP", L53).
  - In the fallback mode, `InpStopLossPts=0` produces an order with no SL (L1137, L1160).
- **Trailing** (L1167-1203, **every tick**, L1698):
  - After +300 points profit, SL = price − **100 points**, i.e. `InpTrailStepPts` is used as the trail *distance*. It updates on every 1-point improvement (L1191-1199).
  - That locks about +200 points on activation, then trails very tightly.
  - Combined with an SL of 35% of the range, the payoff becomes "full SL loss, or about +200 points scratch". Reaching TP is unlikely. Inference.
  - It sends a modify request on almost every favourable tick, with no stops-level or freeze-level check and no retcode check. On symbols where 100 points is inside the stops level, the modifies fail repeatedly.
- **Grid / martingale / multiplier / averaging / recovery / adding to losers: NO.**
- **Hedging: possible, not by default.**
  - There is at most one position per direction (`CountPositionsByType(...)==0`, L1727, L1737).
  - With `InpCloseOnOpposite=true` (the default), opposite positions are closed first (L1726, L1736).
  - With false, a BUY and a SELL can coexist on a hedging account.
- **Max positions:** 1 per direction per symbol+magic.
- **Daily loss / equity / drawdown guards:** none.
- **Spread filter:** yes. `SYMBOL_SPREAD ≤ 50` points, checked only at signal time (L1716-1719). If the spread is too high on that first tick, the signal is skipped for the whole bar.
- **Filling mode:** `SetTypeFillingBySymbol` and `SetMarginMode` (L1661-1662). Good.
- **Deviation:** not set; CTrade default applies.
- **Session, news and Friday-close filters:** none.
- **Magic and symbol filtering:** all position, trail and history loops filter on symbol and magic (L1097-1099, L1113-1115, L1180-1181, L1506-1507, L1529-1531). 668899 is unique in this package, so it is **safe alongside the other EAs**.

## 4. Execution realism

- **Signal bar:** closed bar 1 (L1722). There is no look-ahead in the decision.
- **Live vs simulator mismatch (off by one).**
  - The live profile is built from `startShift=0` (L927). Its window includes bar 0, which has just opened, and bar 1, the signal bar.
  - The momentum bias also uses `iClose(...,0)`, the opening tick of the new bar (L933).
  - The simulator uses the window [s, s+lb−1] with the signal at s (L799, L819-824).
  - Live decisions are therefore not exactly the ones shown as historical arrows. The impact is small but real.
- **Simulator ("HISTORICAL BACKTEST" dashboard, L769-891):**
  - Entry is at the signal bar's close with no spread (L832).
  - Trades overlap; there is no position limit.
  - Trailing and close-on-opposite are ignored.
  - **Unresolved trades are marked to the current price and counted as wins if ≥0** (L855-860, L883). This inflates the win rate.
  - SL is checked before TP inside a bar, which is conservative (L845-851).
  - The cooldown chain starts from the oldest bar of a rolling 500-bar window (L792-795). As the window rolls, historical arrows can appear or disappear (simulation repaint).
- **New-bar vs tick:** entries are evaluated once per new bar. Trailing runs every tick. The UI is refreshed every 300 ms of real time (L1749-1757).
  - Tester: exits depend heavily on tick modelling because of the 100-point trail. Use "Every tick based on real ticks".
  - "Open prices only" would hide the trailing behaviour entirely.
- **Performance:** `RunHistoricalBacktest` reruns on every new bar (L1708). It rebuilds up to 500 profiles of 100 bars each, plus forward scans per signal. Inference: multi-year tester runs will be slow.
- **Retcode checks:** none on Buy, Sell, PositionClose or PositionModify (L1116, L1141, L1164, L1193, L1199).
- **Stops and freeze levels:** never checked. Prices are normalised with `_Digits`.
- **Netting vs hedging:** count-by-type logic works on both. Hedging only occurs if close-on-opposite is off.

## 5. Bugs / red flags (verified)

1. **Trailing uses the "step" as the trail distance** (L1191, L1197). A 100-point trail updated every tick gives very tight stop-outs, and with no stops-level check the modify requests spam the server.
2. **`InpSignalCooldown` has no effect live.** It is only referenced at L794 in the simulator; the live path only has the one-trade-per-bar guard (L1714). The manual says it "prevents opening too often".
3. **Off-by-one live/simulator profile window and bias** (L927, L933 vs L799, L819-821).
4. **Simulator counts open trades as wins** (L855-860), so the dashboard win rate and PF are optimistic.
5. **SL/TP are not at profile levels** despite the input label (L53 vs L1128-1134). The D-shape "target POC" in the manual is not implemented; TP is 0.70×range.
6. **No lot normalisation and no retcode checks.** SL can be 0 in fallback mode if the user sets 0.
7. **Spread filter in raw points** (L1716-1717). The 50-point default will block trading on brokers with 3-digit gold or crypto symbols (inference).
8. **Profile uses tick volume** (L373). The manual's "volume from real candles" is tick volume, not exchange volume.

## 6. Manual (2-page scan, Thai)

**What the manual claims:**
- Section 1 describes the 4 anatomies and their trading playbook. This matches `EvaluateVPAnatomySignal`, except that "D: target toward POC" is not implemented as a TP.
- The dashboard "simulates entries per the selected strategy over past bars (default 500), showing win rate, cumulative points and PF".
- Inputs table: matches the code for most inputs, with these exceptions:
  - **galleryOn:** manual says true, code says false (L66).
  - **wLive:** manual says 25, code says 22 (L69).
  - **galOffset:** manual says 38, code says 48 (L85).
- Trailing is described as "when profit reaches 300 points, keep a 100-point distance". This matches the code, but the manual does not warn how tight that is.
- **Recommendations:**
  - Example symbols: **XAUUSD, EURUSD, BTCUSD**.
  - **Timeframes M15, H1 or H4**, with lookback=100 and rowsIn=30 "to get an accurate POC/VA".
- **No risk-per-trade guidance, no account size, no backtest or forward results.**

**Unsupported or contradicted claims:**
- **The cooldown prevents over-trading:** false in live trading (§5.2).
- **D-shape targets POC:** not implemented (§5.5).
- **BTCUSD as an example symbol:** likely blocked by the 50-point spread default on most feeds. Inference.
- **The "Historical backtest" statistics:** optimistic by construction (§5.4) and do not model live execution.

## 7. Demo-test recommendation

**Candidate A (the vendor's defaults, as documented):** EURUSD H1.
- All defaults: AUTO, ALL_ANATOMIES, lot 0.01, ProfileSLTP 0.35/0.70, trail 300/100 (30 pips start, 10 pips trail on 5-digit), MaxSpread 50, magic 668899, lookback 100, rows 30.
- Rationale: both EURUSD and H1 appear in the manual, and a 5-digit EURUSD spread fits within 50 points.
- Demo risk: SL ≈ 35% of the 100-bar H1 range. Inference: roughly 35-70 pips, about $3.5-7 at 0.01 lot. Keep this at or below 0.5% of the demo balance.

**Candidate B (mean-reversion only; the mode choice is my inference):** XAUUSD H1.
- `InpStrategy=VP_STRAT_MEAN_REV_D`.
- `InpUseTrailing=false`, or trail start/step rescaled to about 1×/0.5× the H1 ATR in points. Inference.
- `InpMaxSpreadPts`: check the broker's gold digits. 50 is fine for 2-digit gold; use about 500 for 3-digit gold.
- `InpCloseOnOpposite=true`, lot 0.01, other inputs default.
- Rationale: XAUUSD and H1 appear in the manual, and D/Double-Zone reversion is the most clearly specified logic.
- Demo risk: SL = 35% of the 100-bar range, which can be large on gold. Read the range first and keep the risk at or below 0.5% of the demo balance.

**Scores:**
- **Robustness 2/5.** The shape classifier on a rolling 100-bar tick-volume profile is simple, but exits are dominated by the very tight trail. There is a live/simulator mismatch, the cooldown is ineffective, and there is no evidence of edge.
- **Risk control 3/5.** There is always an SL by default, filling mode is handled, there is a spread filter, at most one position per direction, no martingale or grid, and the magic is unique. Against that, the lot is fixed, there are no daily or equity guards, no retcode or stop-level checks, and the 100-point tick trail is aggressive.
- **Demo-test? Yes, at low-to-medium priority.** Candidate A tests the vendor's configuration as-is. Candidate B tests the logic without the trailing artefact.

## 8. Evidence gaps

- The manual has no backtest or forward results. The on-chart statistics are optimistic by design.
- The `.ex5` (112,608 bytes, same timestamp as the source) cannot be verified to match the .mq5. Recompile before testing.
- Three cosmetic defaults differ between the manual and the code, so the manual may describe a different build.
- Broker-specific spread, stops level and digits are unknown, so the spread and trailing problems are quantified only by inference.
