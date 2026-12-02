# SwingClock_EA — static review

Source: `ea_pkg/EAs/SwingClock_EA.mq5` (2091 lines, all read). Manual: `ea_pkg/Manuals/SwingClock_EA__MTRADERS_SwingClock_EA_Manual_TH.pdf` (2 scanned pages, read visually).

## 1. Identity

- Name: "Swing Clock [GBB] Empirical Hazard & Odds EA", a port of a Pine Script v6 indicator (L1-4). `#property version "1.00"`, copyright "2026, MTRADERS x GBB Swing Clock" (L6-8).
- Strategy type: **ATR-zigzag swing reversal (trend-following, stop-and-reverse style)**, plus an optional **counter-trend "top/bottom is in" fade** driven by an empirical hazard/probability model.
- Engine (`StepEngine`, L218-298): runs bar by bar on closed bars. It tracks the current swing extreme `pe` and the deepest pullback since then `deep`. When the pullback reaches `k × ATR` (k = 1.5/2.5/4.0 for Micro/Standard/Major, L791; ATR = Wilder RMA(14), L220-229), the swing is **confirmed** and the direction flips (L276-296).
- Probability model (`AbsorbBook`/`CellOf`, L357-528; forecast L1011-1092):
  - Statistics from past swings in the history window, held in 160 cells × 5 counters (L319, L364).
  - `pIn` ("Top/Bottom in" probability) = clipped retracement ratio `rho = dir·(pe−c)/(k·atr)` plus a shrunk residual correction (L1030, L300-305).
  - So `pIn` is mostly **how much of the k·ATR reversal threshold price has already retraced** (my reading of L1030 + L304).
- Entry signals (L1161-1242), evaluated on closed bar s=1 and traded at the next bar's open (L852-877):
  1. **Confirm** (STRAT_BOTH or CONF_ONLY): on the bar a swing is confirmed, trade in the **new** direction (`d` is read after the flip, L1013, L1168-1179). Example: an up-swing confirmed by a 2.5·ATR drop from the high gives a SELL.
  2. **Turn** (STRAT_BOTH or TURN_ONLY): within the current swing, if `pIn ≥ InpMinPinToTurn` (65%), extent `a ≥ 1.2` ATR, and the bar closed against the swing (L1182-1195), fade the swing.
  - Confirm has priority over Turn (else-if, L1182).
  - A signal is only emitted if it **differs from the simulated position `simPos`** (L1197) and respects a 5-bar cooldown (L1161).

## 2. Inputs (defaults)

**Group 1, Trading (L53-69)**
| Input | Default | Note |
|---|---|---|
| InpTradeMode | TRADE_MODE_AUTO | live trading as soon as attached |
| InpEntryStrategy | STRAT_BOTH | mixes trend reversal + counter-trend fade |
| InpLotSize | 0.01 | fixed, not normalized |
| InpMinPinToTurn | 65.0 | |
| InpSignalCooldown | 5 bars | applies to simulated signals only |
| InpCloseOnOpposite | true | if false → buy and sell can coexist (hedging) |
| InpUseLevelSLTP | true | SL = 1.8×ATR; TP = 75% level or 3×ATR |
| InpSL_ATR_Mult / InpTP_ATR_Mult | 1.8 / 3.0 | |
| InpStopLossPts / InpTakeProfitPts | 400 / 800 | only if level mode is off; **0 = no SL** (L1564) |
| InpUseTrailing | true | **risky default**: fixed points |
| InpTrailStartPts / InpTrailStepPts | 300 / 100 | step = trailing distance |
| InpMaxSpreadPts | 50 | raw points |
| InpMagicNumber | 888999 | |

**Group 2, Engine (L71-76)**: presetSel PRESET_STANDARD (k=2.5, ATR14), kCustom 2.5, nCustom 14, srcSel SRC_WICKS. **InpHistoryBars 1200** is the statistics window; it also changes live signals.

**Group 3, Display (L78-86)**: showLv true, lvLen 30, showWin, showTags, showZig, glowOn, showLive, showSignals (all true).

**Group 4, Theme/Dash (L88-96)**: themeSel NEON, colours, InpShowLeftDash/RightMeter true, InpDashWidth 475, InpDashFontSize 8.

**Group 5, Alerts (L98-104)**: alLevel true, alOdds false, alThr 65, alLikely true, alConf true, alOverdue false. These show popups only.

Hard-coded model constants (L109-119): DISCARD 2, ALPHA 0.5, M_HAZ 80, M_BAND 25, N_POOL 10, WARM_SWINGS 30, N_MAX_REC 500.

## 3. Risk & money management

- **Lot sizing:** fixed `InpLotSize` (L1570, L1596). There is no %-risk, no tick-value math, and no volume min/max/step clamp.
- **Hard SL at entry:** yes with defaults, at `max(1.8×ATR14, 100 points)` from the fill (L1555, L1581).
  - If `g_eng.atr==0`, it falls back to the fixed 400/800 points (L1562-1567).
  - Setting level mode off with `InpStopLossPts=0` sends **no SL**.
- **TP:**
  - For a buy, TP is the 75% extension level `p0 + L75·atr0`, used only when the new swing is up and that level is more than 0.8 ATR above the ask. Otherwise TP is `max(3×ATR, 150 points)` (L1556-1560); sells mirror this (L1582-1586).
  - Turn (fade) trades always use the ATR TP, because the level needs the swing direction to match the trade.
- **Trailing (L1599-1641):** runs every tick in Auto mode only (L838-839). Once profit ≥ 300 points, SL is set to price − 100 points.
  - Fixed points, not ATR-scaled. No stops-level or freeze-level check.
  - On 2-digit gold that is start $3, trail $1, far tighter than a 1.8×ATR SL (inference).
- No break-even and no partial close. The manual's "partial close" advice is manual-only.
- **Grid / martingale / lot multiplier / averaging down / recovery: NO.** Lot is constant, and at most one position per direction (L860, L870).
  - **Hedging: possible** only if `InpCloseOnOpposite=false` (L858-859, L868-869).
- **Position limits:** 1 buy and 1 sell per symbol+magic (in practice 1 total by default). The real-trade cooldown is only "one trade per bar" (L852). The 5-bar cooldown applies to the simulated signal stream (L1161).
- **Daily loss / equity / drawdown guard:** none. **Session / news / Friday close:** none.
- **Spread filter:** `SYMBOL_SPREAD ≤ 50` points at entry (L854).
- **Slippage:** `SetDeviationInPoints(20)` (L805). Filling: `SetTypeFillingBySymbol` (L806).
- **Magic & symbol filtering:** all position loops filter on `_Symbol` and magic (L1519-1521, L1537-1539, L1612-1614). It is safe next to other EAs with different magics, but not two instances with the same magic on one symbol.

## 4. Execution realism

- **Closed bars only:** the engine loops `s = copied-1 … 1` (L944-945) and never uses bar 0 for signals. Trades are placed on the first tick of the new bar (L841-877).
- **No look-ahead in the hazard book:** outcomes for past "live" observations (`yin`, `yn`, `yc`) are written only when a later swing is confirmed (L474-511), using information available at that bar. This is causal.
- **Sliding-window recompute:** each new bar, the entire engine and book are rebuilt from the last ≤1200 bars (L894-905).
  - Early swings depend on where the window starts: the engine always starts in the "up" direction (L240-249).
  - The statistics base is small. `g_fReady` (≥30 swings per direction, L1036) is computed but **used only for alerts** (L1120), **not to gate trades**. Turn trades can fire on an immature, mostly prior-driven model.
- **Live signal gated by a simulated position (L1197):** a last-bar signal is emitted only if `sig != simPos`, where `simPos` is an in-memory stop-and-reverse simulation. It ignores the real SL, TP and trailing.
  - The EA can never take two consecutive trades in the same direction, even after the real position was stopped out or hit TP.
  - A Confirm signal that follows a same-direction Turn signal is suppressed.
- **Errors:** results of `Buy`, `Sell`, `PositionClose` and `PositionModify` are not checked. `g_lastTradeBarTime` is set even if the order failed (L862-863, L872-873).
- **Stops level:** **not checked anywhere**. Only fixed minimums of 100 points (SL) and 150 points (TP) are applied. A larger broker stops level would cause rejected orders.
- **Netting:** works. With CloseOnOpposite=false, opposite signals would net or reverse the position.
- **Tester:**
  - Signals are bar-based, but trailing is tick-based, so use "Every tick based on real ticks".
  - Every new bar reruns the full engine on 1200 bars, including bisection `SolveX` on the last 250 bars and on every new extreme (L1052-1058, L1083-1088). It is CPU heavy, especially on M1/M5.
  - The tester must supply ≥1200 bars of history before the start date. Otherwise the window, and therefore the signals, differ from live.
- **In-chart "Historical Backtest" (L1197-1249):** a stop-and-reverse simulation at bar closes. It has no SL, TP, trailing or spread, and counts `diff ≥ 0` as a win (L1204). It does **not** represent the EA's real trades.

## 5. Bugs / red flags (verified)

1. **Real entries depend on a simulated position (L1197, L1237-1241),** not on actual positions. Same-direction re-entries are impossible, and SL/TP exits are invisible to the signal logic.
2. **Turn trades are not gated by model readiness:** `g_fReady` is used only for alerts (L1036, L1120 vs L1161-1195).
3. **Trailing in fixed points with no stops-level check (L65-67, L1621-1637).** On gold it dominates exits.
4. **No `SYMBOL_TRADE_STOPS_LEVEL` check for SL/TP (L1547-1597)** and no order-result handling.
5. **Spread filter and minimums in raw points (L68, L854, L1555, L1560).** These depend on the symbol's digits, e.g. 3-digit gold.
6. **`InpHistoryBars` (labelled as a statistics setting) changes live trading** through the window and book (L894).
7. Minor:
   - Visual `startShift = maxScan` (L1263) can differ from the engine's `copied-1` if fewer bars are copied. Display only.
   - Win counting includes zero (L1204).

## 6. Manual (2 scanned pages, Thai)

- **What it claims:**
  - "Developed from the Swing Clock [GBB] algorithm": measures swings by k×ATR reversal and builds a 160-cell empirical hazard & survival shrinkage table to estimate Top/Bottom-in odds, time window and extension targets. The code matches: 160 cells at L319/L364.
  - Three extension levels 50/75/90% with touch odds. Code: L1085-1092.
  - A time-window clock with an overdue warning.
  - "Intelligent auto-trading: trade on swing confirmation and on counter-trend when the ending probability is high."
  - Inputs table: TradeMode Auto, Strategy mixed, 0.01 lot, MinPin 65%, LevelSLTP true ("SL from ATR, TP to the 75% level automatically"), 400/800, trailing true 300/100, magic 888999, Standard 2.5, kCustom/nCustom 2.5/14, Wicks, showLv/lvLen true/30, Neon theme. These match the code.
- **Recommendations:**
  - "Trend riding: when the card shows EXTENDING and the odds of hitting the 50% level are > 60%, hold trend trades to the 50% or 75% line."
  - "Reversal caution: when Top/Bottom-in > 65-75% or TOP/BOTTOM LIKELY IN shows, prepare to take partial profit or wait to fade."
  - "Swing size: Micro (1.5 ATR) for scalping, **Standard (2.5 ATR) for swing trading on M15, H1 or H4**."
  - **No symbol recommendation, no risk-per-trade or balance guidance, no backtest or performance figures.**
- **Claims not supported or contradicted by the code:**
  - "TP to the 75% level automatically": **only partly true**. It applies only to trades in the new swing's direction and only if the level is more than 0.8 ATR away. Otherwise TP is 3×ATR, and fade trades always use 3×ATR (L1556-1560, L1582-1586).
  - "Partial close" advice: **not implemented**. There is no partial close or break-even in the code.
  - The "EXTENDING + 50% odds > 60%" hold rule: **not used by the auto-trader**. The `g_fT50` odds are display-only.
  - "Empirical" probabilities: the model is not required to be warmed up before it trades (red flag 2), so early odds are mostly prior plus retracement ratio.

## 7. Demo-test recommendation

The EA works on any symbol. The manual gives timeframes only.

- **Candidate A (cleanest, most transparent logic): EURUSD H1**, my inference: a liquid 5-digit major on which the point-based defaults are proportionate.
  - presetSel=PRESET_STANDARD, srcSel=SRC_WICKS
  - **InpEntryStrategy=STRAT_CONF_ONLY**, which avoids the un-warmed fade model and makes the EA a plain 2.5-ATR reversal follower
  - InpLotSize=0.01, InpCloseOnOpposite=true, InpUseLevelSLTP=true (SL 1.8 / TP 3.0)
  - InpUseTrailing=true at 300/100 (30/10 pips; matches the vendor default), InpMaxSpreadPts=50, InpHistoryBars=1200 (default), unique magic
  - Demo risk: 0.01 lot, SL about 1.8×ATR14 H1 (roughly 15-25 pips, inference), well under 0.5% on a $10k demo
- **Candidate B (vendor default mix, manual timeframe): XAUUSD H1**, on a 2-digit-quoted gold symbol.
  - InpEntryStrategy=STRAT_BOTH, InpMinPinToTurn=65, Standard preset
  - **InpUseTrailing=false**, because the 300/100-point trail is only $3/$1 on gold (my adjustment)
  - InpMaxSpreadPts=50 (×10 if gold is 3-digit)
  - InpHistoryBars=2000, to bring the book closer to its own 30-swings-per-side readiness threshold (inference; costs CPU)
  - Demo risk 0.01 lot, ≤ 0.5% of balance
- **Robustness: 2/5.** The core ATR-zigzag reversal is simple, causal and closed-bar. However: live entries are gated by a simulated stop-and-reverse state, the "empirical" model trades before it is warmed up and is rebuilt each bar on a short sliding window, and there is no performance evidence.
- **Risk control: 2/5.** On the plus side: a hard ATR SL by default, fixed small lot, one position per side, no grid or martingale, a spread filter, a deviation set, and magic filtering. On the minus side: no %-risk, no daily-loss, equity or session guards, no stops-level check, no retcode handling, and point-based trailing.
- **Should it be demo-tested?** Yes, at low/mid priority. Candidate A tests the simple trend-reversal core; Candidate B tests the vendor's headline probability fade.

## 8. Evidence gaps

- The manual has no backtest, forward-test or performance data, and no risk or symbol guidance.
- The in-chart backtest is a no-SL stop-and-reverse simulation, not account results.
- The original Pine "Swing Clock [GBB]" spec ("Spec v0.2", referenced at L154) is not available to verify the port.
- The `.ex5` (108,696 bytes, same date as the `.mq5`) cannot be confirmed to match the source. Recompile before testing.
- How many swings 1200 bars yields on each symbol/TF (and thus whether `g_fReady` is ever true) is unknown without running it.
