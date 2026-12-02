# MarketCore_EA: static review

Source: `ea_pkg/EAs/MarketCore_EA.mq5` (1818 lines, read in full). Manual: `ea_pkg/Manuals/MarketCore_EA__MTRADERS_MarketCore_EA_Manual_TH.pdf` (3 pages, text-only, no images; the text extract is complete).

## 1. Identity

- `#property copyright "MTRADERS"`, `#property version "1.00"` (L6-7). The manual subtitle is "[BigBeluga] 3-MM (MT5)", meaning it claims to clone the TradingView "Market Core [BigBeluga]" indicator and adds 3 money-management modes.
- **Strategy type:** a price-action / "Smart Money" style **momentum-reversal candle pattern (CISD)**, optionally filtered by swing-structure bias (BOS/CHoCH), or an Order Block **zone-touch** mode. The OB zones, volume bars and momentum gauge are cosmetic.
- **Entry logic:**
  - `AnalyzeMarketCore()` (L261-535) runs **once per new bar** (OnTick L1779-1785). It copies the last `min(Bars-2, max(80, InpLookbackBars))` bars, **including the forming bar 0** (L277, non-series so `rates[copied-1]` = bar 0).
  - Swing pivots: confirmed `len = InpSwingLen` bars later (`pivIdx = i - len`, L332-340). This pass has no look-ahead. The first pass (L296-324) uses future bars, but only to draw diamonds.
  - BOS/CHoCH: close above the last unbroken swing high gives `trendBias = 1`; close below the last swing low gives `-1` (L343-362).
  - **+CISD** (L372): the previous candle is bearish, the current close is above the previous candle's *open*, and the body is > 0.25×ATR. **-CISD** (L403) is the mirror. In practice this is a 2-candle engulfing-style reversal with an ATR body filter.
  - Signal source (`InpSignalSrc`):
    - `SIG_CISD_AND_BOS` (default): a +CISD counts only if `trendBias >= 0` (L382), and a -CISD only if `trendBias <= 0` (L413). Bias 0 (no structure yet) passes both ways. No fresh BOS is required.
    - `SIG_CISD_ONLY`: every CISD counts.
    - `SIG_OB_BOUNCE`: the last closed bar (`copied-2`) touches an active OB zone and closes back on the right side (L480-490). **Bug:** CISD signals are *also* traded in this mode (see §5).
  - The tradable signal is just the pair `m_mcStats.last_signal_dir` / `last_signal_time`, i.e. the **most recent qualifying signal anywhere in the 350-bar window**. `ManageMoneyAndOrders()` (L900-926) opens a market order when `last_signal_time != m_lastTradedSigTime` and there are no own positions.

## 2. Inputs (defaults)

| Group | Input | Default | Note |
|---|---|---|---|
| Core | InpSwingLen | 5 | pivot half-width |
| | InpLookbackBars | 350 | analysis window (min 80) |
| | InpMaxZones | 6 | OB zones kept |
| | InpSignalSrc | SIG_CISD_AND_BOS | |
| | InpAtrPeriod | 14 | |
| MM | InpEnableTPSL | true | |
| | InpEnableGrid | false | **martingale grid if true** |
| | InpEnableRecovery | false | **martingale hedge if true** |
| | InpBaseLot | 0.05 | **fixed lot, ignores account size** |
| | InpUseRiskLot | false | **% risk sizing is OFF by default** |
| | InpRiskPct | 1.0 | only used if UseRiskLot and TP/SL-only |
| | InpMagic | 202611 | unique within the package |
| | InpMaxSpreadPts | 60 | 6 pips on 5-digit FX: loose |
| | InpSlippagePts | 15 | deviation |
| | InpMaxDDGuardPct | 25.0 | **high; floating-DD only; does not close anything** |
| TP/SL | InpSlPoints / InpTpPoints | 350 / 700 | **fixed points, so the result depends heavily on the symbol's digits** |
| | InpUseBreakEven / InpBeTriggerPts | true / 250 | BE = entry ±5 pts |
| | InpUseTrail / InpTrailPts | true / 200 | trails once 200 pts in profit |
| Grid | InpGridStepPts / InpGridLotMult / InpMaxGridOrders / InpGridBasketTP_USD | 250 / 1.4 / 6 / 25 | no SL |
| Recovery | InpRecTriggerPts / InpRecLotMult / InpMaxRecLegs / InpRecTargetUSD | 300 / 1.8 / 5 / 20 | no SL, opposite direction |
| Visual | InpApplyChartTheme | true | changes chart colours permanently (not restored on deinit) |
| | InpShowStructure / ShowCISD / ShowOBZones / ShowMtraders / ShowMTFRadar | true | |
| | InpUseMTFConfirm | false | **only works while the dashboard and radar are rendered (see §5)** |
| | InpBullClr / InpBearClr | colours | |

Unused: `enum ENUM_MC_MM_MODE` (L16-21) is declared but no input uses it.

## 3. Risk and money management

- **Lot sizing:** `CalcInitialLot()` (L241-256).
  - With default `InpUseRiskLot=false` it uses a **fixed 0.05 lot**.
  - %-risk applies only if UseRiskLot is true **and** TP/SL is on **and** Grid and Recovery are both off (L243). In that case: `riskUsd = equity × pct`, `lossPerLot = (SlPoints×_Point / tickSize) × tickValue`, `lot = riskUsd / lossPerLot`. The formula is correct.
  - `NormLot()` (L181-191) floors to the volume step and clamps to min/max. If the risk lot is below the volume minimum it is **raised to the minimum**, so the trade over-risks with no warning.
  - Floating-point floor bug: `0.05×1.4 = 0.06999…` floors to **0.06** (verified numerically), so lots can come out one step lower than intended.
- **Hard SL at entry:** only when `g_enableTPSL` is on and `InpSlPoints > 0` (L909-921). With TP/SL off (Grid-only or Recovery-only) the **initial order has no SL and no TP**. Grid and recovery add-on orders **never** have an SL or TP (L870-871, L892-893).
- **BE/Trailing** (L822-854):
  - BE moves the SL to entry ±5 pts once price is 250 pts in profit.
  - Trailing starts once price is 200 pts in profit, so it actually fires before BE.
  - Trailing also applies to grid/recovery legs when TP/SL is on.
  - No stops-level or freeze-level check before `PositionModify`.
  - No partial close.
- **Grid / martingale / averaging down: YES (input off by default).**
  - System 2 (L857-875) adds a same-direction order every 250 pts adverse from the last entry, with lot ×1.4, up to 6 orders. It closes the basket at +$25 floating. It has no basket SL.
  - Lot ladder from 0.05: 0.05, 0.06, 0.08, 0.11, 0.15, 0.21 (0.66 lots in total).
  - Inference for EURUSD 5-digit: about -$275 floating when the 6th order opens, then about -$66 per further 10 pips, uncapped except by the DD guard.
- **Recovery / hedging with multiplier: YES (input off by default).**
  - System 3 (L878-897) opens the opposite direction with lot ×1.8 after 300 pts adverse, up to 5 legs, and closes all at +$20.
  - Lot ladder: 0.05, 0.09, 0.16, 0.28, 0.50 (1.08 lots).
- **One click can enable martingale on a live chart.**
  - The top-right buttons GRID/RECO/ALL toggle the systems live (L1676-1697). "ALL" turns on all three at once.
  - The toggles are stored in terminal GlobalVariables (L198-204). `LoadMMState()` (L206-227) **restores the button state instead of the inputs** on any re-init that is not a parameter change: terminal restart, timeframe change, recompile, account change.
  - The variables are deleted only on remove / chart close (L1765-1771).
  - Result: an input set to Grid=false can still run with Grid on.
- **Position limits:**
  - Initial entries happen only when the own position count is 0 (L903). TP/SL-only mode therefore holds at most 1 position.
  - Grid can reach 6 positions and recovery 5.
  - No per-direction limit.
- **DD guard** (L785-792):
  - It measures `(balance-equity)/balance >= 25%`, i.e. floating DD only and **account-wide** (other EAs' losses count too).
  - When it triggers, the function `return`s **before everything**. That blocks new entries, and also BE/trailing, the grid/recovery basket-TP close, and further adds.
  - It never closes positions. There is no daily-loss limit and no equity stop.
- **Spread filter:** `SYMBOL_SPREAD > 60` also `return`s at the top (L782-783), so BE/trailing/basket closes pause during wide spreads as well.
- **Slippage:** `SetDeviationInPoints(15)` (L1740).
- **Filters:** no session, news, day-of-week or Friday-close logic anywhere in the file.
- **Magic/symbol:** every position loop filters by `InpMagic` and `_Symbol` (L772, L804, L829, L1042, L1051). It is safe alongside other EAs with different magics. The account-wide DD guard is the exception.

## 4. Execution realism

- **Bar 0 / repainting:** the window includes the forming bar, but analysis runs only on the first tick of a new bar. At that moment bar 0 has body ≈ 0, so it cannot form a CISD (it needs body > 0.25 ATR). Signals therefore effectively come from closed bars. No look-ahead was found in the trading signal path (pivots are confirmed `len` bars late).
- **Stale-signal entries (important):**
  - The entry condition is "latest signal time ≠ last traded signal time", not "the signal is on the bar that just closed".
  - Case 1: `m_lastTradedSigTime` starts at 0 (L163). On attach, terminal restart or timeframe change, the EA **immediately trades the most recent signal in the 350-bar window, however old it is**.
  - Case 2: if a signal appears while a position is open, it is traded as soon as that position closes, possibly many bars later.
  - Case 3: if the MTF filter rejects a signal (L906 returns without marking it), the signal is taken later if consensus flips.
- **Order retries:** if `Buy/Sell` fails, `m_lastTradedSigTime` is not updated, so the EA **re-sends every tick** (L922-924).
- **Order checks:** only the bool return is checked. No `ResultRetcode`, no stops/freeze-level check, no margin check.
- **Filling mode:** never set (`SetTypeFillingBySymbol` is not called), so CTrade's default applies. This may be rejected on brokers that do not support it.
- **Netting accounts:** the code assumes hedging. Inference: on a netting account the grid's `posCount` stays at 1, so the 6-order cap never triggers and each add is ×1.4 of the *total* volume. Recovery orders would net out or reverse the position.
- **Tester:** entries are bar-based, but BE, trailing, grid and basket-TP run every tick, so use **"Every tick based on real ticks"**. "Open prices only" would misstate the trailing/BE results.
- **MTF filter in the tester:** in a non-visual tester run the chart width is likely 0, so the dashboard returns early (L986) and `m_mtfConsensus` stays 0. Inference: `InpUseMTFConfirm` is then silently inactive in non-visual backtests.
- **On-chart "สถิติย้อนหลัง (CISD)" Win%/PF** (L492-534) is not a usable performance estimate:
  - entry at the signal bar's close, no spread, fixed SL/TP, ignores BE/trailing;
  - SL is checked before TP in the same bar;
  - it evaluates only about 350 bars, in-sample.

## 5. Bugs and red flags (verified)

1. **Stale-signal entry on attach/restart and after a position closes.** See L163, L900-925. The first trade of every session can be based on a signal hundreds of bars old.
2. **`SIG_OB_BOUNCE` also trades CISD signals.** The condition `InpSignalSrc != SIG_CISD_AND_BOS || …` (L382, L413) is true in OB mode, so CISDs set `last_signal_*` too. OB mode is effectively "CISD_ONLY + OB touches". OB touches also re-fire on every bar that touches the zone.
3. **The MTF filter depends on rendering.** `m_mtfConsensus` is computed only inside `RenderMtradersDashboard()` and only when `InpShowMtraders && InpShowMTFRadar` and the chart is at least ~324 px wide (L971-986, L1212, L1286). Otherwise the filter is silently off.
4. **The DD guard and spread filter suspend all management**, including basket-TP closes and trailing (L783, L787-791). With Grid/Recovery and no SL, this freezes an open losing basket.
5. **The button state overrides the inputs after restarts** (L206-227). One click on ALL enables grid + recovery martingale.
6. Grid and recovery orders have **no SL** (L870-871, L892-893). With TP/SL off, the initial order has no SL either.
7. Lot flooring float error (L187), e.g. 0.07 becomes 0.06. Risk lot clamped up to the volume minimum (L188).
8. Inconsistent horizon in the dashboard back-test: it scans up to 40 bars but marks unresolved trades at bar +20 (L507 vs L522). This is cosmetic.
9. The manual's "net simulated points" stat (`net_pts`, L527) is computed but never displayed.
10. Heavy per-tick work on a live chart: `HistorySelect(0, now)` plus a full deal loop and 7× CopyRates on every tick, and every 2 s from the timer (L1046-1058, L1236-1240).

## 6. Manual

- **Claims:**
  - a BigBeluga Market Core clone (diamond pivots, BOS/CHoCH, ±CISD boxes, OB zones with volume delta and mitigation %);
  - 3 MM systems, described accurately as grid averaging with multiplier and opposite-hedge recovery with multiplier;
  - a live control bar;
  - dashboard stats;
  - an input table whose defaults match the code.
- **Recommendations:** **none.** No symbol, timeframe, risk level, account size or broker type is recommended. No backtest results, screenshots or performance claims.
- **Contradictions and unsupported claims:**
  - Install step 3 says "เลือกระบบเดินเงินใน InpMmMode" (choose the MM system in InpMmMode). **No such input exists.** The modes are three bools, and the enum is unused.
  - Dashboard section [2] promises "กำไรสะสมจำลอง (Points)" (cumulative simulated points). This is not displayed (bug 9).
  - The "Market Core [BigBeluga]" equivalence cannot be verified. The CISD here is a simple 2-candle rule (L372/L403).
  - The manual does not warn that Grid/Recovery have no stop loss, or that the DD guard does not close positions.

## 7. Demo-test recommendation

The EA is symbol-agnostic, but SL/TP/BE/trail/spread are in **points**, so values must match the symbol's digits. The suggestions below are **my inference**: a 350/700-point bracket equals 35/70 pips on 5-digit majors, which suits H1. Run **TP/SL only, with Grid and Recovery OFF**. Before attaching, delete any `MC_MM_*` global variables (F3) or confirm the buttons show GRID/RECO OFF, and never press ALL. Ignore the first trade after attaching (stale signal).

- **Config A: EURUSD H1 (5-digit)**
  - `InpSignalSrc=SIG_CISD_AND_BOS`, `InpEnableTPSL=true`, `InpEnableGrid=false`, `InpEnableRecovery=false`
  - `InpUseRiskLot=true`, `InpRiskPct=0.5`
  - `InpSlPoints=350`, `InpTpPoints=700`, `InpUseBreakEven=true`, `InpBeTriggerPts=250`, `InpUseTrail=true`, `InpTrailPts=200`
  - `InpMaxSpreadPts=20`, `InpMaxDDGuardPct=10`, `InpUseMTFConfirm=false`, other inputs at default
  - Demo risk 0.5% per trade.
- **Config B: GBPUSD H1 (5-digit)**
  - Same as A, but `InpUseMTFConfirm=true` with `InpShowMtraders=true` and `InpShowMTFRadar=true`. These two are required for the filter to work; test forward on a visible chart, not in a non-visual backtest.
  - `InpMaxSpreadPts=25`. Demo risk 0.5%.
- Do not test `SIG_OB_BOUNCE` (bug 2) or any Grid/Recovery configuration.
- **Robustness: 2/5.** The edge rests on a very common 2-candle reversal pattern with no evidence. Stale-signal entries, fixed-point distances and the OB-mode bug make the results fragile and configuration-dependent.
- **Risk-control: 3/5 in TP/SL-only mode.** Every entry has a hard SL and %-risk sizing is correct. The score drops to 1/5 if Grid/Recovery is ever enabled: no SL, ×1.4/×1.8 multipliers, and a DD guard that freezes management. The unsafe states are reachable with one click and persist across restarts.
- **Demo-test: yes, low-to-medium priority, TP/SL-only.**

## 8. Evidence gaps

- The manual has no backtests, forward results, recommended symbol/timeframe or risk guidance.
- The .ex5 (same timestamp as the .mq5) cannot be verified to match this source.
- The BigBeluga-equivalence claim cannot be verified.
- The on-chart Win%/PF are in-sample over about 350 bars, without costs.
- Whether chart functions return 0 width in the non-visual tester (which disables MTF confirm) is inferred, not tested.
- Filling-mode compatibility depends on the broker.
