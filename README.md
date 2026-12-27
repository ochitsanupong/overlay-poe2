<p align="center"><img src="developer/docs/logo.png" alt="Overlay By CO2 Dev" width="640"></p>

<p align="center"><a href="README.th.md">ภาษาไทย</a> · <b>English</b></p>

# Overlay POE2 By CO2 Dev

> [!CAUTION]
> **This program is built to follow GGG's rules for third-party tools.** One key press reads the screen once, never by itself.<br>
> GGG's rule: *"Reading from the screen or clipboard may only be performed once per manual key press."*<br>
> Reference: [Path of Exile Developer Docs, API Policies and Third-Party Requirements](https://www.pathofexile.com/developer/docs) · [Terms of Use](https://www.pathofexile.com/legal/terms-of-use-and-privacy-policy)
>
> **Update to 2026.12.27.32 or later.** Older versions read the screen all the time, which breaks this rule. GGG does not approve any tool, so use it at your own risk. [How we follow each rule](#gggs-rules)

A companion for Path of Exile 2 on Windows: shows prices on top of the game and keeps your farming records. The program speaks English and Thai.

[Install](#install) · [Updates](#updates) · [GGG's rules](#gggs-rules) · [Good to know](#good-to-know)

## What it does
Numbers and names in the pictures are samples

### Prices on items in the game
<img src="developer/docs/bag.jpg" alt="Prices on items in the inventory" width="420">

- Press `i`: the inventory opens and its prices appear
- Press `Y`: reads what is open once: Ritual Favours, special Stash tabs, the Expedition rune book, Currency Exchange

**One key press reads the screen once**, as GGG's rules ask. After moving items or changing tabs, press `Y` again. Prices go away with `Esc` or `Space`, when you walk off, or after a minute. Both keys can be changed in ⚙.

Prices are in d / c / ex, or coin pictures. `Shift+F6` hides them; your loot is still recorded when you press `i`.

### Price advice when you list an item
<img src="developer/docs/en/sell.jpg" alt="Price card for the item being listed" width="560">

Open the listing window in the game and press `Y`: a card shows the market price, what to list at, and a price to sell fast. For items of 1 slot. It only advises and never types for you.

### Rolls and prices of an item
Point at an item and hold `Ctrl+Alt+C`: a card in the game shows how well a unique rolled, or the tiers of a rare. Press `F8` for similar ones on the trade site.

### Dashboard
<img src="developer/docs/en/dashboard.png" alt="Dashboard" width="800">

Profit today, a 14-day chart, which farm pays for you and your best loot. It records from game start to game end; just press `i` when the program says so.

### Prepare a farm
<img src="developer/docs/en/shopping.png" alt="Shopping page" width="800">

Choose a farm, a cheap / medium / expensive set and how many maps. It shows what to buy, how many, how long each lasts and what it costs per map, with trade links that already have the filters and a short guide.

<img src="developer/docs/en/piles.png" alt="Typing a price for each pile" width="480">

Press a price and type what you paid for each pile. The program works out the price of one and the cost per map.

### Tablet prices
<img src="developer/docs/en/tablets.png" alt="Prices of all tablets" width="800">

Every type as Normal / Magic / Rare: "Tablet prices" in the Farm page.

### Play mode and small window (PiP)
<img src="developer/docs/en/play.png" alt="Play mode" width="800">

One page with large letters for a second screen.

<img src="developer/docs/en/pip.png" alt="Small window (PiP)" width="600">

With one screen, use the small window. It stays above the game, can be dragged, faded and resized, and can be locked so that clicks go through to the game.

### Compare builds
<img src="developer/docs/en/compare.png" alt="Your build beside another" width="800">

Keep versions of your own build and compare them with builds of others: stats, gear, skills and passives.
Takes links from pobb.in, maxroll, pob.codes, poe2db and pastebin, or a PoB code (from poe.ninja, copy the code; the program shows how).

<img src="developer/docs/en/tree.png" alt="Passive tree" width="800">

Drag and zoom the passive tree. Blue is only yours, orange only theirs.

### More
- **History**: every map, by day and by farm. Costs can be changed later
- **Stash value** and **Ritual items you deferred**
- **Death records** (press `Y` on the death summary), **crafting help** and **price forecast**
- **Hotkeys**: change them in ⚙, also for small keyboards without F keys, or use side mouse buttons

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

GGG does not approve any tool, so nobody can promise there is no risk. Versions before 2026.12.27.32 read the screen continuously, which the rules do not allow: please update.

This product isn't affiliated with or endorsed by Grinding Gear Games in any way.

## Good to know
- Tuned and tried mostly with the game in Thai at 3440x1440. With the game in English it is not fully tested
- Prices from poe2scout.com and poe.ninja

## License
MIT License. The copyright notices are in [LICENSE](LICENSE)
