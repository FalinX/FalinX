# TitpaudTrendArcs_EA — static review

Source: `ea_pkg/EAs/TitpaudTrendArcs_EA.mq5` (2027 lines, read in full). Manual: `ea_pkg/Manuals/TitpaudTrendArcs_EA__MTRADERS_TitpaudTrendArcs_Manual_TH.pdf`. The manual is a 2-page scan, read visually.

## 1. Identity

- `#property version "1.00"`, copyright "MTRADERS / Titpaud Trend Arcs EA" (L6-8). Header says it is ported from the Pine Script v6 "Titpaud Trend Arcs" (L4).
- **Strategy type:** trend/structure. It fits least-squares parabolas ("arcs") through recent swing highs and lows. It trades **breakouts of arcs with a polarity flip** and **bounces off confirmed arcs**. It reverses its position on an opposite signal (stop-and-reverse).
- **Entry logic in plain words**
  - Swing pivots: a bar is a pivot high or low if it is the extreme within ±`g_lenP` bars, where `g_lenP = baseLen*layIn = 12` by default (L1186-1202, L1933). A pivot is confirmed only `g_lenP` bars later, so there is no look-ahead.
  - Arc creation: on each new pivot, fit y=a+bt+ct² through the last N pivots, with N between 3 and 5 (L274-326, L767-795, L1228-1243). A new pivot within 1.5×ATR50 of a running arc is absorbed into it, and the arc is refit and marked `conf=true` (L605-645).
  - **Breakout signal** (TRADE_BOTH/BREAKOUT, L1096-1130). On a closed bar, the close must be beyond the arc value by `(cvW+cvBrk)*ATR50 = 0.75×ATR50` (L1098-1099).
    - Close above a resistance arc gives BUY. Close below a support arc gives SELL.
    - The arc then flips role (L1128), or dies if it is accelerating or has reached `cvFlipMax` flips (L1120-1125).
  - **Bounce signal** (TRADE_BOTH/BOUNCE, L1131-1163). The bar must touch a *confirmed or turn* arc within `cvW*ATR50` and close on the correct side (L1134, L1144-1160). Each arc can fire this at most once every `g_lenP` bars (L1144).
  - Signals are evaluated once per new bar on bar 1, the last closed bar (L1985-2018). Execution is a market order on the first tick of the next bar (L1816-1861).

## 2. Inputs (defaults)

**Trading and risk (L58-69)**

| Input | Default | Note |
|---|---|---|
| InpTradeMode | TRADE_BOTH | also BREAKOUT, BOUNCE, SIGNALS_ONLY |
| InpLotSize | 0.01 | fixed lot |
| InpSLTPMode | SLTP_ATR | ATR(50) based |
| InpSL_ATR / InpTP_ATR | 2.0 / 4.0 | RR 1:2 |
| InpStopLossPts / InpTakeProfitPts | 400 / 800 | used only in POINTS mode. **Setting 0 removes the SL** (L1842, L1856) |
| InpUseTrailing | true | **RISKY**: fixed-points trail, see §3 |
| InpTrailStartPts / InpTrailStepPts | 300 / 100 | points, not ATR |
| InpMagicNumber | 888999 | **RISKY: the same magic as SwingClock_EA (L69) and "Supply & Demand Zones with Stats" (L49) in this package** |

**Display (L72-84):** InpHistoryBars=1200, showH/showL/showFlip/showZ=true, showDup=false, showUnc/showTurn/showTLb/showDots/showBorn=true, bornSz=SMALL, showSigArrows=true.

**Pivots (L87-89):** srcIn=WICKS, baseLen=12, layIn=x1.

**Arc engine (L92-116):** cvMin=3, cvMax=5, oneArc=true, cvAbs=1.5, cvPts=8, cvAgree=2.0, cvW=0.25, cvProj=4.0, cvClip=30, cvFar=5, cvFarK=2, flatKeep=true, cvFlatS=1.0, toward=true, keepNear=true, nearAh=1.0, limFar=true, renew=true, cvBrk=0.5, cvAcc=HIDDEN, cvAccMin=0.5, cvMaxA=8, cvFlipMax=4, cvFlat=0.5, cvKeep=4.

**Colours and dashboard (L119-127):** cosmetic only.

Roughly 30 strategy-shaping parameters, which gives a large surface for overfitting.

## 3. Risk & money management

- **Lot sizing:** fixed `InpLotSize` passed straight to `trade.Buy/Sell` (L1844, L1858).
  - No %-risk.
  - No normalisation to SYMBOL_VOLUME_MIN/MAX/STEP. Grep finds no `SYMBOL_VOLUME` anywhere.
  - Money risk per trade therefore varies with volatility, because the SL is 2×ATR50 while the lot stays the same.
- **Hard SL at entry:** yes with defaults.
  - `sl = ask - 2*ATR50` for buys and `bid + 2*ATR50` for sells (L1830, L1842, L1856), normalised to digits.
  - TP is 4×ATR50.
  - If the user sets SL_ATR or StopLossPts to 0, the order goes out with **no SL** (L1842/L1856 ternary). There is no fallback, unlike the dashboard simulator at L995-996.
  - If ATR is invalid, it falls back to 100×_Point (L2012).
- **Trailing stop** (L1770-1811, runs **every tick** at L1982):
  - Once profit ≥ 300 points, SL = price − 300 points. It moves again whenever it can improve by more than 100 points.
  - On activation this puts the SL roughly at break-even. After that it trails 300 points behind price.
  - Both values are **fixed points and do not scale with ATR**, while SL and TP do. Inference: on XAUUSD (point 0.01, so 300 points = $3), and worse on 3-digit gold feeds where 300 points = $0.30, the trail engages and chokes trades long before a 4×ATR TP. That defeats the "RR 1:2" the manual claims.
  - No stops-level or freeze-level check.
  - `PositionModify` result is not checked.
- **No break-even or partial close** beyond the trailing above.
- **Grid / martingale / lot multiplier / averaging down / recovery / hedging / adding to losers: NO.** At most one position per symbol and magic:
  - `GetOpenPos` returns the first match (L1570-1588).
  - A new trade opens only if `!hasPos` (L1840, L1854).
  - An opposite signal closes the existing position first (L1835-1839, L1849-1853). This is stop-and-reverse, not hedging.
- **Max positions:** 1 per symbol+magic. There is no per-account cap.
- **Daily loss / equity / drawdown guards:** none.
- **Max spread filter:** none. `SYMBOL_SPREAD` is shown on the dashboard only (L1671).
- **Slippage / deviation:** not set, so CTrade's default deviation applies. Filling mode is not set either; grep finds no `SetTypeFilling`. Orders may be rejected on brokers that require IOC or RETURN.
- **Session, news and Friday-close filters:** none.
- **Magic and symbol filtering:** positions, trailing and history stats all filter on `_Symbol` and `InpMagicNumber` (L1538-1539, L1577-1578, L1783-1784).
  - **Not safe as shipped alongside SwingClock_EA or the S&D EA on the same symbol.** All three default to 888999.
  - In that case this EA would trail the other EA's positions, and would close them on an opposite signal.
  - **Change the magic before demo testing.**

## 4. Execution realism

- **Closed bars only for signals.**
  - History is built from `CopyRates(...,1,InpHistoryBars)`, which starts at shift 1 (L1891).
  - Live bars are appended from shift 1 on a new bar (L1985-2012).
  - Bar 0 is never used for signals, so there is no repaint of the trade decision.
- **No look-ahead.**
  - Pivots at `b-g_lenP` use only bars up to `b` (L1186-1202).
  - Arc fits use only confirmed pivots.
  - Breakout and bounce checks use bar b's own close, high and low.
- **New-bar logic:** signals are computed once per bar. Trailing (L1982) and the dashboard (L1983, which does a full `HistorySelect(0,now)` every tick at L1531) run on every tick.
  - Strategy Tester: entries would match in "Open prices only", but SL, TP and trailing exits need "Every tick based on real ticks" to be realistic.
  - Expect a large difference between modelling modes because of the tick-level trailing.
  - The full dashboard redraw on every tick makes visual tests slow.
- **Retcode and error checks:** none on `trade.Buy`, `trade.Sell`, `PositionClose` or `PositionModify` (L1798, L1807, L1837, L1844, L1851, L1858).
  - If `PositionClose` fails during a reversal, the code still sets `hasPos=false` and opens the opposite trade (L1837-1838).
  - On a hedging account that leaves two opposite positions. On a netting account the new order partially offsets the existing one.
- **Stops and freeze levels:** never checked. Prices are normalised with `digits`, not tick size (L1842-1857), which may be invalid on symbols where tick size is larger than point.
- **Netting vs hedging:** the logic is written for a single position. Both account types work with the caveat above.
- **History-window dependence:** arc state at start-up depends on `InpHistoryBars`, because the engine replays 1200 bars (L1920-1923). Different start dates or history depths produce different arcs and therefore different trades.
- **Minor:** if history is not ready at `OnInit` and the first tick arrives on a new bar, `BuildInitialHistory` (L1977-1980) already includes that closed bar. The new-bar branch then appends it again (L1998-2012), so one bar is duplicated. This is an edge case.

## 5. Bugs / red flags (verified)

1. **Conflicting signals on one bar resolve to BUY.** The arc loop can set both `outBuySignal` and `outSellSignal` (L1108/1114, L1151/1157), and `OnTick` checks buy first (L2020-2023).
   - The dashboard simulator also de-duplicates by bar (L990), so it records whichever signal came *first*. That can be a SELL while the EA actually BUYS.
2. **Breakouts of hidden or unconfirmed arcs trade.**
   - The breakout path (L1096-1118) has no `acc` or `conf` gate. Accelerating arcs, which are hidden by default (`cvAcc=ACC_HIDDEN`, L457), and fresh unconfirmed 3-pivot fits still fire trades.
   - The user sees no arc on the chart, but a trade opens.
3. **Fixed-point trailing vs ATR SL/TP mismatch** (L1794-1807 vs L1830-1831), as described in §3.
4. **Default magic 888999 collides with two other EAs in the package** (SwingClock_EA.mq5 L69, Supply & Demand Zones with Stats.mq5 L49).
5. **No lot normalisation** (L1844/L1858). SL can be 0 if the user sets 0 (L1842/1856).
6. **No retcode checks.** Unchecked close during reversal (L1837).
7. **The dashboard "historical backtest" is not representative.**
   - Entry is at the signal bar's close, with no spread (L1003).
   - Overlapping signals are all counted; there is no one-position rule and no stop-and-reverse (L937-982, L987-1030).
   - Trailing is ignored.
   - SL is checked before TP within a bar, which is conservative (L949-962).
   - Win rate and PF are in points only.
8. **Unbounded growth.** `g_time`/`g_open`/... and `g_signals` grow every bar (L1999-2005, L998), and `UpdatePendingSignals` loops over all signals each bar (L942). Fine for months, but it grows without limit. Performance only.
9. **Chart side-effects.** `OnInit` changes chart settings: grid off, candles, shift (L1946-1949). Cosmetic.

## 6. Manual (2-page scan, Thai)

**What the manual claims:**
- It is a port of Titpaud Trend Arcs (Pine v6), using least-squares parabola fitting through swing highs and lows ("Living Arcs").
- **Polarity Flip:** when price closes through a resistance arc, the arc changes colour and becomes support.
- **Merged Zones:** highlighted where two or more arcs coincide.
- The dashboard "simulates signals over the past 1,200 bars and computes Win Rate and cumulative profit".
- The inputs table matches the code defaults for every input listed, including Trail 300/100 described as "when profit reaches 300 points, SL moves with price every 100 points", and magic 888999.
- It says of the magic number that it "separates this EA's orders from manual or other EAs".
- **Recommendations (section 5):**
  - Gold (**XAUUSD M15-H1**): use the defaults (x1, SL 2.0 ATR, TP 4.0 ATR) "to catch both arc breakouts and pullbacks that test confirmed arcs".
  - Swing trading: layIn x2 or x4, with history bars increased to 2500.
  - Manual analysis: use SIGNALS_ONLY mode.
- **No risk-per-trade guidance, no account size, no backtest or forward results.**

**Claims not supported by, or contradicting, the code:**
- **RR 1:2:** true only at order placement. The fixed 300/100-point trail will usually close trades well before a 4×ATR TP on gold (inference from point size; see §3).
- **"Magic separates from other EAs":** contradicted within the same package, where two other EAs share 888999.
- **"Win Rate and cumulative profit" on the dashboard:** this is a simplified points simulation that does not model the EA's real position handling (§5.7). It must not be read as a backtest.
- **Trades are not shown as arcs:** the manual implies trades come from visible arcs, but hidden accelerating arcs also trigger breakouts (§5.2). This is not mentioned.

## 7. Demo-test recommendation

The EA is symbol-agnostic in code. The manual names only XAUUSD M15-H1.

**Candidate A (the manual's recommendation, with fixes):** XAUUSD H1.
- Defaults, except:
  - `InpMagicNumber=888101`, or any value that is unique on the account.
  - `InpUseTrailing=false`, so the ATR SL/TP structure the manual describes can be tested. Alternatively, set `InpTrailStartPts`/`InpTrailStepPts` to roughly 1×ATR50 / 0.5×ATR50 in points for the broker's digits. That is inference.
- `InpLotSize=0.01`, `InpTradeMode=TRADE_BOTH`, `InpSLTPMode=SLTP_ATR`, `InpSL_ATR=2.0`, `InpTP_ATR=4.0`, `InpHistoryBars=1200`.
- Demo risk: the money risk per trade equals 2×ATR50 in price × contract size × 0.01. Read ATR(50) on the chart first, and use a demo balance large enough to keep this at or below 0.5% per trade. The lot is fixed, so this is the only control available.

**Candidate B (swing variant from the manual tip; the symbol choice is my inference):** EURUSD H1.
- `layIn=LAY_X2`, `InpHistoryBars=2500`, `InpTradeMode=TRADE_BREAKOUT`. The breakout-only choice is inference: it removes the bounce path and simplifies the evaluation.
- `InpUseTrailing=true` with 300/100. On a 5-digit FX symbol that is 30/10 pips, which is roughly proportionate to an H1 ATR. Inference.
- `InpMagicNumber` unique, lot 0.01. Target ≤0.5% demo risk per trade.

**Scores:**
- **Robustness 2/5.** About 30 curve-fit parameters, state that depends on the history window, buy-biased conflict resolution, trades on unconfirmed and hidden arcs, and no published results.
- **Risk control 3/5.** There is always an ATR SL by default, one position, and no grid or martingale. But the lot is fixed, there is no spread, daily-loss or session guard, no retcode or stop-level checks, and the default magic collides with other EAs.
- **Demo-test? Yes, at medium priority,** but only with a unique magic and with the trailing either off or rescaled.

## 8. Evidence gaps

- The manual contains no backtest, forward-test or statistical results. The only "performance" is the on-chart simulation, which is not representative.
- The `.ex5` (108,318 bytes, same timestamp as the .mq5) cannot be verified to match the source. Recompile from the .mq5 before testing.
- Fidelity to the original Pine script cannot be checked; no Pine source is included.
- Real ATR, spread and stops-level values for the target broker are unknown, so the trailing/ATR mismatch is quantified only by inference.
