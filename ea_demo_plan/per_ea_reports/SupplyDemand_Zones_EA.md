# Supply & Demand Zones with Stats EA review (MTRADERS)

Source: `ea_pkg/EAs/Supply & Demand Zones with Stats.mq5` (791 lines, read in full). Manual: `ea_pkg/Manuals/Supply___Demand_Zones_with_Stats__Mtraders Supply & Demand EA Manual.pdf` (2 pages, text only; the extract is complete and the PDF has no embedded images).

---

## 1. Identity

| Item | Value |
|---|---|
| Name | Mtraders_SupplyDemand_EA (file header L2) |
| #property version | "1.12" (L8) |
| Description | "Supply & Demand Zones Indicator + Automated EA (TP/SL & Grid Modes)" (L10). L9 carries the copy-pasted license string "MTRADERS TPO TRADING VIEAW". The code comment says "Converted 1:1 from Pine Script" (L163). |
| Strategy type | **Zone / first-touch retest (fade into fresh supply/demand)**: base-and-leg-out zone detection, then a market order on the first touch of the proximal line. |

**Zone detection** (`CheckForNewZoneAtShift`, L289-377). On each new bar it is called with evalShift = 1 (L785), so it only looks at closed bars:
- **Leg-out candle** at shift `1 + depCandles` (default shift 2): body/range ≥ 0.55 (L176-185, L291-292).
- **Base candles** right before it: 1 to 5 bars with body/range ≤ 0.65 (L165-174, L298-305). The first base bar must not be an inside bar (L311).
- Leg-out range > zone height and ≥ 1.4 × the average base range (L327-331).
- **Departure candle(s)** (default 1, shift 1) must close and wick entirely beyond the base: low > baseHigh for demand, high < baseLow for supply (L333-352).
- Demand zone: proximal = baseHigh and distal = baseLow, with the leg-out closing above baseHigh (L359-364). Supply is the mirror (L366-372).
- Stats target = proximal ± 1 zone height, i.e. 1R (L363, L370).

**Entry** (`UpdateZonesAtShift(0, true)`). This is called on **every tick** (L779), not only at a new bar:
- An untested zone counts as touched when the current bar's low ≤ demand proximal, or its high ≥ supply proximal (L403).
- The first touch marks the zone tested and calls `TriggerZoneTrade` (L404-418): a market BUY at ask, or SELL at bid (L531, L545).
- Each zone trades at most once (`isTraded`, L509).
- A zone is removed when the bar's low/high trades through the distal, on the wick rather than the close ("failed", L422, L425-433) or reaches the 1R target after being tested ("worked", L423, L434-438).
- There is no confirmation candle, no trend filter and no zone-age limit; untested zones live until touched.

---

## 2. Inputs (defaults), grouped

**0. License & lookback (L29-33)**
- lookbackBars = 500, showLogo = true, logoFileName = "mtraders_logo.bmp", licenseText.

**1. Base rules (L35-38)**
- minBase = 1, maxBase = 5, baseThresh = 0.65.

**2. Departure rules (L40-43)**
- legOutThresh = 0.55, legOutMult = 1.4, depCandles = 1.

**3. Trading & mode (L45-50)**
- enableTrading = true
- tradeMode = MODE_TPSL
- initialLot = 0.01 (fixed)
- **magicNumber = 888999.** This is the **same default as SwingClock_EA (L69) and TitpaudTrendArcs_EA (L69)**. It must be changed before running these EAs together.
- maxSlippage = 10 (points)

**4. TP/SL mode (L52-57)**
- tpslType = TPSL_ZONE_BASED
- tpRR = 1.0. **Risky:** the real reward:risk is below 1 (see section 3).
- slBufferPts = 20. In points, so it is symbol-dependent; on 2-digit XAUUSD it is only $0.20.
- fixedTPPts = 300, fixedSLPts = 200. Points are symbol-dependent, and setting fixedSLPts = 0 means **no SL** (L528, L542).

**5. Grid mode (L59-65)**
- gridStepPts = 150
- gridLotMult = 1.5 (**martingale**)
- maxGridLevels = 5
- gridTakeProfit = 150
- **gridStopLoss = 0, which disables it**
- **closeGridDistal = false**
- **Risky defaults:** grid mode with these defaults has **no stop of any kind**.

**6-7. Visual / dashboard (L67-79)**
- showZones, showLines, showLabels, the colours, and showTable = true.

---

## 3. Risk & money management

### Lot sizing
- **Fixed lot only:** `NormalizeLot(initialLot)` (L514).
- `NormalizeLot` floors to the volume step and clamps to min/max volume (L464-473). The final `NormalizeDouble(…,2)` (L472) is wrong for symbols whose step is below 0.01.
- **There is no %-risk option.** The dollar risk per trade varies with zone height, which is unbounded: there is no minimum or maximum zone-height filter.

### Hard SL at entry?
- **TP/SL mode, zone-based (default): YES.**
  - SL = distal ∓ `slBufferPts` and TP = entry ± zoneHeight × tpRR, sent with the order (L521-525, L535-539, L531, L545).
  - The effective R:R is below `tpRR`. Reward = zoneHeight × tpRR, but risk = zoneHeight + buffer + (entry − proximal) + spread, because the TP is measured from ask/bid while the SL sits beyond the distal.
  - So the **default tpRR = 1.0 gives a real R:R of less than 1:1.**
- **TP/SL mode, fixed points:** the SL is attached only if `fixedSLPts > 0` (L528, L542). With the default 200 it is attached.
- **GRID mode: NO.** The first order and every add-on are sent with SL = 0 and TP = 0 (L552, L556, L601, L637).
  - The basket SL `gridStopLoss` defaults to 0, i.e. disabled (L597, L633).
  - The distal-break close is optional and off by default (L427-430).

### Trailing / break-even / partial close
- None.

### Grid / martingale / averaging-down / hedging (**CRITICAL: YES, present in MODE_GRID; default mode is MODE_TPSL**)
- `ManageGridPositions` (L561-640) runs on every tick. When ask ≤ the lowest buy − 150 points (or bid ≥ the highest sell + 150), it adds an order of `initialLot × 1.5^count` (L598-602, L634-638), up to 5 levels.
- The basket closes at the volume-weighted average ± 150 points (L595-597, L631-633).
- Example from 0.01: 0.01, 0.01 (0.015 floored), 0.02, 0.03, 0.05 = **0.12 lots, with no stop after level 5**.
- The buy and sell grids run independently. Both can be open at the same time, which is **hedging** and requires a hedging account.

### Position limits
- **TP/SL mode has no maximum.** Every touched zone opens its own trade, and there is no overlap or de-duplication of zones (`CreateZone` L199-277 has no such check). Several stacked zones touched on the same bar therefore open several positions at once.
- Grid mode allows one grid per direction (`CountPositions(...) == 0`, L550, L554) with up to 5 levels.

### Guards
- **None:** no max spread filter, no daily-loss, equity or drawdown guard, no session, news or time filter, no Friday close. None of these appears anywhere in the file.
- The only execution parameter is a deviation of 10 points (L128).

### Magic & symbol filtering
- The grid functions filter by `_Symbol` and magic (L483-485, L499-501, L579-581, L615-617).
- TP/SL mode never inspects existing positions.
- **Default magic 888999 collides** with SwingClock_EA and TitpaudTrendArcs_EA. Because grid mode counts and closes everything with that magic on the symbol, it could close or average other EAs' trades. Change the magic.
- `OnInit`/`OnDeinit` delete all chart objects with the prefixes `SD_` and `MTRADERS_` (L130-132, L156-158). That only affects the same chart.

---

## 4. Execution realism

- **Zone detection uses closed bars only** (evalShift = 1, L785; departure bars `dShift >= evalShift`, L336-337). There is no look-ahead and no repaint of the zones in live trading.
- **Entry is intrabar and tick-driven** (L779): a touch is detected from the forming bar's low/high. Consequences:
  - Results depend heavily on tick modelling. Under "Open prices only" a touch is seen only if the bar *opens* through the proximal, which gives much worse fills and different trades. Use "Every tick based on real ticks".
  - Because the bar-0 low/high is used, the first tick after (re)attaching can fire a trade for a touch that happened earlier in the bar, even if price has since moved far away. This is inferred from L403 combined with the history scan stopping at shift 1 (L456).
  - **After an EA restart, `isTraded` flags are lost** (the history is rescanned from scratch, L448-460). A zone traded on the current, still-open bar can be traded **again**.
- **Gaps:** if price gaps through the distal, the zone is first marked touched and the trade is attempted (L418), and only then removed as failed (L425-433). If the bid is already beyond the SL the order is rejected. There is no retry, which is acceptable.
- **Order handling:**
  - `trade.Buy/Sell` return values are used only to set `isTraded`. There is no retcode logging and no stops-level or freeze-level check.
  - A tiny zone (common on M1/M5) can put the TP inside the stops level or the spread, and the order is then rejected or the TP is hit instantly. There is no minimum-zone filter.
  - There is no `SetTypeFillingBySymbol`, so the default FOK filling is used. This may be rejected at brokers that need IOC or RETURN; verify on demo.
- **Netting:** TP/SL-mode trades in the same direction merge, and the latest order's SL/TP overwrites the position's. Opposite trades net against each other. Grid mode assumes hedging. **Use a hedging account.**
- **Dashboard "Strategy Accuracy %"** (L743-759) is **not** trade performance:
  - It counts zones where a bar's high or low reached the 1R target after the touch, versus a break of the distal.
  - It ignores tpRR, the SL buffer, spread and slippage (target L363/L370 vs order TP L524/L538).
  - Within one historical bar, a touch and the target are scored "worked" without knowing the intrabar order (L403-406 then L423/L434), which biases it optimistically.
  - Its claim of "Win Rate" (the manual's word) is therefore unsupported.

---

## 5. Bugs / red flags (verified)

1. **Grid mode is a martingale with no stop by default** (L59-65, L552-556, L598-602, L634-638; gridStopLoss = 0, closeGridDistal = false).
2. **Default magic 888999 is shared with two other EAs in the package** (SwingClock_EA L69, TitpaudTrendArcs_EA L69).
3. **Real R:R is below tpRR** because the TP is measured from the entry while the SL sits beyond the distal plus a buffer (L523-524, L537-538). The default 1.0 means a sub-1:1 payoff.
4. **TP/SL mode has no position cap and no zone de-duplication**, so stacked zones lead to stacked trades (L199-277, L388-419).
5. **No spread, session, news or drawdown guard of any kind.**
6. **Duplicate entry after restart** on a zone touched during the current bar (L442-460 resets state; L779 re-evaluates bar 0).
7. Dashboard accuracy is a zone statistic with intrabar ambiguity, not trade results (L423, L434-438, L743-759).
8. `slBufferPts`, `fixedSLPts`, `fixedTPPts` and `gridStepPts` are raw points, with no adaptation to symbol digits or ATR.
9. L307 (`if(baseCount < minBase && isBaseCandle(startBaseShift)) baseCount = 1;`) is a no-op. When minBase = 1 the count is already ≥ 1; when minBase > 1 it stays below minBase. Harmless.

---

## 6. Manual vs code

**What the manual claims:**
- Supply & Demand analysis based on "Smart Money Concepts / Price Action", importing "high-accuracy logic" from Pine Script.
- Historical zone drawing.
- Two modes: TP/SL, and Grid "Recovery / Martingale". The manual does explicitly say it is a martingale.
- A real-time Win-Rate dashboard.
- "Flexible Risk Management" (lot, grid step, lot multiplier, TP/SL).
- A tip: run with `enableTrading = false` first to use it as an indicator and see the stats.

**Recommendations in the manual:**
- **None.** There is no symbol, timeframe, risk %, account size or account type, and no backtest or forward results.

**Where the manual is unsupported, contradicted or incomplete:**
- "High accuracy" is unsupported. No evidence is provided, and the on-chart "accuracy" is a biased zone statistic, not trade results.
- "Flexible Risk Management" is overstated: there is no %-risk sizing and no spread, drawdown or session guard.
- The manual's input table **omits `gridStopLoss` and `closeGridDistal`**, the only grid safety settings, and both are off by default. It also omits fixedTPPts/fixedSLPts, maxSlippage, magicNumber, baseThresh, legOutThresh and depCandles.
- It does not warn that grid mode sends orders without SL/TP or that it requires a hedging account.

---

## 7. Demo-test recommendation

The EA is **symbol-agnostic**. The suggestions below are my **inference** from the strategy type: fresh-zone first-touch fades work best where zones are meaningful and spreads are small relative to the zone height, so use H1/H4 on liquid majors or gold, not M1-M15. Use **MODE_TPSL only, never MODE_GRID.** Use a **hedging** demo account, change the magic, and in the Strategy Tester use "Every tick based on real ticks".

**Config A: EURUSD, H1**
- enableTrading=true, tradeMode=MODE_TPSL, tpslType=TPSL_ZONE_BASED
- tpRR=1.5. This lifts the real R:R to about 1:1 or better after the buffer and spread; my inference, from L523-524.
- slBufferPts=30 (3 pips on 5-digit), initialLot=0.01, **magicNumber=889001** (unique), maxSlippage=10
- Zone rules at their defaults (minBase=1, maxBase=5, baseThresh=0.65, legOutThresh=0.55, legOutMult=1.4, depCandles=1), lookbackBars=500
- Demo risk: a fixed 0.01 lot is about $0.10/pip, so roughly $1-4 per trade for typical H1 zone heights. On a $10k demo that is well under 0.25%.
- The lot cannot be scaled to risk. Log each trade's SL distance to compute the actual % risk.

**Config B: XAUUSD, H4**
- Same as A, except slBufferPts=100 (for 2-digit gold quotes this is $1.00; use 1000 on 3-digit quotes) and tpRR=1.5.
- initialLot=0.01 (about $1 per $1 move; H4 zones of $5-15 put roughly $6-20 at risk per trade). magicNumber=889002.
- Watch for stacked trades on clustered zones, since there is no position cap.

As the manual suggests, a first pass with `enableTrading=false` is a cheap way to check zone frequency. Do not treat its "Strategy Accuracy %" as a win rate.

**Scores**
- **Robustness: 2/5.** Zone detection is clean, uses closed bars and does not look ahead. However, the entry is a blind market order on the first intrabar touch: no confirmation, no spread or session filter, no zone de-duplication. Results are very sensitive to tick modelling, and there is no performance evidence.
- **Risk control: 2/5 in TP/SL mode, 1/5 in Grid mode.** TP/SL mode always attaches an SL (zone-based) and clamps the lot. But it uses fixed lots only, has no position cap, the default R:R is below 1, there are no guards of any kind, and the default magic collides with two other EAs. Grid mode is a stop-less martingale.
- **Demo-test? Yes, but low priority, and only in MODE_TPSL with a changed magic.** Never demo-test or run MODE_GRID with the default (stop-less) settings.

---

## 8. Evidence gaps

- There are no backtest or forward-test results, and no recommended symbols, timeframes or settings in the manual.
- The "Strategy Accuracy %" is not a trade win rate, and nothing in the package measures real P&L.
- The `.ex5` (53,112 bytes, same timestamp as the .mq5) is unverified against the source. Compile from source.
- The Pine Script original referenced in the code comments (L163) is not in the package, so the "1:1 conversion" claim cannot be checked.
- Broker-dependent behaviour (filling mode, stops level relative to small zones) needs a demo check.
