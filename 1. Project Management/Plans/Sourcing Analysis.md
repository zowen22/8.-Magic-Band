# Sourcing Analysis

**Status:** Evaluating
**Date:** 2026-12-28. Research only: nothing ordered, no accounts, no sellers contacted. Amazon pages not opened.

**Price marks:** **V** = read on a page opened for this report. **S** = search snippet (may be old). **E** = estimate.

## Summary

| Per unit, at 100 units | Today | With buy plan |
|---|---|---|
| Current build, parts on the cost sheet | $43.00 | **$28.20** |
| Mk2, parts | $56.75 | **$40.40** |
| Current build, all-in (+ box, card, glue, label) | $49.60 (Media Mail) | **$39.75** (Ground Advantage) |
| Mk2, all-in | $63.35 (Media Mail) | **$51.95** (Ground Advantage) |

- Parts savings: about **$1,480 a year** (current build) or **$1,640** (Mk2) at 100 units. Much of it rests on samples passing.
- Shipping goes **up** about $5 a unit (about $500 a year). Media Mail is not allowed for ornaments.
- Biggest wins: 5 V adapter, filament, outlet.
- The all-in figures leave out Etsy fees, labor, sales tax, scrap and spares.

## Ranked savings (100 units a year)

| # | Item | Now → plan | Per year | Confidence |
|---|---|---|---|---|
| 1 | 5 V adapter | $10.00 → $6.15 | **$385** | Good (UL part, US distributor) |
| 2 | PLA filament | $5.00 → $1.70 | **$330** | Check your real $/kg (see 3) |
| 3 | RF outlet | $8.00 → $5.00 | **$300** | Sample needed: must learn our code |
| 4 | Barrel jack | $3.00 → $1.25 (Mk2: $0.50) | **$175** (Mk2 $250) | Sample needed |
| 5 | RF TX module | $3.00 → $1.50 | **$150** | Sample needed |
| 6 | RFID reader | $3.00 → $1.60 | **$140** | Low: price is E, fit varies |
| 7 | Speaker (Mk2 only) | $1.25 → $0.46 | **$79** (if every unit has one) | Good price, check plug |

Not ranked: LED strip (Mk2 drops it); LED ring vs. strip is a design decision (see 8).

## Assumptions

- China goods: **40% duty (E)** on top of price unless the seller collects it at checkout. Layers: normal HTS rate + Section 301 (7.5% or 25% on many lines) + 12.5% Section 301 forced-labor duty; no de minimis ([summary](https://importcostcheck.com/guides/us-tariff-updates/), V, secondary source). HTS codes not checked. More tariffs are proposed (hearing 2027-01-25).
- "Landed" = price + share of shipping + duty. Shipping shares are E.
- US distributor prices already include duty; a tariff surcharge at checkout is possible.

## 1. 5 V adapter (now $10)

Needs UL or ETL listing, 5 V 2 A, 5.5x2.1 mm center positive. Mk2 limit is 5.2 V at the jack: meter the sample.

| Option | 25 | 50 | 100 (landed) | Lead time | Risk |
|---|---|---|---|---|---|
| **[Triad WSU050-2000, DigiKey](https://www.digikey.com/en/products/detail/triad-magnetics/WSU050-2000/3094911)** / Mouser | $6.35 (price $6.03 S) | $6.20 ($5.95 S) | **$6.15** ($6.04 S) | Days from stock; **20-21 weeks if out** (S) | Confirm UL file (snippet says cUL) |
| [Adafruit 276](https://www.adafruit.com/product/276) | $7.65 ($7.16 V) | $7.40 ($7.16 V) | $6.60 ($6.36 V) | Days; only 48 in stock (V) | Low: UL listed, center positive (V) |
| [Jameco, same Triad](https://www.jameco.com/z/WSU050-2000-Triad-Magnetics-5V-2A-10W-AC-DC-External-Wall-Mount-Class-II-Adapter-Fixed-Blade-Input-2-1mm-Plug-Center-Positive_2871719.html) | $8.20 ($7.96 S) | $6.80 ($6.54 S) | $6.05 ($5.79 at 80+, S) | Days | Page refused to load |
| [SparkFun](https://www.sparkfun.com/wall-adapter-power-supply-5vdc-2a-barrel-jack.html) | $9.75 ($9.50 V) | same | same | Days | No UL stated: skip |

- Do not buy a no-name China adapter: fake safety marks are a fire and liability risk.
- Sample: **yes**, 1 or 2 (voltage, plug fit).

## 2. RF outlet (now $8)

Must (a) learn our 32-bit protocol-2 code (lot 2614 top row, 613 µs), (b) be ETL or UL listed. A 433 MHz label alone does not prove (a). 5-packs have no useful quantity break, so 25/50/100 cost about the same per outlet.

| Option (5 outlets + 2 remotes) | Pack | Per outlet | Lead | Notes |
|---|---|---|---|---|
| [Syantek](https://syantek.com/products/remote-control-outlets-1801-5-2) | $24.49-24.99 (S) | **$5.00** | Days | ETL/FCC claimed (S) |
| [BN-LINK](https://www.walmart.com/ip/BN-LINK-Wireless-Remote-Control-Electrical-Outlet-Switch-for-Household-Appliances-White-Learning-Code-5Rx-2Tx/585419755) | $22-29 (S) | $4.40-5.80 | Days | "Learning code"; certification unclear between listings |
| [Dewenwils](https://www.walmart.com/ip/DEWENWILS-Remote-Control-Outlet-Wireless-with-2-Remotes-5-Outlets-100FT-125V-15A-1875W-FCC-Listed/5266024457) | $28.42 (S) | $5.70 | Days | This listing says FCC only; ETL version price not found |
| [Etekcity ZAP 5LX](https://manuals.plus/asin/B00DQELHBS) | not found | - | - | 433.92 MHz, ETL (S) |

- Sample: **yes, mandatory**. Buy one pack, run `RF_Pair_Lot2614`, cycle it at full range.
- If your current outlet's brand sells a 5-pack that works, buy that and skip the testing risk.

## 3. PLA filament (now $5 for about 145 g)

$5 per 145 g is $34/kg, above single-spool list price. Either it includes AMS purge and failed prints, or it is stale. 100 units is about 17 kg with 20% waste (E).

| Option | 25 units | 50 | 100 | Notes |
|---|---|---|---|---|
| **[Bambu PLA Basic refills](https://us.store.bambulab.com/collections/filament-refill)** | $2.20 ($12.74/kg, 4-5 rolls) | $1.95 ($11.24, 6-9) | **$1.70** ($9.74, 10+) | [Tiers](https://3dprintgearlab.com/guides/bambu-lab-filament/) V (third-party, checked 10-29). Known profiles |
| [eSUN / Elegoo 4 kg](https://filamentpricetracker.com/material/pla) | $1.60 | $1.60 | $1.55 | $8.88-9.19/kg (V on tracker, black, Amazon listing) |
| [Anycubic 10-20 kg deal](https://store.anycubic.com/products/pla-filament-sale-for-fdm-3d-printer) | - | - | $1.90 | $10.99/kg (S) |

- If you already pay about $18/kg, current cost is about $3.10 and the real saving is about $140, not $330.
- Clear filament may be priced differently. Compare slicer grams including purge; cutting purge may save as much as price.
- Sample: one spool of each color if changing brand (color match, translucency).

## 4. RFID reader, MFRC522 module (now $3)

| Option | 25 | 50 | 100 (landed) | Lead | Notes |
|---|---|---|---|---|---|
| AliExpress 10-packs | $2.00 | $1.80 | **$1.60** | 2-4 weeks | **E** (about $1 + duty); no live listing confirmed |
| eBay 5-piece | $2.00 | $2.00 | $1.90 | Varies | $1.38 (S; exact listing not identified) |
| [Electrodragon](https://www.electrodragon.com/product/mifare-rc522-rfid-card-readerdetector-ic-card/) | $3.80 | $3.60 | $3.00 | 2-4 weeks | $2.30, 16% off over 100 (V) |
| [Easyelecmodule](https://easyelecmodule.com/product/rc522/) | $3.00 | $2.80 | $2.70 | Ships from Shenzhen | $1.70 (V) |

- Risk: hole and pin positions vary; our four heat-stake pins match one layout within 0.35 mm. Clones also vary in read range.
- Sample: **yes**. Measure holes, header position, height; test range with board fitted. Then buy the whole year from the same listing.

## 5. 433 MHz TX module (now $3)

| Option | 25 | 50 | 100 (landed) | Notes |
|---|---|---|---|---|
| Same D-FLIFE kit, more packs | $3.00 | $3.00 | $3.00 | Proven |
| [FS1000A, AliExpress](https://www.aliexpress.com/w/wholesale-fs1000a-433.html) | $2.00 | $1.75 | **$1.50** | E |
| [DWM FS1000A kit](https://dwmzone.com/en/data-link-rf-module/178-dwm-fs1000a-ask-315-433mhz-transmitter-and-receiver-kit.html) | $2.80 | $2.30 | $2.20 | About $2, less $0.50 at 50 (S) |
| eBay kits | $2.00 | $2.00 | $2.00 | From $1.69 (S; exact listing not identified) |

- Risk: **pin order differs between modules** and Mk2 J3 is laid out for D-FLIFE; range and timing differ. Lead 2-4 weeks.
- Sample: **yes**. Check pinout, then range to the outlet through the shell.

## 6. Barrel jack (now $3)

| Option | 25 | 50 | 100 (landed) | Notes |
|---|---|---|---|---|
| Pre-wired jacks, China 10-50 pack | $1.60 | $1.40 | **$1.25** | E. Current build needs leads |
| [50 pcs DC-025M, eBay](https://www.ebay.com/itm/405012447161) | $0.70 | $0.55 | **$0.50** | $11.87/50 (S); solder lugs; only 10 lots |
| [Jameco DC-5521, wired](https://www.jameco.com/z/DC-5521-Jameco-ValuePro-Power-Barrel-Jack-Connector-2-1mm-ID-x-5-5mm-Threaded-Panel-Mount-Wire-Leads_2399535.html) | $2.80 | $2.70 | $2.60 | $2.49 (S) |
| [Adafruit 610](https://www.adafruit.com/product/610) | $2.90 | $2.80 | $2.50 | $2.66 / $2.36 (V) |

- Mk2 solders a pigtail to the jack anyway, so a lug jack costs two extra joints and no more.
- Check: 2.1 mm pin, 2 A rating, fits the 11 mm hole. Sample: yes.

## 7. LED strip (current build, $4)

| Option | 72 LEDs | Notes |
|---|---|---|
| BTF 2.7 mm, 160/m, $43.99/5 m (owner) | $3.96 | Proven |
| [Waveshare 2.7 mm, 160/m](https://www.waveshare.com/rgb-27-5v-160d.htm) | about $2.70 at 25/50/100 | Page shows $6.99-29.99 (V); assumes $29.99 is 5 m |
| [PMD Way](https://pmdway.com/products/ultra-narrow-ws2812b-rgb-led-strip) | unknown | $15.95 (S), length unclear |
| BTF on AliExpress | $2.50-3.50 | E |

Keep BTF. Saving is small and ends with Mk2; pad order may differ on another strip.

## 8. Circuit boards

| Board | Cost | Source |
|---|---|---|
| Current controller | about $7 | Owner sheet |
| Mk2 + LED ring, at 5 | about $35 before shipping and tax | JLCPCB cart, Mk2 Board Plan |
| Mk2 + LED ring, at 50 | $20-25 with duty | Owner sheet |
| At 25 / 100 | about $25-29 / $18-23 | E; get a JLCPCB quote |

Alternatives (no new quotes pulled; they need file uploads):
1. **Order 50-100 at once** instead of small runs: the largest saving. Do it only after the first 5 pass.
2. PCBWay quote as a check on JLCPCB. Lead 2-4 weeks. Parts substitutions and LED rotation need rechecking.
3. **Strips instead of the LED ring** (Mk2 main board, XH pigtail): ring is perhaps $12-15 of the pair (E) vs. $4 of strip, so about **$800-1,100 a year**. Against it: strip fitting is your biggest assembly pain. Worth it only if your time is cheap enough.
4. Silent variant (no sound chip, amp parts, speaker): about $2-3 (E), but adds a second board version.

## 9. Speaker (Mk2, now $1.25)

| Option | 25 | 50 | 100 (landed) | Notes |
|---|---|---|---|---|
| **[LCSC C49246982](https://www.lcsc.com/product-image/C49246982.html)** 20 mm 8 Ω 1 W | $0.85 | $0.55 | **$0.46** | $0.31 at 5+, $0.243 at 50+, 175 in stock (V). 1-3 weeks |
| [Treedix 8-pack](https://a.co/d/01ND5jIR) (current) | $1.25 | $1.25 | $1.25 | Owner |
| [SparkFun 26553](https://www.sparkfun.com/mini-speaker-1w-8-ohm.html) | $1.45 | $1.45 | $1.35 | $1.19 / $1.13 (V); shows backorder; plug pitch not listed |

Check the 1.25 mm plug mates with J13 (or solder into J15), and compare loudness. Sample: yes. Stock is only 175.

## 10. JST XH cables (Mk2, not priced)

| Option | Per cable | Notes |
|---|---|---|
| Your AliExpress XH 4-pin flat reversed order | your invoice | Proven once you meter it |
| AliExpress 10-50 packs | $0.30-0.60 at 25-100 | E |
| [Superlightingled XH 20 cm](https://www.superlightingled.com/jst-xh254mm-male-to-female-led-strip-connector-20cm-extension-cable-p-7307.html) | $0.88 (20-49), $0.87 (50-99) | S; male-female extension, probably the wrong ends |
| [LCSC C37635031](https://www.lcsc.com/product-detail/C37635031.html), 4P single-end 20 cm | price not shown | Pigtail style, 24 AWG (V specs) |

Plan $1.00 a unit for both cables (E). Conductor order (straight vs. reversed) is the risk: meter one from every new lot before powering.

## 11. Packaging, card, glue

| Item | 25 | 50 | 100 (landed) | Options |
|---|---|---|---|---|
| 7x7x7 box | $1.25 | $1.05 | **$0.90** | [Uline S-4315](https://www.uline.com/Product/Detail/S-4315/Corrugated-Boxes-200-Test/7-x-7-x-7-Corrugated-Boxes) $0.65 + freight (S); [Walmart](https://www.walmart.com/c/kp/7x7x7-boxes) 25 for $27.45, 100 for $53.95 (S) |
| Void fill | $0.40 | $0.35 | $0.30 | E |
| Blank MIFARE 1K card | $0.45 | $0.40 | $0.40 | [eBay 50 for $20](https://www.ebay.com/itm/284863362211) (S); [Walmart 50 for $19.79](https://www.walmart.com/ip/50-Pack-MIFARE-1-Classic-1K-RFID-Smart-Intelligent-Card-ISO-14443A-13-56MHZ-Blank-IC-Contactless-Hotel-Key-Cards-Access-Control-Card-Sublimation-Prin/5998463887) (S); AliExpress about $0.20 (E) |
| Glue | $0.25 | $0.20 | $0.20 | E6000 2 oz about $4 ([tracker](https://slickdeals.net/f/17473848-2-49-2-oz-e-6000-adhesive-clear), S) or generic 2-part epoxy (E) |

A wristband instead of a card would be about $1.50-3 (E). Use unbranded ones only.

## 12. Shipping labels

USPS [Notice 123](https://pe.usps.com/text/dmm300/notice123.htm), effective 2026-10-04 (V, holiday prices):

| 2 lb | Z1 | Z2 | Z3 | Z4 | Z5 | Z6 | Z7 | Z8 |
|---|---|---|---|---|---|---|---|---|
| Ground Advantage commercial | 8.39 | 8.48 | 8.66 | 8.91 | 10.50 | 12.13 | 12.55 | 13.42 |
| Commercial cubic 0.2 (7x7x7) | 8.22 | 8.29 | 8.54 | 8.74 | 9.92 | 11.21 | 11.60 | 12.39 |
| Retail counter | 11.30 | 12.00 | 12.70 | 13.50 | 14.85 | 15.85 | 17.20 | 19.80 |

- Planning figure from Ohio: **$9.70** (E, mix of zones 2-8).
- Etsy labels are expected to be commercial rate; not confirmed. Check one real quote in the Etsy label screen.
- Cubic may not be offered on Etsy. [Pirate Ship](https://www.pirateship.com) offers it: saves $0.17-1.03 a label (needs an account, your call).
- Prices change **2027-01-17** (holiday add-on ends; new base prices and a fuel surcharge, [secondary source](https://ebblogistics.com/usps-ground-advantage-commercial-rates/), V). Recheck.
- Weigh a packed unit. 1 lb commercial is $8.01-11.22 (same source), so staying under 1 lb saves $0.40-2.20.
- Confirm the buyer's shipping charge in the listing covers this.

## Buy plan

| When | Action |
|---|---|
| Now (40+ open orders) | Adapters from stock (Triad or Adafruit). Switch labels to Ground Advantage. Outlets: keep the proven ones for open orders |
| Jan 2027 | Samples: 2 adapters, 1-2 outlet 5-packs, 5 readers, 5 TX modules, 5 jacks, 5 speakers. China shipments slow around Chinese New Year (**Feb 6, 2027**): order early January or expect March |
| Feb-Apr | Bench tests (outlet learn, range, read range, fit, sound). Prove the first Mk2 and ring boards |
| May | Freeze the parts list. Adapters for 100 + spares (long lead if stock is gone) |
| Jun | China order: readers, TX, jacks, speakers, cables, cards. JLCPCB boards, 100 |
| Aug | Boxes, filament (watch for bulk sales), outlets (check the same model still learns: test one per lot) |
| Sep-Oct | Build stock ahead of orders |

Buy in two halves (50 + 50) if cash matters: per-unit penalty is small except on boards.

## Per-unit cost at 100 units

| Line | Current today | Current plan | Mk2 today | Mk2 plan |
|---|---|---|---|---|
| Adapter | 10.00 | 6.15 | 10.00 | 6.15 |
| Outlet | 8.00 | 5.00 | 8.00 | 5.00 |
| Filament | 5.00 | 1.70 | 5.00 | 1.70 |
| RFID reader | 3.00 | 1.60 | 3.00 | 1.60 |
| RF TX | 3.00 | 1.50 | 3.00 | 1.50 |
| Barrel jack | 3.00 | 1.25 | 3.00 | 0.50 |
| LED strip | 4.00 | 4.00 | - | - |
| Board(s) | 7.00 | 7.00 | 22.50 | 22.50 |
| Speaker | - | - | 1.25 | 0.46 |
| Cables | - | - | 1.00 (E) | 1.00 |
| **Parts** | **43.00** | **28.20** | **56.75** | **40.40** |
| Box, fill, card, glue (E) | 1.85 | 1.85 | 1.85 | 1.85 |
| Label | 4.75 | 9.70 | 4.75 | 9.70 |
| **All-in** | **49.60** | **39.75** | **63.35** | **51.95** |

## To confirm

1. Which outlet brand and model do you buy now?
2. What do you pay per kg of filament, and does 145 g include purge?
3. Is a tap card or band included in the price?
4. Actual packed weight.
5. LED ring or strips for Mk2 at volume?
6. Sound on every unit or only some?

## Not verified

- DigiKey, Jameco, Walmart and several shop pages refused automated reading, so outlet, Triad and box prices are snippet-only.
- No live AliExpress price was read.
- UL/ETL file numbers not checked against the certifier databases.
- No sample of any alternative has been tested.
