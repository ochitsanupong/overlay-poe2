<p align="center"><img src="developer/docs/logo.png" alt="Overlay By CO2 Dev" width="640"></p>

<p align="center"><a href="README.th.md">ภาษาไทย</a> · <b>English</b></p>

# Overlay POE2 By CO2 Dev

> [!CAUTION]
> **This program is built to follow GGG's rules for third-party tools.** One key press reads the screen once, never by itself.<br>
> GGG's rule: *"Reading from the screen or clipboard may only be performed once per manual key press."*<br>
> Reference: [Path of Exile Developer Docs, API Policies and Third-Party Requirements](https://www.pathofexile.com/developer/docs) · [Terms of Use](https://www.pathofexile.com/legal/terms-of-use-and-privacy-policy)
>
> GGG does not approve any tool, so use it at your own risk. [How we follow each rule](#gggs-rules)

A companion for Path of Exile 2 on Windows: shows prices on top of the game and keeps your farming records. The program speaks English and Thai.

[Install](#install) · [Updates](#updates) · [GGG's rules](#gggs-rules) · [Good to know](#good-to-know)

## What it does
Numbers and names in the pictures are samples

### Keys
| Key | What it does |
|---|---|
| `I` | Opens the inventory as usual, and its prices appear |
| `Y` | Reads the open window once: Stash tabs, Ritual Favours, Expedition rune book, Currency Exchange, the listing window, the death summary |
| `Ctrl+Alt+C` | On an item: a card with its rolls and price |
| `F8` | Similar items on the trade site |
| `F7` | Crafting help for the copied item |
| `F9` | List of tablets with what yours last sold for |
| `Shift+F6` | Hides or shows prices |
| `F6` | Turns the overlay on or off |

All of them can be changed in ⚙, to single letters for `I` and `Y`, or to side mouse buttons. The rule speaks of a key press, so a keyboard key is the safer choice for `Y`.

### Prices on items in the game
<img src="developer/docs/bag.jpg" alt="Prices on items in the inventory" width="420">

**One key press reads the screen once**, as GGG's rules ask. After moving items, changing tabs or rerolling, press `Y` again. Prices go away with `Esc` or `Space`, when you walk off, or after a minute.

Prices are in d / c / ex, or coin pictures. With prices hidden, your loot is still recorded when you press `I`.

<img src="developer/docs/frames.jpg" alt="Faint red frames on expensive uniques" width="300">

Expensive items get a faint frame: red from 1 divine, with a gold line inside from 10 divine, like Mageblood or Headhunter. It follows market prices and works in the inventory, Stash and Ritual, not on items on the ground.

### Price advice when you list an item
<img src="developer/docs/en/sell.jpg" alt="Price card above the listing window" width="440">

Open the listing window in the game and press `Y`: a card above it shows the market price, what to list at, and a price to sell fast. For items of 1 slot that have a market price, so not for rares. It only advises and never types for you.

<img src="developer/docs/en/sellcard.png" alt="Card with your last sale" width="400">

Once the program knows [what your tablets sold for](#tablet-prices), your last sale stands in the middle, with how long ago it was and the ones before. For a rare tablet, or when the sale is older than 3 days, the middle keeps the market price.

### Rolls and prices of an item
<img src="developer/docs/en/roll.png" alt="Card with the rolls of a unique" width="420">

Point at an item and hold `Ctrl+Alt+C`: the card shows how well a unique rolled, or the tiers of a rare. Press `F8` for similar ones on the trade site.

**Both cards can be moved.** Drag them anywhere; point at one for buttons to fade, resize, lock or close it. ⚙ → **Arrange cards in game** shows examples to put in place.

### Dashboard
<img src="developer/docs/en/dashboard.png" alt="Dashboard" width="800">

Profit today, a 14-day chart, which farm pays for you and your best loot. It records from game start to game end; just press `I` when the program says so.

### Share card
<img src="developer/docs/en/share.png" alt="Share card" width="700">

**Share card** on the Dashboard or in History makes a picture of the last hour, today, 7 days or this farm: profit, maps, a chart and your best loot. Press **Copy picture**, then `Ctrl+V` in Discord, or save it as a file. No character or account names in it.

### Prepare a farm
<img src="developer/docs/en/shopping.png" alt="Shopping page" width="800">

Choose a farm, a cheap / medium / expensive set and how many maps. It shows what to buy, how many, how long each lasts and what it costs per map, with trade links that already have the filters and a short guide. The guides cover 10 farms and carry the date they were last checked; after 3 weeks the program says that they may be out of date.

<img src="developer/docs/en/piles.png" alt="Typing a price for each pile" width="480">

Press a price and type what you paid for each pile. The program works out the price of one and the cost per map.

<img src="developer/docs/en/risks.png" alt="Map modifiers to skip" width="700">

**Skip deadly maps** leaves out map modifiers that are dangerous for you, in the trade link and in the search text for the Stash. It suggests them from your build and your last deaths, or you choose.

### While you farm
<img src="developer/docs/en/farm.png" alt="The map in progress" width="800">

Loot, cost, profit, gold and time of the map. Press `I` before leaving a map and before moving items to the Stash, so that the loot is recorded. **Every new map gets its own record by itself**; press End farm only when you stop or change to another farm.

<img src="developer/docs/en/shop.png" alt="Buying supplies during a farm" width="700">

**Buy supplies** opens over the page while the farm goes on. A new price or set counts from the next map.

### Tablet prices
<img src="developer/docs/en/tablets.png" alt="Prices of all tablets" width="800">

Every type as Normal / Magic / Rare: "Tablet prices" in the Farm page.

#### What your own tablets sold for
<img src="developer/docs/en/list.png" alt="Small window with your last tablet sales" width="325">

**▣ Tablet** at the top of every page, or `F9` in the game, opens this small window. Drag it to any screen; it stays there and comes back the next time. **Lying** turns it into a low bar, like the taskbar, that sticks to the edge of a screen. To get your prices:
1. Press **Open History**. The trade site opens in your browser, where you have to be logged in
2. On that page press `Ctrl+A`, then `Ctrl+C`
3. Press **Update prices**

The page holds your last 100 sales. An arrow tells when the market is far above or below your last sale. Sales you took in before are not counted twice, and the program keeps them on your computer. It does not load the page by itself, so take it in again after you sold more.

### Play mode and small window (PiP)
<img src="developer/docs/en/play.png" alt="Play mode" width="800">

One page with large letters for a second screen.

<img src="developer/docs/en/pip.png" alt="Small window (PiP)" width="600">

With one screen, use the small window. It stays above the game, can be dragged, faded and resized, and can be locked so that clicks go through to the game.

### Compare builds
<img src="developer/docs/en/compare.png" alt="Your build beside another" width="800">

Keep versions of your own build, for as many characters as you have, and compare them with builds of others: stats, gear, skills and passives.
Takes links from pobb.in, maxroll, pob.codes, poe2db and pastebin, or a PoB code (from poe.ninja, copy the code; the program shows how).

<img src="developer/docs/en/tree.png" alt="Passive tree" width="800">

Drag and zoom the passive tree. Blue is only yours, orange only theirs.

### Convert currency
<img src="developer/docs/en/convert.png" alt="The page that converts currency" width="800">

More → **Convert**, or click "1 Divine" on the Dashboard. One click for the usual pairs (c → dv, dv → ex and so on), and you can pin your own. Type `100c` or `2.5dv` to say what you have. The rates come from real trades and are loaded again every 30 minutes. A chart shows what a divine was worth over 24 hours, 7 or 30 days, and the page tells which currency kept its worth best, measured by what it buys. The rate is also at the top of every page, and you are told when it moves by 10% or more.

### Themes
<img src="developer/docs/en/themes.png" alt="The sheet to choose a theme" width="800">

17 themes with a preview of each: ⚙ → **Theme**. Among them Dracula, Catppuccin, Tokyo Night, Nord, Rosé Pine, Gruvbox, Everforest and Solarized, soft pastels, dark and light. What lies over the game stays dark in all of them.

**Violet black, glowing** has the usual colours with glowing frames, corners and a light that runs around the cards.

The **PoE style** theme has a moving picture behind the cards (torches, sparks, crows). You can use a picture of your own instead; it stays on your computer. The movement can be turned off in ⚙.

### More
- **History**: every map, by day and by farm. Costs can be changed later
- **Export for AI** (in History): copies your farming data with ready questions, to paste into an AI chat, or saves it as a file. No character or account names in it
- **Stash value** (press `Y` on each special tab) and **Ritual items you deferred** (press `Y` after deferring, before closing the window)
- **Death records** (press `Y` on the death summary), **crafting help** and **price forecast**
- **English and Thai**: the program and item names

## Install
1. Press the green **Code → Download ZIP** on this page
2. Right-click the file and choose **Extract All**
3. Double-click `PriceOverlay.exe` and press **OK**

You do not need to install Python. The first time, the program downloads it from python.org into `developer/python`, which needs internet and a little time. Windows 10 or later.
If Windows shows the blue "Windows protected your PC" page, that is because the file has no paid certificate: press **More info → Run anyway**, or open `run.bat` instead.

Set the game to **Windowed Fullscreen**. The first time, the program opens in Thai on a Thai Windows and in English elsewhere. Change it under ⚙ → **Program language** (in Thai: **ภาษาโปรแกรม**), along with the game language, screen and letter size.

## Updates
When there is a new version, a **★ New version** button appears. Press it and it installs by itself. Your records stay (they are in `developer/cache`).

## GGG's rules
The program is built to follow the [third-party rules of Grinding Gear Games](https://www.pathofexile.com/developer/docs):
- **Screen and clipboard:** read once for each key you press, never by itself or on a timer
- **Log file:** the game's `Client.txt` is read for zones, map time, deaths and levels. Chat is not looked at. It stays on your computer
- **Never:** reads game memory, changes game files, presses keys or clicks for you, or fetches data from the trade site (it only opens links in your browser)

GGG does not approve any tool, so nobody can promise there is no risk.

This product isn't affiliated with or endorsed by Grinding Gear Games in any way.

## Good to know
- The live numbers at the right slide away with the small arrow beside them, and the page gets the whole window.
- The clock of a map stops when you do nothing in the game for 3 minutes, and those minutes do not count.
- Tuned and tried mostly with the game in Thai at 3440x1440. With the game in English it is not fully tested
- Prices from poe2scout.com and poe.ninja

## License
MIT License. The copyright notices are in [LICENSE](LICENSE)
