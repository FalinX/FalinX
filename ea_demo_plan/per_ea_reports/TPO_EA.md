# TPO_EA review (MTRADERS)

Source: `ea_pkg/EAs/TPO_EA.mq5` (1700 lines, read in full). Manual: `ea_pkg/Manuals/TPO_EA__MTRADERS_TPO_EA_Manual_TH.pdf` (3 pages, text only; extract in `manual_txt/` is complete, the PDF has no embedded images).

---

## 1. Identity

| Item | Value |
|---|---|
| Name | TPO_EA, "MTRADERS - Time Price Opportunity (TPO / Market Profile) EA" (L2-4) |
| #property version | "1.00" (L8); `#property link "https://www.mql5.com"` (L7) |
| Strategy type | Market Profile / value-area levels from the **previous D1 session**. The three selectable modes are: VA **breakout**, VA **mean-reversion** (failed auction), and a developing-POC **pullback/trend**. |
| Default mode | `TPO_STRAT_VA_BREAKOUT` (L170) |

**How the profile is built** (`BuildTPOSessions`, L484-596). It copies the last `InpSessions` D1 bars (L492). For each one it copies the M30 sub-bars of that day (L523). The row height defaults to ATR(chart TF, 14) / 24 (L499-505). If more than 300 rows result, it rescales to range/200 (L537-542). Each M30 bar adds one "letter" to every row its high-low range touches (L554-572). The POC is the row with the most letters, with ties broken by nearness to the session midpoint (L417-434). The value area (VA) grows out from the POC two rows at a time until 70% of TPOs are inside (L436-482). Session index 0 is the current, still-developing day. Index 1 is the previous, completed day (L760, L1294).

**Live entry logic** (`ExecuteLiveTrading`, L1287-1336). It runs once per new chart bar and uses only closed bars 1 and 2 (L1207-1210, L1288-1290):
- **VA Breakout** (L1301-1305): BUY when `close[2] <= prevVAH && close[1] > prevVAH`. SELL when `close[2] >= prevVAL && close[1] < prevVAL`. There is **no POC-trend filter**, even though the enum label says "Value Area Breakout + POC Trend" (L145).
- **VA Reversion** (L1306-1310): BUY when `low[1] < prevVAL && close[1] > prevVAL` (a failed breakdown). SELL when `high[1] > prevVAH && close[1] < prevVAH`. The TP is an ATR multiple, not the POC, despite the label "Mean Reversion to POC" (L146).
- **POC Magnet** (L1311-1315): BUY when `devPOC >= prevPOC` and close crosses above devPOC. SELL is the mirror. devPOC comes from session 0, the developing day, so the level moves during the day.
- SL = `InpSlAtrMult`×ATR and TP = `InpTpAtrMult`×ATR. ATR is ATR(14) of the chart TF on closed bar 1 (L1206, L1320-1321).

The RSI/Stoch/CCI/MACD "Momentum Gauge" (L896-909) and the EMA-based "MTF Radar" (L379-407, L1081-1090) are **display only**. Nothing in the entry logic reads them.

---

## 2. Inputs (defaults), grouped

**1. TPO / Market Profile (L158-166)**
- InpSessions = 4 (clamped to 1..12, L489)
- InpSessionTF = PERIOD_D1
- InpTpoBarTF = PERIOD_M30. Only the first 52 sub-bars are counted (L554). That is fine for D1/M30 but truncates the profile for finer sub-TFs such as M15 (only the first 13 h would count).
- InpAutoRowSize = true. The row size is ATR(**chart TF**)/24, so POC/VA depend on the chart timeframe (L501-503).
- InpRowPts = 150
- InpValueAreaPct = 70.0
- InpExtendPOC = true
- InpShowTpoLetters = true

**2. Strategy & on-chart backtest (L169-172)**
- InpStrategyMode = VA_BREAKOUT
- InpLookbackBars = 300 (used only by the on-chart "backtest")
- InpInitCapital = 10000 (used only by the on-chart "backtest")

**3. Risk & execution (L175-188)**
- InpQtyType = TPO_QTY_FIXED. **Risky default:** a fixed 0.10 lot ignores account size and SL distance.
- InpQtyValue = 0.10. This one value is the lot, the risk %, or the risk USD, depending on InpQtyType.
- InpSlAtrMult = 2.0, InpTpAtrMult = 3.5, InpAtrPeriod = 14
- InpUseTrailing = true, InpTrailAtrMult = 1.5
- InpMaxPyramid = 1
- InpCommPerLot = 7.0 (used only by the on-chart "backtest")
- InpMaxSpreadPts = 60. This is in points, so it depends on the symbol. On a 3-digit XAUUSD feed a typical spread is far above 60 and the EA would never trade. On 5-digit FX, 60 = 6 pips, which is loose.
- InpSlippagePts = 15
- InpMaxDDGuardPct = 15.0
- InpMagic = 202606. This is unique within the package (PineTunnel uses 202605).

**3B. Money-management systems (L191-202)**
- InpEnableTPSL = true
- InpEnableGrid = false
- InpEnableRecovery = false
- InpGridStepPts = 250, InpGridLotMult = 1.4, InpMaxGridOrders = 5, InpGridBasketTP = 15.0 ($)
- InpRecLotMult = 1.6, InpMaxRecOrders = 5, InpRecBasketTP = 20.0 ($), InpRecTargetDD = 300 (points)
- The Grid and Recovery parameters are dangerous whenever those systems are switched on (see section 3).

**4. Visual (L205-208)**
- InpShowMtraders = true
- InpShowMMBar = true. **Unused**: the button bar is always created (L1633) and this input is referenced nowhere.
- InpApplyTVTheme = true. It changes the chart colours and does not restore them (L1612-1623).

---

## 3. Risk & money management

### Lot sizing (`CalcLotSize`, L312-337)
- **FIXED (default):** `InpQtyValue` = 0.10 lot, floored to the volume step and clamped to min/max (L334-336).
- **EQUITY_PCT:** `riskMoney = equity × pct/100`, then `lot = riskMoney / ((slDist/tickSize) × tickValue)` (L321-325). This is a **correct %-risk formula**: it uses the real SL distance (2×ATR), tick value and tick size, and floors to the step. Despite the label "% of Equity", it is **risk-% per trade**. Caveats:
  - If the computed lot is below `SYMBOL_VOLUME_MIN`, it is **raised** to the minimum (L335), so the real risk can exceed the setting on small accounts or high-ATR symbols.
  - The result is rounded with `NormalizeDouble(lot,2)` (L336). That is fine for 0.01 steps but wrong for steps below 0.01.
- **RISK_USD:** same formula with a fixed $ amount (L327-333).
- Grid/Recovery add-ons use `NormLot(lastLot × mult)` (L1118-1128, L1246-1256).

### Hard SL at entry?
- **Yes, but only in pure TP/SL mode.** `useStops = g_enableTPSL && !g_enableGrid && !g_enableRec` (L1323). SL = ±2×ATR and TP = ±3.5×ATR are sent with the market order (L1327-1335).
- **If Grid or Recovery is ON, the first trade is sent with SL = 0 and TP = 0** (L1327-1328, L1333-1334), and every add-on is also sent with 0/0 (L1246, L1248, L1254, L1256). **Nothing then caps the loss.** The only "guard" stops *new* orders (see below) and never closes positions.

### Trailing / break-even / partial close
- Trailing stop (L1261-1285) runs only in pure TP/SL mode. Once profit exceeds 1.5×ATR, the SL moves to price ∓ 1.5×ATR. It is modified on every tick when the new SL beats the old one by at least 1 point, which can mean many modify requests.
- There is no separate break-even and no partial close.

### Grid / martingale / averaging-down / recovery / hedging (**CRITICAL: YES, present; off by default**)
- **GRID (averaging down + martingale):** when the position is losing by at least `InpGridStepPts` beyond the worst entry (L1244-1248), it adds an order of `lastLot × 1.4` with no SL, up to 5 total positions (L1242). The whole basket closes only when floating profit ≥ $15 (L1233-1236).
  - Example from 0.10: 0.10 → 0.14 → 0.19 → 0.26 → 0.36 = **1.05 lots** with no stop.
- **RECOVERY (martingale):** after 300 points adverse it adds `lastLot × 1.6` with no SL, up to 5 positions (L1250-1257). The basket TP is $20.
  - Example from 0.10: 0.10 → 0.16 → 0.25 → 0.40 → 0.64 = **1.55 lots**.
  - The Recovery buy branch does not check `sellCnt == 0` (L1253), so it can add to one side of a hedged book.
- **Netting accounts make Grid/Recovery unbounded** (verified from the code path):
  - On netting, all fills merge into one position, so `posCount` stays 1.
  - The basket close needs `posCount > 1` (L1233), so it **never fires**.
  - The add-on gate `posCount < InpMaxGridOrders` (L1242) is **always true**.
  - `lastLot` becomes the whole net volume (L1226), so each add is 1.4× (or 1.6×) the **entire** position.
  - Result: unlimited exponential pyramiding against the trend.
- **Hidden-state trap:** the Grid/TPSL/Recovery toggles are saved in terminal GlobalVariables `PT_MM_<magic>_<symbol>_*` (L1140-1146). They are reloaded on any (re)initialisation that is not a parameter change and not the tester (L1148-1169).
  - If anyone ever clicked GRID, RECO or "ALL" on the always-visible button bar (L1511-1597), those modes **stay ON after a terminal or chart restart even though the inputs say false**.
  - One click on "ALL" turns all three on (L1569-1576).
  - `InpShowMMBar` cannot hide the bar (unused).

### Position limits
- `InpMaxPyramid = 1` blocks new *signal* entries while any position with this magic and symbol is open (L1292).
- Grid and Recovery adds bypass that limit (they run earlier, L1240-1258).
- There is no per-direction limit beyond that.

### Drawdown guard (L1195-1202)
- `(balance − equity)/balance ≥ 15%` makes the function return. That blocks new entries, grid adds **and trailing updates**.
- It is computed account-wide, so other EAs' floating losses count too.
- It is floating-only (no peak-equity, no daily limit), it **does not close anything**, and it resets as soon as equity recovers.
- There is no daily-loss limit.

### Spread / slippage / time
- Spread filter: `SYMBOL_SPREAD > InpMaxSpreadPts` returns early (L1192-1193). That also skips trailing and basket management on that tick.
- Deviation is 15 points (L1610).
- There is **no session, news or Friday-close filter** anywhere in the file.

### Magic & symbol filtering
- Every position and deal loop filters by `InpMagic` and `_Symbol` (L917, L930, L1135, L1219, L1267). Running alongside the other package EAs is safe, as long as their magic numbers differ; the defaults do (202606 is unique).
- Exceptions:
  - The DD guard is account-wide.
  - The GlobalVariable prefix `PT_MM_` is shared with PineTunnel_EA. The keys still differ because the magic numbers differ (202605 vs 202606), but **two TPO_EA instances with the same magic and symbol on different timeframes would share toggles and positions**.

---

## 4. Execution realism

- **Closed bars for signals:** yes. The signal uses `iClose(…,1)`, `iClose(…,2)` and `iLow/iHigh(…,1)` and fires once per new bar (L1207-1210, L1288-1290).
  - Breakout and Reversion compare against the **completed** previous session (index 1, L1294-1297), so there is no repaint.
  - POC Magnet uses the developing POC (index 0, L1298). That POC is built from M30 bars including the forming one (L523), so the level repaints during the day. It is not look-ahead in live trading.
  - The rebuild is throttled to every 5 s and runs *after* trading on the same tick (L1666-1676). Because bar 1 always belongs to the session that `g_sessions` was built for, this is consistent, not a look-ahead.
- **On-chart "Backtest" panel is look-ahead and misleading** (`RunHistoricalBacktest`, L748-857):
  - It applies **today's** prior-session VAH/VAL/POC (and the current developing POC) to all of the last 300 chart bars (L760-764, L816-827). Those levels did not exist for most of those bars.
  - It has no spread model.
  - CAGR is extrapolated from a short window (L846-848).
  - The Sharpe ratio is per-trade P&L × √252 (L854).
  - Win rate, PF, Net %, Max DD and Sharpe shown on the HUD (L1035-1053) **must be ignored**.
- **Tick dependence:** entries are new-bar based, so "Open prices only" approximates them. Trailing, grid/recovery adds and basket TP are evaluated every tick (L1232-1285). Use "Every tick based on real ticks" in the Strategy Tester.
- **Order handling:**
  - CTrade's `Buy/Sell/PositionModify/PositionClose` return values are **never checked**, and there is no retcode logging or retry (L1246-1256, L1276, L1281, L1329, L1335, L1136).
  - The bar is marked processed before the order (L1290), so a rejected entry is lost for that bar.
  - There is no stops-level or freeze-level check, though 2×ATR stops are normally far outside the stops level.
  - There is no `SetTypeFillingBySymbol` call, so CTrade's default FOK filling is used. A broker that does not accept FOK would reject orders. This depends on the broker; verify on demo.
- **Netting vs hedging:** the TP/SL mode works on both. Grid/Recovery assumes a **hedging** account and breaks badly on netting (section 3).
- **Weekend/Sunday D1 bars:** some brokers print a short Sunday D1 bar, which would become "previous session" on Monday. This is my **inference**; the code does no filtering for it.
- **Performance:** every 5 s it rebuilds the profiles, reruns the 300-bar backtest, does `HistorySelect(0, now)` over all deals, and copies rates for M1…D1 for the radar (L924-942, L1081-1090). This slows the Strategy Tester. `InpShowMtraders=false` skips the dashboard and radar (L863-867), but the profile and backtest are still recomputed.

---

## 5. Bugs / red flags (verified in code)

1. **Grid/Recovery remove SL/TP from the initial trade** and add martingale positions without any stop (L1323, L1246-1256). The DD guard does not close anything (L1197-1201).
2. **Grid/Recovery on a netting account give unbounded exponential adds, and the basket TP never fires** (L1226, L1233, L1242, L1250).
3. **Persisted toggle state overrides the inputs** (L1148-1169), combined with an always-on button bar whose hide input `InpShowMMBar` is unused (L207; it never appears after its declaration). One click on "ALL" enables martingale (L1569-1576).
4. **On-chart backtest uses current levels for all historical bars** (L760-764). Its stats are look-ahead and not evidence of edge.
5. **Strategy labels overstate the logic:** there is no "POC Trend" condition in Breakout (L1301-1305), and Reversion targets ATR, not the POC (L1306-1310, L1320-1321).
6. **No trade-result checks** (all CTrade calls). `m_lastSignalText` is set even if the order fails (L1318).
7. **DD guard is account-wide and floating-only.** It also freezes trailing-stop updates while active (early return at L1200 precedes L1261).
8. The spread limit is in raw points with a single default (L185, L1193), so it is symbol-digit dependent.
9. `CalcLotSize` raises sub-minimum lots to `VOLUME_MIN` (L335), so %-risk can be exceeded silently.
10. The row size depends on the chart-TF ATR (L501-503), and the rescaled `rowStep` leaks into later sessions in the loop (L539). The same EA therefore draws different POC/VA on different chart TFs.
11. Dead code: `OnChartEvent` looks for the prefix `"PT_MM_BTN_"` (L1689), but the buttons are named `"PT_BTN_*"` (L1536). The clicks still work, via state polling (L1586-1597, called on timer and tick).

---

## 6. Manual vs code

**What the manual claims:**
- A TradingView-style TPO profile.
- Three strategies:
  - Breakout: "Buy when price closes above previous session VAH; Sell below VAL".
  - Reversion: "Buy when price tests below VAL and returns into VA; Sell when it spikes above VAH and turns down".
  - POC Shift: "trade in the direction of the developing POC shift vs the previous session when price pulls back to POC".
- Three money-management systems (TP/SL, GRID, RECOVERY) that can be toggled live from the top-right bar, "on live charts and in Strategy Tester Visual Mode".
- A 3-tier HUD.
- An input table whose defaults all match the code.

**Recommendations in the manual:**
- **None.** There is no recommended symbol, timeframe, risk % or account type, and no backtest or forward results.
- Installation only: copy the .ex5 to MQL5\Experts and enable Algo Trading.

**Where the manual is unsupported, contradicted or incomplete:**
- The "POC Trend" in the Breakout name is not implemented (L1301-1305).
- "Mean Reversion to POC": the exit is an ATR TP, not the POC (L1320-1321).
- It does **not** warn that enabling GRID or RECOVERY sends trades **without SL/TP** (L1323), nor that the toggles persist across restarts via GlobalVariables (L1148-1169).
- It does not say that the on-chart "Backtest" statistics are computed with current levels (look-ahead).
- It describes InpQtyType "% Equity" as a lot method. In the code it is a proper risk-% using the SL distance, which is better than described.
- `InpShowMMBar` is documented as showing or hiding the button bar, but it has no effect (unused).
- Inputs missing from the manual table: InpAtrPeriod, InpMaxPyramid, InpCommPerLot, InpSlippagePts, InpMagic.

---

## 7. Demo-test recommendation

The EA itself is **symbol-agnostic** (no symbol logic). The candidates below are my **inference** from the strategy type: prior-day D1 value area, signals on intraday closed bars, ATR stops. These suit liquid symbols with clean daily sessions, on H1 or M30 charts. Both configs keep **TP/SL mode only**.

Before attaching on demo:
- Delete any GlobalVariables `PT_MM_202606_<symbol>_*` (F3 window).
- Confirm the HUD badge reads "TP/SL" only.
- Never click GRID, RECO or ALL.

**Config A: EURUSD, H1, VA Breakout**
- InpSessions=4, InpSessionTF=D1, InpTpoBarTF=M30, InpAutoRowSize=true, InpValueAreaPct=70
- InpStrategyMode=TPO_STRAT_VA_BREAKOUT
- InpQtyType=TPO_QTY_EQUITY_PCT, InpQtyValue=0.5 (0.5% risk per trade)
- InpSlAtrMult=2.0, InpTpAtrMult=3.5, InpAtrPeriod=14, InpUseTrailing=true, InpTrailAtrMult=1.5
- InpMaxPyramid=1, InpMaxSpreadPts=20 (2.0 pips on 5-digit), InpSlippagePts=10, InpMaxDDGuardPct=10, InpMagic=202606
- InpEnableTPSL=true, InpEnableGrid=false, InpEnableRecovery=false
- InpShowMtraders=false (lighter in the tester), InpApplyTVTheme=false
- Suggested demo risk: 0.5% per trade.

**Config B: XAUUSD, H1, VA Mean Reversion**
- Same as A, except InpStrategyMode=TPO_STRAT_VA_REVERSION.
- InpMaxSpreadPts must match the broker's digits. Check the live spread in points first: about 50 for a 2-digit gold quote, about 500 for a 3-digit quote.
- InpQtyValue=0.25 (0.25% risk). Gold's ATR is large, so check that the computed lot is not being clamped up to the minimum volume.
- Suggested demo risk: 0.25% per trade.

For Strategy Tester runs, use "Every tick based on real ticks", because trailing is tick-based.

**Scores**
- **Robustness: 2/5.** The core rule is simple, uses closed bars and does not repaint (Breakout/Reversion). However, the edge is unproven: no evidence exists beyond a look-ahead HUD "backtest". There are no session or news filters, the profile depends on the chart TF, and trade results are never checked.
- **Risk control: 3/5 in pure TP/SL mode, 1/5 if Grid or Recovery is ever on.** TP/SL mode has an ATR SL and TP at entry, correct %-risk sizing, a spread filter and a one-position cap. It is undermined by persistent hidden toggles that can silently switch on stop-less martingale, and by a DD guard that never closes positions.
- **Demo-test? Yes, as a mid-priority candidate**, strictly in TP/SL-only mode with %-risk sizing and a checklist that the GRID/RECO toggles are off.

---

## 8. Evidence gaps

- The manual has **no backtest, forward-test or performance data**, and no recommended symbols, timeframes or settings.
- The only statistics shown by the EA itself come from a look-ahead on-chart simulation (L748-857) and have no evidentiary value.
- The `.ex5` (117,498 bytes, same timestamp as the .mq5) cannot be verified to match this source. Compile from source for testing.
- Broker-specific behaviour is unverified: filling mode, Sunday D1 bars, spread in points.
- Whether "Value Area Breakout" has any edge on any symbol is untested. Nothing in the package supports it.
