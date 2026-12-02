# Review: Mtraders Structure Zones EA (MT5)

Source: `ea_pkg/EAs/Mtraders Structure Zones EA (MT5).mq5` (410 lines, read in full)
Manual: `ea_pkg/Manuals/SMC_Mtraders_Structure_Zones_EA__MT5___คู่มือการใช้งาน Mtraders Structure Zones EA (MT5).pdf` (4 pages; text extract plus page 1 checked visually)

## 1. Identity

- `#property version "1.12"` (L8). Copyright "MTRADER" (L6).
- `#property description "LICENCE: MTRADERS TPO TRADING VIEAW"` (L9). This is a copy-paste label from another product (TPO). Cosmetic, but it suggests templated code.
- Strategy type: **SMC zone retest** (market structure, Order Block / Fair Value Gap pullback entry), trend-filtered by the last break of structure. Trading is **OFF by default** (`InpEnableTrading=false`, L28). Out of the box it is a chart-drawing tool.

Entry logic in plain words:
1. On each new bar, the EA processes the just-closed bar `shift=1` (L94-96). It looks for a swing pivot at `shift+p`, with p = `InpSwingLength` bars confirmed on each side (L132-147). The pivot is only confirmed p bars after it happens, so there is no look-ahead.
2. If the close of bar `shift` crosses the last swing high, that is a bullish break (BoS, or ChoCh if the trend was down): `marketTrend=1` (L190-195), and a **bullish Order Block** is created. The OB is the most recent bearish candle within `shift+1 … shift+p+5`, or `shift+1` as a fallback (L229-254). A bearish break mirrors this (L201-209).
3. **FVGs** come from a 3-bar gap: bullish if `low[shift] - high[shift+2] > InpMinFVGPoints*_Point`, bearish mirrored (L259-305). FVGs are created whatever the trend.
4. A zone is "mitigated" when a later closed bar's low trades below a bullish zone's bottom, or a high trades above a bearish zone's top (L215-223).
5. **On every tick** (L91, L341-368): when `marketTrend==1` and Bid is inside an unmitigated, untraded bullish zone and `PositionsTotal()==0`, it buys at market. Sells mirror this with Ask inside a bearish zone and `marketTrend==-1`.

## 2. Inputs (all, with defaults)

| Group | Input | Default | Note |
|---|---|---|---|
| Structure | InpLookbackBars | 500 | bars scanned on attach |
| | InpSwingLength | 5 | pivot left/right bars |
| | InpShowZigZag | true | visual |
| | InpShowSwingRange | true | visual |
| Zones | InpUseOB | true | |
| | InpUseFVG | true | |
| | InpMinFVGPoints | 10 | **risky on gold/BTC/indices**: in raw points, so tiny FVGs qualify (the manual itself says use 50-200 for gold/BTC) |
| | InpMaxUnmitigated | 8 | **display only**: it does not limit which zones can trade (see red flags) |
| Trading | InpEnableTrading | false | safe default |
| | InpLotSize | 0.10 | **fixed lot**; 0.10 is large for a small account |
| | InpSLBufferPoints | 100 | raw points, not scaled to the symbol (100 pts = 10 pips on 5-digit FX, but only about $1 on 2-digit XAUUSD / BTCUSD) |
| | InpRRRatio | 2.0 | TP = 2R |
| | InpMagicNumber | 888112 | stamped on orders but never used for filtering |

## 3. Risk & money management

- **Lot sizing:** fixed `InpLotSize` (L356, L364). There is no %-risk sizing and no check against SYMBOL_VOLUME_MIN/MAX/STEP. Actual risk per trade depends entirely on zone height plus buffer, so it varies a lot from trade to trade.
- **Hard SL at entry: YES, always.** Buy SL = `zone.bottom - InpSLBufferPoints*_Point` (L354). Sell SL = `zone.top + buffer` (L362). Both are passed in `trade.Buy/Sell` (L356, L364).
- **TP: YES, always.** Buy `tp = ask + (ask-sl)*RR` (L355). Sell `tp = bid - (sl-bid)*RR` (L363).
- **Trailing / break-even / partial close:** none. The EA never modifies or closes positions after entry.
- **Grid / martingale / lot multiplier / averaging down / recovery / hedging / adding to losers: NO.** Lot is constant, and a new trade needs `PositionsTotal()==0`.
- **Max positions:** effectively 1, but the check is `PositionsTotal()==0` (L352, L360), which counts **every position on the account** (all symbols, all magics, manual trades). So:
  - It won't stack positions (good).
  - It **will not trade at all while any other position is open on the account** (another EA, a manual trade, another symbol).
- **Daily loss / equity / drawdown guard:** none.
- **Max spread filter:** none.
- **Slippage/deviation:** not set. CTrade default applies; `SetDeviationInPoints` is never called.
- **Session / time / news / Friday close:** none.
- **Magic & symbol filtering:** the magic is set (L63) but never read. There is no symbol filter on the position check.
- **Running several EAs on one account:** it won't touch other EAs' positions (it never closes or modifies anything). But the account-wide `PositionsTotal()==0` means it is starved of trades whenever anything else is open. Test it **on a dedicated demo account**.

## 4. Execution realism

- **Structure / zones:** built only from closed bars (`ProcessBar(1)`, L96). Pivots are confirmed p bars late and only used afterwards, so there is **no look-ahead and no repaint of signals**.
- **Entries:** tick-driven, on intrabar touch (L91). Strategy Tester results will depend heavily on the tick model, and "Open prices only" would miss most touches. Use **"Every tick based on real ticks"**.
- **Mitigation timing:** checked only at bar close (L215-223), while touches are checked every tick. Inference: a bar can pierce through a zone's far edge intrabar and come back inside, and the EA can still enter before the zone is marked mitigated. Minor.
- **Historical zones are tradable immediately on attach:** OnInit scans 500 bars (L68, L106-125). Every unmitigated zone starts with `traded=false`, so if Bid is already inside one when trading is on, the EA enters on the first tick.
- **Re-init resets the `traded` flags:** activeZones is rebuilt on every OnInit (L65). After a timeframe change, input change, terminal restart or VPS migration, a zone that was already traded and stopped out (but not mitigated by a close-based check) can be traded again.
- **No price normalization:** there is no `NormalizeDouble` anywhere. `tp = ask + (ask-sl)*2.0` (L355) can produce prices that are not on the tick grid. Inference: some servers reject these with invalid stops or invalid price, especially on symbols whose tick size is not equal to `_Point` (indices, some metals). Check the demo journal.
- **No retcode / error checks:** the return value of `trade.Buy/Sell` is ignored. `traded=true` is set **before** sending (L353, L361), so a rejected order permanently burns that zone and leaves no log.
- **No stops/freeze level check:** if the zone is very thin and the buffer is small (for example XAUUSD with 100 pts = $1), the SL may sit inside the broker's stops level and be rejected.
- **Filling mode:** not set; the CTrade default (FOK) is used. Inference: this may be rejected on brokers that only allow IOC or RETURN.
- **Possible double entry in one tick (inference, low probability):** the loop at L348-367 keeps iterating after a successful `trade.Buy`. Overlapping OB/FVG zones are common, so a second order could go out if `PositionsTotal()` has not yet updated after the first.
- **Netting vs hedging:** works on both, because there is only ever 0 or 1 position.
- **Performance:** `activeZones` is never pruned (L251-253, L282-284). Every tick loops over all zones ever created (L348). Over long backtests on low timeframes this grows without bound and slows the tester.
- **Missed bars:** only one bar (`shift=1`) is processed per new-bar event (L96). If several bars arrive at once after a disconnect, the intermediate bars are skipped for structure and mitigation.

## 5. Bugs / red flags (verified in code)

1. `PositionsTotal()==0` is account-wide (L352, L360). The magic number is never used for filtering, which contradicts the manual's claim that it separates the EA's orders.
2. `InpMaxUnmitigated` only limits drawing (L321). `ManageRealtimeTrades` trades **every** unmitigated zone in history (L348), including invisible ones up to 500+ bars old.
3. The `traded` flag is set before OrderSend, and the result is never checked (L353-356, L361-364).
4. SL/TP are not normalized to digits or tick size (L354-355, L362-363).
5. The SL buffer and FVG minimum are in raw points (L24, L30). The defaults are far too small for XAUUSD and BTCUSD, the symbols the manual recommends.
6. Zones are re-armed on every re-init (L64-68), so the same zone can be re-traded.
7. The volume % ("Volume Zones") is computed (L244) but used **only for the label text** (L333). It does not filter trades, although the product is marketed as "Structure & Volume Zones".
8. The description string names a different product (L9).

## 6. Manual

What it claims and recommends (translated):
- An SMC tool that detects HH/HL/LH/LL, BoS/ChoCh, OB with Vol% = VolOB/ΣVolSwing×100, FVG and Swing Range. The formulas match the code (L161, L176, L190-209, L244, L269/L288, L378).
- **Symbols/TF:** "e.g. BTCUSD, XAUUSD on M15, H1 or H4" (install step 4).
- **Settings:** InpLookbackBars 300-1000. InpSwingLength 5-10. InpMinFVGPoints **50-200 for gold/Bitcoin**. Trading is off by default and is a chart-analysis tool unless switched on.
- The entry, SL and TP formulas in section 5 match the code exactly (L351-365).
- **Risk:** no recommendation on lot size or % risk, and no account size given.
- **No backtest, no win rate, no performance figures** of any kind.

Claims that are not supported, or contradicted:
- "InpMagicNumber … separates EA orders from manual orders / other EAs": **not used for any filtering** (L352, L360).
- "Mitigated zone is removed … to prevent duplicate entries in zones whose structure has failed": true only within one session. The `traded` flags reset on re-init (L64-68).
- "Volume Zones" in the title implies that volume drives trading. **It does not** (L333 only).
- "InpMaxUnmitigated = max boxes shown": correct as described, but the manual does not warn that trading is not limited to those boxes.
- **Figure 1 on page 1 is a TradingView screenshot of a third-party indicator** ("SMC Community [algoat] — Smart Money Concepts", BTC/USDT 4h, Binance). It is not output from this EA, and the manual labels it a "prototype".
- The manual tells users to paste the source and compile it. The supplied .ex5 cannot be verified to match the .mq5.

## 7. Demo-test recommendation

Before demo testing, the user should be aware of flags 1, 3 and 4. Use a **dedicated demo account with no other EAs or positions**, and watch the Journal for rejected orders.

**Candidate A (inference: FX keeps the point-based defaults sensible):** EURUSD, H1
- InpLookbackBars=500, InpSwingLength=5, InpUseOB=true, InpUseFVG=true, InpMinFVGPoints=30, InpMaxUnmitigated=8
- InpEnableTrading=true, InpLotSize=0.01, InpSLBufferPoints=100 (10 pips), InpRRRatio=2.0, InpMagicNumber=888112
- Rationale: on a 5-digit FX pair, 100 points is a meaningful 10-pip buffer. 0.01 lot keeps risk per trade at about $1 per pip of SL (inference).
- Suggested demo risk: about 0.5% of balance per trade. With fixed lots, check the SL distance of the first trades and adjust the lot.

**Candidate B (manual-recommended symbol):** XAUUSD, H1
- InpSwingLength=7, InpMinFVGPoints=150 (manual: 50-200), InpSLBufferPoints=300 to 500 (inference: scale for 2-digit gold, where 100 pts = $1 is too tight), InpRRRatio=2.0, InpLotSize=0.01, others default.
- Suggested demo risk: 0.01 lot, about 0.5% per trade. Confirm the broker's digits first, because gold is quoted with 2 or 3 digits depending on the broker.

Tester: use "Every tick based on real ticks". Results under "Open prices only" are meaningless for this EA.

Scores:
- **Robustness: 2/5.** Entries are discretionary SMC concepts with no confluence filters (volume % ignored, no spread or session filter). There are untested execution paths (unnormalized prices, ignored retcodes), and old or invisible zones can all trigger trades.
- **Risk control: 2/5.** The hard SL and TP are always set and there is no martingale or grid. But it uses a fixed lot that is not tied to SL distance, has no daily loss or equity guard, uses an account-wide position check, and gives silent failures.
- **Demo-test at all?** Yes, but **low priority**. It is reasonable to observe on a dedicated demo account (with trading off, it is a harmless chart tool). It should not be considered for a live account without fixing normalization, retcode handling and magic/symbol filtering.

## 8. Evidence gaps

- No backtest, forward test, or performance statistics in the manual.
- The manual's figure is from a different (TradingView) indicator, not this EA.
- No guidance on risk or account size.
- The .ex5 cannot be verified against the .mq5 (static analysis only).
- Whether this broker accepts the unnormalized SL/TP and FOK filling is unverified; it needs demo journal evidence.
