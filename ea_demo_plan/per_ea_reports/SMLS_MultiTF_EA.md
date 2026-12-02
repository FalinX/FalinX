# SMLS_MultiTF_EA — static review

Source: `ea_pkg/EAs/SMLS_MultiTF_EA.mq5` (2149 lines, all read). Manual: `ea_pkg/Manuals/SMLS_MultiTF_EA__MTRADERS_SMLS_MultiTF_EA_Manual_TH.pdf` (2 scanned pages, read visually).

## 1. Identity

- Name: SMLS_MultiTF_EA, "Smart Money Liquidity Structure (OB Signal Setups)" with a 7-timeframe dashboard (L1-5). `#property version "1.00"`, copyright "2026, MTRADERS x DGX Spark Architect" (L6-8).
- Strategy type: **SMC order-block retest / zone strategy** (structure → order block → first touch), i.e. buy at demand, sell at supply. In practice it buys pullbacks in an up-structure and sells rallies in a down-structure.
- How it decides to enter (all inside `RunSMLSEngine`, L527-1240, run on closed bars only, `lastClosedBar = totalBars-2`, L577):
  1. **Swing pivots**: a pivot of period `InpPivotPeriod` (3) at bar `p=b-pp` is confirmed using bars up to `b` (L585-602). A label state machine (H/L/HH/HL/LH/LL) can pop and replace the last pivot (L607-766).
  2. **Setup A / B** (L768-863): a 7-pivot (A, "Two Liquidity") or 5-pivot (B, "One Liquidity") HH-HL-LH-HL-HH pattern (mirrored for supply). It needs a newly confirmed pivot (`x0 == b-pp`, L791). An OB is placed around an anchor pivot by `RefineOrderBlock` (L372-469), and it needs 1 or 2 untouched liquidity pivots above a demand OB or below a supply OB (`IsLevelUntouched`, L351-367).
  3. **Setup C "Midway"** (L865-1081): a 9-period pivot (`cpp`) structure. A strong-body break of the last pivot high/low (BOS) creates a candidate OB. It is promoted once a fresh, untouched swing forms beyond it and a 4-factor score (strong BOS, reaction, good OB, clean approach) is ≥ 4/3/2 for Defensive/Moderate/Aggressive mode (L561-565, L1012-1018).
  4. **First Entry** (L1084-1148): the first closed bar after creation whose range overlaps the OB (`low<=top && high>=bottom`, L1089-1092) is the entry signal. If this happens on the last closed bar, `summary.lastEntryDir` is set (L1101-1105).
- Trading (`OnTick`, L2071-2148): on a new bar, the engine is rerun. Then, depending on `InpEntryTrigger` (L2095-2109):
  - `TRIG_OB_FIRST_ENTRY` (default): trade `lastEntryDir`.
  - `TRIG_SETUP_CONFIRM`: trade at market as soon as a setup is detected (`lastSetupDir`), before any retest of the zone.
  - `TRIG_MTF_CONFLUENCE`: First Entry, plus a requirement that more of the 7 TFs (M1..D1) lean that way than the other (`g_mtfBullCount > g_mtfBearCount`).
- Market order at the open of the next bar (L1601-1627).

## 2. Inputs (defaults)

**Group 1, Trading & Risk (L52-67)**
| Input | Default | Note |
|---|---|---|
| InpTradeMode | TRADE_MODE_AUTO | Auto trades live as soon as attached |
| InpEntryTrigger | TRIG_OB_FIRST_ENTRY | |
| InpLotSize | 0.01 | fixed lot, never normalized to volume step/min/max |
| InpSignalCooldown | 3 bars | |
| InpCloseOnOpposite | true | if false → can hold buy + sell at once on hedging accounts |
| InpUseDynamicSLTP | true | SL/TP = ATR multiples |
| InpSL_ATR_Mult / InpTP_ATR_Mult | 1.5 / 3.0 | |
| InpStopLossPts / InpTakeProfitPts | 400 / 800 | only if dynamic off; **0 = no SL** (L1607) |
| InpUseTrailing | true | **risky default**: fixed points, see §3 |
| InpTrailStartPts / InpTrailStepPts | 300 / 100 | "step" is really the trailing distance |
| InpMaxSpreadPts | 50 | in points: blocks all trading on 3-digit gold quotes (inference) |
| InpMagicNumber | 882026 | |

**Group 2, SMLS detection (L69-75)**: InpPivotPeriod 3, InpMidwayPivotPeriod 9, InpEnableOneSetup/TwoSetup/MidwaySetup true/true/true, InpMidwayMode MIDWAY_DEFENSIVE.

**Group 3, OB & Refiner (L77-83)**: InpOBValidityBars 500, InpMitigationLevel MIT_PROXIMAL, InpRefineOB true, InpRefineMode REFINE_DEFENSIVE, InpAtrPeriod 50, **InpBacktestBars 500**. This is presented as a display option, but it changes how many bars the live engine sees (`reqBars = max(250,min(2500,InpBacktestBars+180))`, L1247), so it also changes trading signals.

**Group 4, Visuals (L85-97)**: InpShowOB, colors, InpShowLiquidity, InpShowLiqText, InpShowSignals, InpShowLeftDash, InpShowRightMTFDash (all true), InpDashWidth 470, InpDashFontSize 8. Visual only.

## 3. Risk & money management

- **Lot sizing:** fixed `InpLotSize` (L1612, L1626). There is no %-risk, no tick-value/tick-size math, and no clamping to SYMBOL_VOLUME_MIN/MAX/STEP. Money at risk per trade changes with ATR, because SL is 1.5×ATR but the lot is fixed.
- **Hard SL at entry:** yes with defaults. With `InpUseDynamicSLTP=true`, slDist = max(1.5×ATR, stopsLevel+10pt), where ATR has a floor of 80 points (L1605-1611), so SL is always > 0. With dynamic mode off and `InpStopLossPts=0`, **no SL is sent** (L1607, L1610). TP is set the same way (3×ATR).
  - SL is a fixed ATR distance from the fill. It is **not placed beyond the OB**, so it is unrelated to the zone (see §6).
  - ATR used for live SL is `atrArr[totalBars-1]`, the bar that just opened (L558, L1605). It moves little with Wilder smoothing period 50.
- **Trailing (L1629-1663):** runs every tick, in Auto and in Visual mode. Once profit ≥ 300 points, SL moves to price − 100 points, and only ever forward.
  - Both values are fixed points and do not scale with the symbol or ATR. On 2-digit XAUUSD that is start $3, trail $1, versus an H1 SL of 1.5×ATR(50), typically tens of dollars (inference). Trailing would therefore dominate exits and turn the 1:2 SL:TP into small scalps.
  - No stops-level or freeze-level check is done before `PositionModify`.
- No break-even and no partial close.
- **Grid / martingale / lot multiplier / averaging down / recovery: NO.** There is one lot size and at most one position per direction (`CountPositionsByType(...)==0`, L2114, L2124).
  - **Hedging: possible.** If `InpCloseOnOpposite=false` on a hedging account, a buy and a sell can be open together. With the default (true), the opposite side is closed first (L2113, L2123).
- **Position limits:** at most 1 buy and 1 sell per symbol+magic (in practice 1 total with defaults). Cooldown of 3 bars between trades (L2087).
- **Daily loss / equity / drawdown guard:** none. **Session / news / Friday close:** none.
- **Spread filter:** `SYMBOL_SPREAD <= 50` points, checked only at entry (L2089-2090).
- **Slippage:** never set, so CTrade's default deviation applies. Filling mode: `SetTypeFillingBySymbol` (L2020). Margin mode: `SetMarginMode()` (L2019).
- **Magic & symbol filtering:** every position loop filters on `_Symbol` and `InpMagicNumber` (L1577-1579, L1593-1595, L1640-1642). It is safe alongside other EAs with different magics. Two instances on the same symbol with the same magic, for example on two timeframes, would interfere: closing each other's positions and blocking each other.

## 4. Execution realism

- **Closed bars only for signals:** yes. The loop stops at `lastClosedBar = totalBars-2` (L577-579), pivots are confirmed causally (`k <= p+pp = b`, L588), and trades fire on the first tick of a new bar (L2075-2087). There is no look-ahead in the live signal path.
- **Window dependence (not look-ahead):** the whole structure is rebuilt from scratch each bar on a sliding window of 680 bars (L1247-1257). The pivot state machine pops and relabels pivots (L619, L634 and others), so labels near the window start can change as it slides. Setups and signals therefore depend on window length (`InpBacktestBars`). The MTF table evaluates the chart's own TF on 320 bars (L1324), and that result can disagree with the main engine's 680 bars.
- **Entry is on a touch, even if the zone failed:** First Entry is checked (L1089-1092) **before** invalidation (L1150-1152). A bar that slices through a demand zone and closes below its bottom still produces a Long signal, and the EA buys at the next open. This contradicts the manual ("touches an OB that is not yet mitigated or invalidated").
- **Entry price:** next-bar open at market, which can be far from the zone if the touch bar reversed strongly. There are no limit orders at the zone.
- **MTF confluence:** uses `priceInDemand/Supply` computed from the **current forming bar** of each higher TF (L1209-1227), plus "BIAS"/"WAIT" states (L1384-1401). This is intrabar-dependent but causal, and it is reproducible in an "Every tick" test.
- **Errors:** results of `Buy`, `Sell`, `PositionClose` and `PositionModify` are never checked. `g_lastTradeBar` and the cooldown are set even if the order failed (L2116-2118).
- **Stops level:** respected for the initial SL/TP (L1604-1608). **Freeze level:** never checked.
- **Netting:** `CountPositionsByType` works on netting accounts. With CloseOnOpposite=false, a signal in the opposite direction would net or reverse the position.
- **Tester:**
  - Trailing acts per tick, so use "Every tick based on real ticks". "Open prices only" would misstate trailing and SL/TP fills.
  - Each new bar runs 8 engines (680 bars plus 7×320 bars across M1..D1), and the dashboards call `HistorySelect(0,now)` on every tick (L1887). Expect slow tests, and the tester must load M1 to D1 history.
- **In-chart "Historical Backtest" (L1120-1147, L1259-1287):**
  - Assumes entry at the close of the signal bar and checks SL before TP within a bar (conservative). Exits after 28 bars, although the comment says 24.
  - Ignores spread, cooldown, trailing, the one-position limit and close-on-opposite. It is **not** the EA's actual trade behavior.
  - Counts `outcomePts >= 0` as a win (L1274), while `isWin` uses `> 0` (L1146).

## 5. Bugs / red flags (verified)

1. **Entry after invalidation (L1089-1092 vs L1150-1152):** a long can fire on a bar that closed below the demand OB.
2. **Trailing in fixed points (L63-65, L1649-1658):** not scaled to symbol or ATR. On gold it overrides the ATR SL/TP design. No stops-level or freeze-level check.
3. **Spread filter in raw points (L66, L2090):** 50 points blocks trading on brokers that quote gold with 3 digits. The same issue applies to `80*_Point` and `10*_Point` floors (L1605-1608).
4. **No order-result handling (L1612, L1626, L1596, L1653).** Cooldown is consumed on failed orders (L2117-2118).
5. **"Display" input `InpBacktestBars` changes live signals** through the engine window (L1247).
6. **Lot not normalized (L55, L1612).** A non-step value such as 0.015 is rejected by the broker.
7. **`TRIG_SETUP_CONFIRM` enters at market when the setup is detected (L2099-2102).** Price may be far from the OB, while the SL is still only 1.5×ATR.
8. Minor: `lastEntryDir` keeps only the last OB touched on the bar (L1103), so with two opposite zones touched, direction depends on loop order. Win counting is inconsistent (L1146 vs L1274).

## 6. Manual (2 scanned pages, Thai)

- **What it claims:**
  - Port of "Smart Money Liquidity Structure [TradingFinder] OB Signal Setups".
  - Setup A is a 7-point structure (HH-HL-HH-HL-LH-HL-HH) with 2 untouched liquidity levels, "highest reliability". Setup B is 5 points with 1 liquidity level. Setup C is a BOS with ATR-scaled strong candle and a 4-factor quality score.
  - The OB Refiner "narrows the OB in Defensive or Aggressive mode **to reduce SL distance**".
  - The inputs table matches the code defaults (Auto, OB First Entry, 0.01/3, true, 1.5/3.0 or 400/800, trailing 300/100, spread 50, magic 882026, PP 3, cPP 9, Defensive, 500 bars, Proximal, refine Defensive, ATR 50 / backtest 500, dash 470/8).
- **Recommendations:**
  - "Drag the EA onto a currency pair or gold (XAUUSD) chart; recommended timeframes **M15, H1 or H4**."
  - "For auto-trading focused on big-picture accuracy, set `InpEntryTrigger = TRIG_MTF_CONFLUENCE`."
  - Use Visual Only for manual trading.
  - First load takes 2-5 s to sync M1-D1 data.
  - **No risk-per-trade, balance or lot recommendation; no backtest or performance figures.**
- **Claims not supported or contradicted by the code:**
  - "Refiner reduces SL distance": **contradicted**. SL is pure ATR or fixed points from the fill (L1607, L1621) and never references the OB edges. The refiner only changes the zone used to detect the touch.
  - "First Entry when price touches an OB not yet mitigated/invalidated": **partly contradicted** (red flag 1).
  - "Setup A highest reliability": unverifiable. There are no statistics.
  - The trailing description "start 300, step 100" matches the code, but the manual does not warn that it is in points and symbol-dependent.

## 7. Demo-test recommendation

The EA works on any symbol; the only symbol-specific values are point-based defaults. Defaults (trail 300/100, spread 50, floors 80pt) are proportionate to **5-digit FX majors** on H1, but undersized for gold (inference from point scaling).

- **Candidate A (follows the manual's symbol and its confluence tip): XAUUSD H1**, on a broker quoting gold with 2 digits (check `_Point = 0.01`):
  - InpTradeMode=AUTO, InpEntryTrigger=TRIG_MTF_CONFLUENCE, InpLotSize=0.01, InpSignalCooldown=3, InpCloseOnOpposite=true
  - InpUseDynamicSLTP=true, SL 1.5 / TP 3.0
  - **InpUseTrailing=false**, so the ATR SL/TP can be judged without the $3/$1 trail (my adjustment)
  - InpMaxSpreadPts=50 on 2-digit gold (raise to about 500 if `_Point=0.001`)
  - Detection and OB inputs at defaults. Magic left at default; make it unique if another instance runs.
  - Demo risk: 0.01 lot. SL is about 1.5×ATR(50) H1, so the dollar risk per trade swings with gold volatility. Keep it ≤ 0.5% of demo balance.
- **Candidate B (vendor defaults, where they are scaled sensibly): EURUSD H1**, all defaults (OB First Entry, trailing on at 300/100 = 30/10 pips, spread 50 = 5 pips). Demo risk 0.01 lot, roughly 15-25 pip SL (inference), well under 0.5% on a $10k demo.
- **Robustness: 2/5.** The setup logic is causal and closed-bar. However, the structure engine is rebuilt on a sliding window (signals depend on window length), entries fire on zone failure, the SL ignores the zone, there are many interacting parameters, and there is zero performance evidence.
- **Risk control: 2/5.** On the plus side: a hard ATR SL by default, fixed small lot, one position per side, no martingale or grid, a spread filter and a magic filter. On the minus side: no %-risk, no daily-loss or drawdown guard, no session or news filter, no retcode handling, and point-based trailing and spread settings that misfire on gold.
- **Should it be demo-tested?** Yes, as a mid/low-priority candidate. Start with Candidate B to see the behavior the vendor tuned for, and use Candidate A with trailing off to test the manual's gold claim.

## 8. Evidence gaps

- The manual has no backtest, forward-test or performance numbers, and no risk guidance.
- The in-chart "Historical Backtest" is a simplified signal simulation (§4), not account results.
- The `.ex5` (116,640 bytes, dated the same day as the `.mq5`) cannot be verified as compiled from this source. Recompile from the `.mq5` before testing.
- The quality of the "TradingFinder" port is unknown. The original Pine logic is not available to compare against.
- Behavior on 3-digit gold and on different stops levels is untested. Recommended timeframes are given without justification.
