# PineTunnel_EA: static review

Source: `ea_pkg/EAs/PineTunnel_EA.mq5` (2277 lines, read in full; L1788-1910 is a logo bitmap array). Manual: `ea_pkg/Manuals/PineTunnel_EA__MTRADERS_PineTunnel_EA_Manual_TH.pdf` (3 pages, text-only, no images; the text extract is complete). The manual's title is "PineTunnel Deeptest EA".

## 1. Identity

- `#property copyright "MTRADERS"`, `#property version "1.00"` (L6-7).
- **Strategy type:** classic **trend-following** with a selectable trigger, wrapped in an on-chart "Deeptest" statistics simulator.
- **Entry logic:** `ExecuteLiveTrading()` (L1590-1782) evaluates signals once per new bar (gate L1704-1706):
  - `PT_MODE_EMA` (default): EMA(12) crosses EMA(26), using **closed bars** 2→1 (`CopyBuffer(...,1,2,...)`, L1709-1718).
  - `PT_MODE_SUPERTREND`: the Supertrend direction flips (ATR 14 × 2.0). It is computed in `RunHistoricalBacktest()` (L573-600) and read from `m_stDirArr[nD-3]→[nD-2]` (L1719-1727). **It runs one bar late** (see §5).
  - `PT_MODE_RSI`: RSI(14) crosses above 55 (buy) or below 45 (sell), using closed bars (L1728-1737).
  - `PT_MODE_VISUAL_ONLY`: no trading (L1592).
- **Behaviour in TP/SL-only mode: stop-and-reverse.** An opposite signal closes the opposite positions (L1751-1752) and then opens the new direction, subject to `InpMaxPyramid` counting same-side positions (L1758).

## 2. Inputs (defaults)

| Group | Input | Default | Note |
|---|---|---|---|
| Strategy | InpEntryMode | PT_MODE_EMA | |
| | InpFastPeriod / InpSlowPeriod | 12 / 26 | EMA |
| | InpAtrPeriod / InpAtrMult | 14 / 2.0 | ATR and Supertrend |
| | InpRsiPeriod | 14 | thresholds hard-coded 55/45 |
| | InpLookbackBars | 400 | simulation window only |
| | InpInitCapital | 10000 | simulation only |
| Risk | InpQtyType | PT_QTY_FIXED | **fixed lot by default** |
| | InpQtyValue | 0.10 | lot, % risk, or $ risk depending on type |
| | InpSlAtrMult / InpTpAtrMult | 2.0 / 3.5 | ATR from bar 1 |
| | InpUseTrailing / InpTrailAtrMult | true / 1.5 | **trail is tighter than SL, so the stop tightens right after entry** |
| | InpMaxPyramid | 1 | |
| | InpCommPerLot | 7.0 | simulation only |
| | InpMaxSpreadPts | 60 | points; loose on 5-digit FX, blocks all trades on 3-digit gold |
| | InpSlippagePts | 15 | deviation; also added as entry slippage in the simulation |
| | InpMaxDDGuardPct | 15.0 | floating DD, account-wide, does not close |
| | InpMagic | 202605 | unique in the package |
| 3-MM | InpEnableTPSL / Grid / Recovery | true / false / false | **Grid/Recovery are martingale** |
| | InpGridStepPts / Mult / Max / BasketTP | 250 / 1.4 / 6 / $25 | no SL |
| | InpRecTriggerPts / Mult / Legs / Target | 300 / 1.8 / 5 / $20 | no SL, opposite direction |
| Visual | InpShowZones / ShowSignals / ShowDeeptest / ShowMtraders | true / **false** / true / true | |
| | InpZoneAlpha, colours | 135 | |

## 3. Risk and money management

- **Lot sizing:** `CalcLotSize()` (L508-535).
  - `FIXED`: 0.10 lot.
  - `PCT_EQUITY`: `riskUsd = equity×pct`, `lossPerLot = (slDist/tickSize)×tickValue`. This is correct %-risk sizing on the 2×ATR SL distance. Despite the "% of Equity" label, it is risk %, not position notional.
  - `CASH_RISK`: fixed $ divided by loss per lot.
  - The result is floored to the volume step and clamped to min/max. **If it is below the minimum it is raised to the minimum**, which over-risks.
  - Float floor bug: `0.1×1.4 = 0.13999…` becomes 0.13 (verified).
- **Hard SL/TP at entry:** yes, whenever `g_enableTPSL` is on (L1764-1776): SL = 2×ATR(bar 1) and TP = 3.5×ATR. With TP/SL off, the entry has **no SL/TP**. Grid and recovery orders **never** have an SL or TP (L1674-1675, L1696-1697).
- **Trailing** (L1636-1658):
  - The SL is moved to `bid − 1.5×ATR` (or `ask + 1.5×ATR` for sells) whenever that is an improvement, with **no profit requirement**.
  - Because 1.5 < 2.0, the stop tightens on the first tick after entry (if the spread is below 0.5 ATR). The effective initial stop is therefore about 1.5 ATR, and the %-risk lot (sized for 2 ATR) actually risks about 75% of the setting.
  - TP stays at 3.5 ATR.
  - When TP/SL is on, trailing also applies to grid/recovery legs (it sets an SL on them).
  - No stops-level check. No break-even. No partial close.
- **Grid / averaging down / martingale: YES (off by default).**
  - L1661-1679: a same-direction order every 250 pts adverse, lot ×1.4, up to 6 orders, basket closed at +$25, no SL.
  - Lot ladder from 0.10: 0.10, 0.13, 0.18, 0.25, 0.35, 0.48 (1.49 lots).
- **Recovery hedge with multiplier: YES (off by default).**
  - L1682-1701: the opposite direction, lot ×1.8, every 300 pts adverse versus the last entry, up to 5 legs, closed at +$20.
  - Lot ladder: 0.10, 0.18, 0.32, 0.57, 1.02 (2.19 lots).
- **Live toggles override inputs:** the GRID/RECO/ALL buttons (L2136-2157) work as in MarketCore. Their state is persisted in GlobalVariables `PT_MM_<magic>_<symbol>_*` and restored instead of the inputs on any non-parameter re-init (L1552-1573). It is deleted only on remove / chart close (L2221-2227).
- **Position limits:** `InpMaxPyramid=1` (L1758). Grid can reach 6 positions and recovery 5. No per-direction cap beyond that.
- **DD guard:**
  - L1594-1602 measures `(balance−equity)/balance ≥ 15%`, i.e. floating DD only and account-wide.
  - When it triggers, the function `return`s before trailing, basket closes and entries. It never closes positions.
  - No daily-loss or equity stop.
- **Spread filter:** L1604 also returns before any management.
- **Slippage:** deviation of 15 points (L2191).
- **Filters:** no session, news, day-of-week or Friday-close logic.
- **Magic/symbol:** every loop filters by magic and `_Symbol` (L1256, L1269, L1539, L1619, L1643, L1748). Safe alongside other EAs, except for the account-wide DD guard.

## 4. Execution realism

- **EMA and RSI modes:** use closed bars only (shift 1 and 2) and enter at the next bar's first tick. No repainting and no look-ahead.
- **Supertrend mode:** depends on `m_stDirArr`, which is rebuilt by `RunHistoricalBacktest()`. OnTick calls `ExecuteLiveTrading()` *before* `RunHistoricalBacktest()` on a new bar (L2237-2244). The array is therefore from the previous bar's first tick, and `[nD-2]` is the bar *before* the one that just closed: a **one-bar lag**.
  - The on-chart simulation uses the correct bars (L733-737). Live and simulated Supertrend trades will differ.
  - The lag disappears on bars where the first tick returned early (spread, DD guard, grid add), so behaviour is timing-dependent.
- **Supertrend calculation:** it is seeded from the start of the 400-bar window (L586-588), so it can differ from a full-history Supertrend for the first bars. It converges later (inference).
- **Order checks:** only the bool return is checked; the code never checks `ResultRetcode`. In stop-and-reverse, `PositionClose()` failure is not checked before the reverse order is sent, so a hedging account could end up holding both sides. No margin, stops-level or freeze-level check. Filling mode is never set.
- **Netting accounts:** the code assumes hedging. Inference: on netting, the grid's `posCount` stays at 1, so the 6-order cap never binds and adds grow at ×1.4 of the total volume. Recovery orders would net out.
- **Tester:** entries are new-bar based, but trailing (from 1.5 ATR immediately) and grid/basket logic run per tick, so results will differ a lot between "Open prices only" and "Every tick". Use **"Every tick based on real ticks"**.
- **CPU load:** if `ExecuteLiveTrading` returns before the new-bar gate, `m_lastBarTime` is never updated and `isNewBar` stays true. The full simulation and re-render then run **on every tick**. This happens always in VISUAL_ONLY mode (L1592), and also during DD guard, wide spread, ATR copy failure, or grid/basket actions. It is a performance issue, not a trading one.
- **On-chart "Deeptest" statistics (L540-804, L199-461) are not evidence of edge:**
  - about 400 bars, in-sample;
  - exits fill exactly at SL/TP; slippage only on entry; no spread;
  - within a bar, trailing is ratcheted from that bar's high/low before the SL check (an optimistic intrabar ordering, L636-653);
  - equity is floored at $10 (L687), which hides ruin;
  - "RoR" is an ad-hoc `exp(-20×edge)` formula (L460), not a standard risk-of-ruin;
  - the p-value uses a normal approximation of a t-test.

## 5. Bugs and red flags (verified)

1. **Supertrend live signal lags one bar** compared with its own simulation (L1719-1727 and L2237-2241 ordering).
2. **The stepped "PnL zones" do not show trades.** The per-trade zones built at L707-718 are discarded (`ArrayResize(m_zones, 0)`, L764) and replaced by fixed 8-18-bar price-range blocks. Where the equity did not change, the block's "Σ $" label is **made up from price change × InpQtyValue** (L780-782). This contradicts the manual (§6) and can mislead visually.
3. **Trailing tightens the stop immediately** (L1649-1650), so the stated 2-ATR SL and the risk sizing do not match reality.
4. **DD guard and spread filter suspend all management**, including basket-TP closes (L1596-1604). With Grid/Recovery and no SL, an open basket is frozen.
5. **Martingale grid/recovery can be enabled with one click** and persists across restarts (L1552-1573, L2142-2149).
6. Grid and recovery orders have **no SL**. With TP/SL off, the entry has no SL either.
7. `PositionClose` result not checked before the reverse entry (L1752, L1778-1781).
8. Lot floor float error (L531, L1528). Lot clamped up to the volume minimum.
9. Simulation and render run every tick when the new-bar gate is not reached (L2237-2241 with the early returns at L1592-1609, L1666, L1676, L1686, L1698).
10. `InpCommPerLot`, `InpInitCapital` and `InpLookbackBars` affect only the display, not live trading. This is easy to misread.

## 6. Manual

- **Claims:**
  - an "institutional-grade" EA combining an indicator-side backtest engine ("PineTunnel / Deeptest style") with live trading;
  - 4 modes; a bar-by-bar simulation "including commission per lot and real slippage";
  - lot types fixed / % equity / $ risk; ATR SL/TP; trailing; a DD guard that stops trading;
  - 45+ statistics; a Thai dashboard; 3-MM with grid/recovery.
- **Recommendations:** **none.** No symbol, timeframe, account size, risk level or broker type. No backtest results or screenshots.
- **Contradictions and unsupported claims:**
  - The blue/red zones are described as each simulated trade's range with a Σ net P/L per trade. The code discards the trade zones and draws generic blocks with sometimes made-up P/L (bug 2).
  - `InpShowSignals` is listed as default **true**; the code default is **false** (L73).
  - "Real slippage" is a fixed input added only on simulated entries (L626, L748). Exits get none and there is no spread.
  - "45+ metrics": the table renders 43 cells (L1054-1115). This is minor.
  - Dashboard [2] is said to show CAGR and SQN. The left panel shows trades, Win%, PF, Net%, DD and Sharpe (L1422-1434); CAGR and SQN appear only in the bottom table. This is minor.
  - The manual does not warn that Grid/Recovery have no SL, or that the DD guard never closes positions.

## 7. Demo-test recommendation

The EA is symbol-agnostic: SL, TP and trailing are ATR-based. Only the spread filter and the grid/recovery distances are in points. The suggestions below are **my inference** for a trend-following EMA cross. Run **TP/SL only, with Grid and Recovery OFF**. Clear the `PT_MM_*` global variables or confirm the buttons show OFF, and never press ALL. Avoid Supertrend mode for the first test because of bug 1.

- **Config A: EURUSD H1 (5-digit)**
  - `InpEntryMode=PT_MODE_EMA`, `InpFastPeriod=12`, `InpSlowPeriod=26`, `InpAtrPeriod=14`
  - `InpQtyType=PT_QTY_PCT_EQUITY`, `InpQtyValue=0.5`
  - `InpSlAtrMult=2.0`, `InpTpAtrMult=3.5`, `InpUseTrailing=true`, `InpTrailAtrMult=1.5`, `InpMaxPyramid=1`
  - `InpEnableTPSL=true`, `InpEnableGrid=false`, `InpEnableRecovery=false`
  - `InpMaxSpreadPts=20`, `InpMaxDDGuardPct=10`, `InpShowSignals=true`
  - Nominal demo risk 0.5% per trade; the real initial risk is about 0.375% because of the immediate trailing.
- **Config B: XAUUSD H1**
  - Same as A, but `InpUseTrailing=false`, so the 2/3.5-ATR bracket is tested as designed.
  - `InpMaxSpreadPts` set from the broker's digits: about 50 for 2-digit gold quotes, about 500 for 3-digit.
  - `InpQtyValue=0.5`. Check that the minimum lot does not exceed 0.5% risk on the demo balance; on small accounts the 0.01 minimum can exceed it.
- **Robustness: 2/5.** These are textbook EMA-cross / RSI triggers with default parameters and no evidence of edge. The implementation is clean for EMA/RSI (closed bars, no look-ahead), but Supertrend lags and the "Deeptest" stats are in-sample and cosmetic.
- **Risk-control: 3/5 in TP/SL-only mode.** Every entry has a hard ATR SL/TP, %-risk sizing is correct, and there is one position with stop-and-reverse. The score drops to 1/5 if Grid/Recovery is enabled (no SL, multipliers, frozen DD guard); those states are reachable with one click.
- **Demo-test: yes**, as a simple baseline in EMA mode, TP/SL-only.

## 8. Evidence gaps

- The manual has no backtests, no forward results and no symbol/timeframe/risk recommendation.
- The on-chart Deeptest numbers cover about 400 bars, in-sample, with no spread and optimistic intrabar handling.
- The .ex5 cannot be verified to match this source (same timestamp).
- The PineTunnel/Deeptest-equivalence claim cannot be verified.
- Netting-account behaviour is inferred.
- Filling-mode compatibility depends on the broker.
