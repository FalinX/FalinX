# MTRADERS 10-EA package: ranked demo-testing plan

Date: 2026-12-02. Scope: analysis and demo-test planning only. No trades placed, no accounts touched.

**Method.** All 10 `.mq5` sources were read in full, along with all 10 Thai manuals. Five manuals are scanned images and were read page by page. The key claims (grid defaults, SL handling, magic numbers, trailing logic, drawdown guards, signal gating) were then re-checked against the source code. Line references point to the `.mq5` files. Detailed per-EA reviews (inputs, risk logic, bugs, manual vs code) are in `per_ea_reports/`.

---

## 1. Bottom line

1. **There is no performance evidence anywhere in the package.** None of the 10 manuals contains a backtest, forward test or trade statistics. The on-chart "win rate", "accuracy", "Deeptest" and "Backtest" panels are simplified in-sample simulations. TPO's panel even applies today's levels to past bars (look-ahead). This ranking is therefore based on **engineering quality and risk control, not proven edge**. Every candidate is provisional until it passes the Strategy Tester gate in Phase 0.
2. **Four EAs contain a stop-loss-free grid/martingale**: MarketCore, PineTunnel, TPO and Supply & Demand (lot multipliers ×1.4 to ×1.8, up to 5-6 orders, no SL on grid or recovery orders). It is **off by default**. However, MarketCore, PineTunnel and TPO save their GRID/RECO/TPSL button state in terminal global variables, and that saved state overrides the inputs after a restart (TPO L1143-1159; same pattern in the other two). A single click on "ALL" turns martingale on. **Grid and recovery modes are excluded from this plan entirely.**
3. **Magic number collision:** Supply & Demand, SwingClock and TitpaudTrendArcs all default to `888999`. Change them before any two share an account.
4. **The "max drawdown guards" do not limit drawdown.** In PineTunnel, TPO and MarketCore the guard compares `balance − equity`, which is only the floating loss on open positions across the account (PineTunnel L1596, TPO L1197, MarketCore L787). Realized losses never trigger it, and it stops new entries but never closes anything. Treat these EAs as having **no drawdown protection**. That protection has to come from your own monitoring (section 6).
5. **Only three EAs size by % risk**: MarketCore, PineTunnel and TPO, and their calculation is correct. The other seven use a fixed lot, so you must size the lot by hand per symbol (formula in section 3).
6. **Fixed-point trailing and spread inputs are scaled for 5-digit FX.** On gold, a 300/100-point trail is a $3/$1 trail. Several EAs (VPAnatomies, SwingClock, SMLS) trail only 100 points (10 pips) behind price once +300 points, which turns their designed SL/TP bracket into scratch trades. This plan turns fixed-point trailing **off** for baseline tests, so each strategy's own exit logic is what gets measured.
7. **Recompile from `.mq5`.** The `.ex5` files cannot be verified against the sources, and MonteCarloForecast's manual lists defaults that differ from its source in 4 inputs.

---

## 2. Package-wide comparison

| EA | Strategy type | Grid / martingale | Hard SL by default | Lot sizing | Notable guards | Robustness (1-5) | Risk control (1-5) | Verdict |
|---|---|---|---|---|---|---|---|---|
| MonteCarloForecast | Momentum (200-bar return z-score; the "Monte Carlo" part is cosmetic, L781) | No | Yes, 2.5×ATR50 | Fixed | None | **3** | 3 | Test (top) |
| PineTunnel | Trend: EMA 12/26 cross, Supertrend or RSI | Yes, off | Yes in TP/SL mode, 2×ATR | **% risk (correct)** | Spread; DD guard (weak) | 2 | 3 | Test, TP/SL only |
| TPO | Market Profile: prior-day value-area breakout / reversion | Yes, off | Yes in TP/SL mode, 2×ATR | **% risk (correct)** | Spread; DD guard (weak) | 2 | 3 | Test, TP/SL only |
| TitpaudTrendArcs | Trend structure: arc breakout/bounce | No | Yes, 2×ATR50 | Fixed | None | 2 | 3 | Test |
| VPAnatomies | Volume profile shape (POC / VAH / VAL) | No | Yes, 35% of 100-bar range | Fixed | Spread | 2 | 3 | Test |
| MarketCore | 2-candle reversal + swing-structure filter | Yes, off | Yes in TP/SL mode, 350 pts | **% risk (correct)** | Spread; DD guard (weak) | 2 | 3 | Test, TP/SL only |
| SwingClock | ATR-zigzag swing reversal (+ optional hazard-model fade) | No | Yes, 1.8×ATR | Fixed | Spread | 2 | 2 | Test |
| SMLS_MultiTF | Supply/demand "order block" first touch, multi-TF | No | Yes, 1.5×ATR | Fixed | Spread | 2 | 2 | Test |
| Supply & Demand Zones | Supply/demand zone first touch | Yes (MODE_GRID), off | Yes in TP/SL mode (zone-based) | Fixed | None | 2 | 2 | Test, TP/SL only |
| Structure Zones (SMC) | OB/FVG retest in direction of BOS | No | Yes, zone ± 100 pts | Fixed | None | 2 | 2 | **Not in top 10** (section 5) |

---

## 3. Rules that apply to every candidate

- **Demo account:** hedging type, USD, **$10,000** balance, the same broker you would use live, with commission set as it would be live.
- **Grid and recovery off.** For MarketCore, PineTunnel and TPO, open the Global Variables window (F3) and delete the EA's `*_MM_*` keys before attaching. Then confirm the on-chart badge reads **TP/SL only**. Never click GRID, RECO or ALL.
- **Unique magic numbers**, as assigned below.
- **Lot sizing for fixed-lot EAs:** `lot = (balance × risk%) / (SL distance in price × contract size)`, rounded **down** to the broker's volume step. Recompute weekly from current ATR. These EAs do not clamp or round the lot themselves.
- **Check broker symbol specs first:** digits, contract size, minimum lot, stops level, typical spread. Gold may be quoted with 2 or 3 digits. With 3 digits, multiply every point-based input by 10.
- **Strategy Tester mode:** "Every tick based on real ticks". Several EAs trade intrabar or trail on every tick, so "Open prices only" results are meaningless.
- **Ignore the EA dashboards' statistics.** Measure from MT5 trade history filtered by magic.

---

## 4. Ranked top 10 demo candidates

Common pass/fail criteria (section 4.11) apply to every candidate, in addition to its own specific checks.

### #1: MonteCarloForecast_EA, EURUSD H4
- **Strategy:** time-series momentum. It goes long or short when the 200-bar mean return, scaled to a 40-bar horizon, clears the probability threshold. It reverses on an opposite signal and holds one position at a time.
- **Starting settings:**
  - `InpTradeMode=TRADE_AUTO`, `InpMinProbBuySell=56`
  - `InpUseTargetSLTP=true`, `InpTgtMode=TGT_ATR`, `InpUpTgtATR=2.5`, `InpDnTgtATR=2.5` (keep these symmetric)
  - `InpUseTrailing=false`. The 300-point trail is 30 pips, which is below one H4 ATR and would cut the ATR bracket short (inference).
  - `InpMagicNumber=777888`
  - In the Tester, also set `InpShowDash=false` and `InpShowMCTable=false` for speed.
- **Demo risk:** 0.5% per trade. Example: ATR50(H4) = 0.0035 gives an SL of about 87 pips, so a lot of about 0.05 risks about $44. Recompute weekly.
- **Rationale:**
  - It has the highest robustness score: few parameters, closed-bar, no look-ahead, and a well-documented market effect.
  - H4 keeps spread and commission small relative to the stop.
  - It is the only higher-timeframe candidate, which adds diversification.
- **Risks / red flags:**
  - Fixed lot only; no spread, daily-loss or session guard.
  - Order results are never checked. That includes close-before-reverse, so a failed close could leave a buy and a sell open together.
  - The cooldown input only affects chart arrows.
  - Backtests are very slow because the full history is rescanned on every tick.
  - Manual defaults differ from the source.
- **Specific checks:** after every reversal, confirm that the previous position closed. There must never be a simultaneous buy and sell under this magic.
- **Minimum test:** 16 weeks **and** ≥30 closed trades.

### #2: PineTunnel_EA, EURUSD H1, EMA mode
- **Strategy:** trend following on an EMA 12/26 cross. It reverses on an opposite signal and holds one position at a time.
- **Starting settings:**
  - `InpEntryMode=PT_MODE_EMA`
  - `InpQtyType=PT_QTY_PCT_EQUITY`, `InpQtyValue=0.5`
  - `InpSlAtrMult=2.0`, `InpTpAtrMult=3.5`, `InpUseTrailing=true`, `InpTrailAtrMult=1.5`, `InpMaxPyramid=1`
  - `InpEnableTPSL=true`, `InpEnableGrid=false`, `InpEnableRecovery=false`
  - `InpMaxSpreadPts=20`, `InpMaxDDGuardPct=10`, `InpMagic=202605`
- **Demo risk:** 0.5% nominal. The 1.5×ATR trail tightens the stop immediately after entry (L1649), so the effective risk is about 0.375%.
- **Rationale:**
  - Correct %-risk sizing, a hard ATR stop and a spread filter.
  - Closed-bar EMA logic with no look-ahead.
  - The simplest, most transparent trend baseline in the package.
- **Risks / red flags:**
  - Grid/recovery is one click away and its state persists (`PT_MM_*` global variables).
  - The trailing stop has no start threshold.
  - The "Deeptest" panel and stepped P/L zones are cosmetic; some labels show made-up P/L.
  - Do **not** use Supertrend mode: its live signal lags its own simulation by one bar.
- **Specific checks:** average realized loss should be about 1.5×ATR and at most 0.5% of equity. The badge must stay "TP/SL" after every terminal restart.
- **Minimum test:** 12 weeks **and** ≥50 closed trades.

### #3: TPO_EA, GBPUSD H1, value-area breakout
- **Strategy:** auction / Market Profile. It trades breakouts of the previous day's value area (VAH/VAL), on closed bars.
- **Starting settings:**
  - `InpStrategyMode=TPO_STRAT_VA_BREAKOUT`, `InpSessionTF=PERIOD_D1`, `InpTpoBarTF=PERIOD_M30`
  - `InpQtyType=TPO_QTY_EQUITY_PCT`, `InpQtyValue=0.5`
  - `InpSlAtrMult=2.0`, `InpTpAtrMult=3.5`, `InpTrailAtrMult=1.5`, `InpMaxPyramid=1`
  - `InpMaxSpreadPts=25`, `InpMaxDDGuardPct=10`, `InpEnableTPSL=true`, grid/recovery false, `InpMagic=202606`
- **Demo risk:** 0.5%.
- **Rationale:**
  - Correct %-risk sizing.
  - A different strategy family from #1 and #2: auction levels rather than momentum.
  - GBPUSD gives a clean London-session daily structure and diversifies away from EURUSD. The symbol choice is my inference; the reviewer's evidence-neutral default was EURUSD.
- **Risks / red flags:**
  - Persistent GRID/RECO state, and the button bar is always shown (its hide input is unused).
  - With grid on, every order goes out with no SL/TP (L1323). On a netting account the grid adds without limit.
  - The HUD backtest has look-ahead.
  - The profile depends on the chart timeframe.
  - No session or news filter.
- **Specific checks:** verify a sample of trades against the prior day's VAH/VAL drawn on the chart. Entries should come only after a closed bar beyond the level.
- **Minimum test:** 12 weeks **and** ≥40 closed trades. This EA trades about once per day at most, so extend the test if needed.

### #4: TitpaudTrendArcs_EA, XAUUSD H1
- **Strategy:** trend structure. It fits arcs through swing highs and lows and trades breakouts and bounces, with stop-and-reverse and one position at a time. XAUUSD H1 is the manual's own recommendation (M15-H1).
- **Starting settings:**
  - Defaults, with `InpTradeMode=TRADE_BOTH`, `InpSLTPMode=SLTP_ATR`, `InpSL_ATR=2.0`, `InpTP_ATR=4.0`, `InpHistoryBars=1200`
  - **`InpUseTrailing=false`**. The 300-point trail is $3 on gold, versus an SL of 2×ATR50.
  - **`InpMagicNumber=889003`**
- **Demo risk:** ≤0.5%. At 0.01 lot, $1 per $1 move: if ATR50 = $12, the SL is $24, which is 0.24%. Scale the lot to target 0.4-0.5%.
- **Rationale:**
  - Covers gold with the manual's own symbol and timeframe.
  - Trend-structure logic adds diversification.
  - The ATR SL/TP is always attached.
- **Risks / red flags:**
  - About 30 parameters fitted to curves.
  - When buy and sell signals fire on the same bar, buy always wins (L2020).
  - Trades arcs that are unconfirmed or hidden on the chart.
  - No spread, session or daily-loss guard, and no order-result checks.
- **Specific checks:** the long/short split should not be heavily long-biased beyond what the trend explains. Check the spread paid around the daily rollover, since there is no spread filter.
- **Minimum test:** 12 weeks **and** ≥50 closed trades.

### #5: VPAnatomies_EA, EURUSD H1
- **Strategy:** volume profile. It classifies the shape of the 100-bar tick-volume profile (D / B / P / double distribution) and trades reversion or momentum around POC, VAH and VAL.
- **Starting settings:**
  - Defaults: `InpTradeMode=TRADE_MODE_AUTO`, `InpStrategy=VP_STRAT_ALL_ANATOMIES`, `InpCloseOnOpposite=true`, `InpMaxSpreadPts=50`, `InpMagicNumber=668899` (already unique)
  - **`InpUseTrailing=false`**. The default trail sits 10 pips behind price once +30 pips, while the SL is about 35% of the 100-bar range.
- **Demo risk:** ≤0.5%. With an SL of about 35-70 pips (inference), a lot of about 0.05 risks roughly 0.2-0.35%.
- **Rationale:**
  - A unique strategy family.
  - Filling mode is handled and there is a spread filter.
  - The SL is always attached, the magic is unique and there is no grid.
- **Risks / red flags:**
  - The cooldown input does nothing in live trading.
  - The on-chart backtest counts open trades as wins and uses a different window from live signals.
  - The input label says SL/TP sit at profile levels, but they are actually range percentages.
  - No stops-level or order-result checks.
- **Optional variant:** after 6 weeks, a second instance on a separate account can test the vendor default with trailing **on**, to measure the effect of the trail.
- **Minimum test:** 12 weeks **and** ≥50 closed trades.

### #6: MarketCore_EA, USDJPY H1
- **Strategy:** price-action reversal. A 2-candle engulfing-style pattern with body > 0.25×ATR, filtered by swing-structure bias (`SIG_CISD_AND_BOS`).
- **Starting settings:**
  - `InpSignalSrc=SIG_CISD_AND_BOS`, `InpEnableTPSL=true`, grid/recovery false
  - `InpUseRiskLot=true`, `InpRiskPct=0.5`
  - `InpSlPoints=350`, `InpTpPoints=700` (35/70 pips on 3-digit JPY, the same scale as 5-digit majors)
  - `InpUseBreakEven=true`, `InpBeTriggerPts=250`, `InpUseTrail=true`, `InpTrailPts=200`
  - `InpMaxSpreadPts=20`, `InpMaxDDGuardPct=10`, `InpUseMTFConfirm=false`, `InpMagic=202611`
- **Demo risk:** 0.5%.
- **Rationale:**
  - Correct %-risk sizing.
  - Adds a reversal/price-action family on a third FX pair. The symbol choice is inference; the point scaling matches.
- **Risks / red flags:**
  - **On attach or restart it immediately trades the latest signal in its 350-bar window, however old.** `m_lastTradedSigTime` starts at 0 (L163, L900-925). Close or exclude that first trade.
  - `SIG_OB_BOUNCE` mode also fires reversal-pattern signals, so don't use it.
  - The MTF filter only works while the dashboard is drawn.
  - Grid state persists (`MC_MM_*`).
  - The spread filter and DD guard halt all position management.
  - The edge rests on a very generic pattern.
- **Specific checks:** log and exclude any trade opened within 1 bar of attaching. Confirm no entry occurs while spread exceeds 2 pips.
- **Minimum test:** 12 weeks **and** ≥50 closed trades.

### #7: SwingClock_EA, GBPUSD H1, confirmed swings only
- **Strategy:** swing reversal. It flips direction when price pulls back 2.5×ATR from the swing extreme.
- **Starting settings:**
  - `presetSel=PRESET_STANDARD`, `srcSel=SRC_WICKS`
  - **`InpEntryStrategy=STRAT_CONF_ONLY`**, which avoids the hazard-model fades that trade before the model is warmed up (L1036/L1120)
  - `InpCloseOnOpposite=true`, `InpUseLevelSLTP=true` (SL 1.8×ATR, TP 75% extension or 3×ATR)
  - **`InpUseTrailing=false`**, `InpMaxSpreadPts=50`
  - **`InpMagicNumber=889002`**
- **Demo risk:** ≤0.5%. With an SL of about 20-30 pips (inference), a lot of about 0.15-0.2 on $10k.
- **Rationale:**
  - Simple, causal, closed-bar swing logic.
  - Adds a swing-reversal profile that differs from the trend candidates.
- **Risks / red flags:**
  - Live entries are gated by an internal stop-and-reverse simulation that ignores real exits (L1197, verified). After a stop-out **it cannot re-enter in the same direction**, so trade count will be lower than the chart arrows suggest.
  - No stops-level check, no order-result checks, no daily-loss or session guards.
- **Specific checks:** the trade count should match the confirmed-swing arrows. Count missed same-direction re-entries after stop-outs.
- **Minimum test:** 12 weeks **and** ≥40 closed trades.

### #8: SMLS_MultiTF_EA, XAUUSD H1, multi-TF confluence
- **Strategy:** supply/demand "order block" zones with multi-timeframe confluence. XAUUSD and the confluence trigger are the manual's own recommendations.
- **Starting settings:**
  - `InpTradeMode=TRADE_MODE_AUTO`, `InpEntryTrigger=TRIG_MTF_CONFLUENCE`, `InpUseDynamicSLTP=true` (SL 1.5×ATR / TP 3×ATR), `InpCloseOnOpposite=true`
  - **`InpUseTrailing=false`**
  - `InpMaxSpreadPts=50` for 2-digit gold; about **500** for 3-digit gold, otherwise the filter blocks every trade
  - `InpMagicNumber=882026`
- **Demo risk:** ≤0.5%. Compute from 1.5×ATR50(H1) on gold.
- **Rationale:** the zone family, tested with the vendor's preferred trigger and symbol.
- **Risks / red flags:**
  - A long still fires on a bar that touched demand but closed through it, because the touch is checked before invalidation (L1089 vs L1150). The manual claims the opposite.
  - The SL is ATR-only, never placed at the zone.
  - Signals depend on a sliding history window.
  - No guards and no order-result checks.
- **Specific checks:** count entries on bars that closed beyond the zone. If they exceed about 20% of entries, flag them as a structural flaw.
- **Minimum test:** 12 weeks **and** ≥40 closed trades.

### #9: MonteCarloForecast_EA, XAUUSD H1 (robustness cross-check of #1)
- **Strategy:** the same momentum rule as #1, run on a different asset and timeframe.
- **Starting settings:**
  - Same as #1, but `InpMinProbBuySell=60` (the manual's tip), **`InpUseTrailing=false`**
  - **`InpMagicNumber=777889`**
- **Demo risk:** ≤0.5%, sized from 2.5×ATR50(H1) on gold.
- **Rationale:**
  - A rule with genuine edge should not work on one symbol and timeframe only.
  - Running #1 and #9 side by side shows whether the top-ranked logic generalizes.
  - It is the cheapest robustness test available.
- **Risks / red flags:** same as #1, with larger per-trade dollar swings on gold.
- **Minimum test:** 12 weeks **and** ≥50 closed trades.

### #10: Supply & Demand Zones with Stats, USDJPY H1, TP/SL mode
- **Strategy:** supply/demand zones (a base followed by a strong breakaway candle). It enters at market on the first touch of a fresh zone.
- **Starting settings:**
  - `enableTrading=true`, `tradeMode=MODE_TPSL`, `tpslType=TPSL_ZONE_BASED`
  - **`tpRR=1.5`**. The default of 1.0 gives a real reward:risk below 1 once the buffer and spread are counted.
  - `slBufferPts=30`, **`magicNumber=889001`**
  - `initialLot` sized for ≤0.5% from the zone height
- **Demo risk:** ≤0.5%.
- **Rationale:**
  - A second zone implementation, which shows whether the zone family has any edge independent of SMLS.
  - Zone detection itself is closed-bar with no look-ahead.
- **Risks / red flags:**
  - **`MODE_GRID` is a stop-less ×1.5 martingale. Never use it.**
  - No position cap or duplicate-zone check, so clustered zones can stack trades.
  - Blind intrabar entry, so results are sensitive to the tick model.
  - No spread, session or drawdown guard.
- **Specific checks:** never more than 2 open positions under this magic. Stop the test if 3+ positions stack.
- **Minimum test:** 12 weeks **and** ≥40 closed trades.

### 4.11 Common pass / fail criteria

**Immediate FAIL: stop the EA if any of these happens:**
- Any position under the magic without an SL, or any grid/recovery order.
- The EA modifies or closes a position with another magic or another symbol.
- Account drawdown attributable to the candidate exceeds **8%**, or **2×** the max drawdown in its Phase 0 backtest, whichever is lower.
- A single realized loss exceeds **2×** the planned risk, through slippage, a gap or a missing SL.
- Order errors (invalid stops, rejected, no money) recur for more than 3 days without explanation.

**PASS at the end of the minimum window: all of these must hold:**
- Minimum trade count and duration reached.
- Net profit factor **≥ 1.15** after spread, commission and swap. Net expectancy > 0.
- Max equity drawdown **≤ 6%** at 0.5% risk.
- Average realized loss **≤ 1.2×** planned risk.
- **Forward vs Tester replay:** re-run the Strategy Tester over the same demo period. Trade count within ±25%, and ≥80% of the Tester's trades also appear in the demo history.

**Otherwise INCONCLUSIVE:** extend the test to 6 months. If fewer than 30 trades occur in 6 months, mark the candidate "insufficient sample" and do not promote it.

Note: 40-50 trades is the minimum for a rough read, not statistical proof. Treat a pass as "eligible for a longer demo", not "ready for live".

---

## 5. Excluded or never-to-test configurations

- **Mtraders Structure Zones EA (SMC): excluded from the top 10.**
  - Its only-one-position check is `PositionsTotal()==0` across the **whole account** (L352/L360), and the magic number is never used for filtering, contrary to the manual. It cannot share an account with anything.
  - SL/TP prices are not normalized, order results are ignored, and a zone is marked "traded" before the order is sent, so rejected orders fail silently.
  - Old and invisible zones re-arm after every reinitialization.
  - Auto-trading is off by default.
  - If you still want to see it, run it **alone** on a dedicated demo account (EURUSD H1, lot 0.01, `InpSLBufferPoints=100`, `InpRRRatio=2.0`) after the top 10 finish, and watch the Journal for rejections.
- **Any GRID or RECOVERY mode** of MarketCore, PineTunnel, TPO or Supply & Demand: no stop loss and multiplying lots. Exclude it from every phase.
- **PineTunnel Supertrend mode** (lag bug) and **MarketCore `SIG_OB_BOUNCE`** (mode bug).

---

## 6. Phased deployment order

**Phase 0: preparation and Strategy Tester gate (1-2 weeks, before any demo)**
1. Recompile every EA from `.mq5` in MetaEditor. Do not use the supplied `.ex5` files.
2. Record broker specs for EURUSD, GBPUSD, USDJPY and XAUUSD: digits, contract size, minimum lot / step, stops level, typical and rollover spreads.
3. For each of the 10 configurations, run a Strategy Tester backtest: "Every tick based on real ticks", real commission, **2022-01-01 → 2025-12-31 in-sample, 2026-01-01 → 2026-11-30 out-of-sample**.
   - **Gate:** out-of-sample PF ≥ 1.1 and max drawdown ≤ 10%, with no SL-less orders in the trade list.
   - A configuration that fails drops out, and the next one moves up. Keep the reports, because criterion "Forward vs Tester replay" needs them.
4. Delete the `*_MM_*` global variables. Set the unique magics.

**Phase 1: weeks 1-12+ on demo account A.** Candidates **#1, #2, #3**: the highest-scored, with correct %-risk or the fewest parameters.

**Phase 2: starts once Phase 1 has run 4 weeks with clean execution, on demo account B.** Candidates **#4, #5, #6, #7**.
- "Clean execution" means: no SL-less orders, no unexplained errors, no magic conflicts, Tester replay matching.
- Profitability is **not** the gate: 4 weeks is too short to judge it.

**Phase 3: starts once Phase 2 has run 4 weeks with clean execution, on demo account C.** Candidates **#8, #9, #10**.

**Phase 4 (optional):** Structure Zones alone on its own demo account; the VPAnatomies trailing-on variant.

**Why separate accounts per phase:** the three drawdown guards read account-wide equity. Structure Zones reacts to any open position. Separate accounts also make per-phase drawdown readable.

**Running MT5:** one MT5 terminal is logged into one account at a time. To run three phases at once, use three terminal installs (portable mode) or a VPS.

**Final review:** each candidate's minimum window ends between weeks 12 and 16 of its own start. Candidates that pass go to an extended 3-6 month demo at the same risk before anyone considers live trading.

---

## 7. Monitoring checklist

**Daily (5 minutes)**
- [ ] Each chart shows the EA running (smiley/AutoTrading icon), on the right symbol and timeframe, with the right magic.
- [ ] MarketCore / PineTunnel / TPO badges read **TP/SL** only; GRID/RECO OFF. Re-check after any terminal restart or reconnect.
- [ ] Every open position has an SL. No position count above the expected maximum (1 per EA; 2 for Supply & Demand).
- [ ] Journal and Experts tabs: no repeated errors (invalid stops, invalid volume, off quotes, trade disabled, not enough money).
- [ ] Account equity drawdown is below the phase fail thresholds.

**Weekly**
- [ ] Export the history and split it by magic: trades, win rate, PF, average win / average loss, max drawdown, average loss vs planned risk.
- [ ] Recompute fixed lots from current ATR for #1, #4, #5, #7, #8, #9 and #10.
- [ ] Spread check: entries during rollover or news spikes. Note especially for EAs with no spread filter (#1, #4, #9, #10).
- [ ] Compare a sample of 3-5 trades per EA against the chart logic: right level, right bar, closed-bar confirmation.
- [ ] Note broker or market events: holidays, news shocks, server changes.

**At phase gates and end of window**
- [ ] Re-run the Strategy Tester over the demo period and compare trade lists (criterion "Forward vs Tester replay").
- [ ] Apply the pass/fail criteria in 4.11 and record the verdict with evidence.
- [ ] Correlation check: if candidates on the same symbol (e.g. the three gold ones) win and lose on the same days, count them as one bet, not three.

---

## 8. Evidence gaps (what would change this ranking)

- **No backtests or forward results exist** for any EA. Phase 0 must supply them, and the ranking should be redone with that data.
- **Symbol choices are mostly inference.** Only TitpaudTrendArcs (XAUUSD M15-H1), SMLS (XAUUSD/FX), VPAnatomies (EURUSD, XAUUSD) and Structure Zones (XAUUSD) name a symbol. GBPUSD and USDJPY were chosen for diversification and because 5-digit/3-digit point scales match the defaults.
- **The `.ex5` files are unverified.** Results from the supplied binaries may not match the reviewed source.
- **Typical ATR, SL and pip figures** used for lot examples are estimates. Use live values.
- **Broker specifics are unknown:** gold digits, commission, stops levels, account type. These affect several presets (spread limits ×10 on 3-digit gold).
- **No news or session behavior is defined** in any EA. Performance around high-impact news is untested.

---

## Appendix: per-EA reports
`per_ea_reports/` contains one detailed review per EA: full input tables with defaults, risk-management logic with line references, execution-realism notes, bugs, manual-vs-code discrepancies and alternative configurations:
MarketCore_EA · PineTunnel_EA · TPO_EA · SupplyDemand_Zones_EA · StructureZones_EA · MonteCarloForecast_EA · SMLS_MultiTF_EA · SwingClock_EA · TitpaudTrendArcs_EA · VPAnatomies_EA
