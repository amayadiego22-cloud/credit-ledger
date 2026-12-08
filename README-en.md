# Credit Ledger — 0.22.28

[Español](README.md) · [Downloads](https://github.com/amayadiego22-cloud/credit-ledger/releases) · [WGMods](https://wgmods.net/8056/) · [Build guide](docs/BUILD.md)

Version **0.22.28** shows the battle tally in the circle, the expanded widget and the details header, even when browsing history. The tally and its meter update at separate rates to reduce interface work.

Version **0.22.27** animates the battle result when the balance also includes other credits. Income and expense amounts count up on the garage widget.

Version **0.22.26** waits until the garage has been visible for three seconds before animating credits. The count resumes when you return to the garage.

Version **0.22.25** records credits from the Reserve Stock, Advent Calendar, Gift Terminal and Holiday Boxes. The goal follows the actual balance, and the calendar includes identified payouts in daily totals.

Version **0.22.24** holds your previous goal progress while WoT shows battle results, rewards, or other windows that cover the widget. The count starts once the garage has been clear for one second. If another window opens during the count, it pauses and resumes once the widget is visible again.

The goal celebration pulses a small accent on the ring or green check mark every two seconds until you dismiss it.

In **Daily history**, the calendar shows net battle credits by server day. Select a date with recorded battles to see the breakdown by mode or vehicle, including the current day.

Version **0.22.23** refreshes the headers and credit progress layout in the expanded widget and details panel. The bar and ring update on animation frames, with a brief pause between earnings and expenses.

Version **0.22.22** animates battle earnings and expenses when you return to the garage. The green goal celebration pulses every two seconds until you click the widget. Drag any corner to resize the expanded widget or the details panel independently.

Version **0.22.21** fixes the “compression not supported” startup error on **World of Tanks 2.4.2.1**. The .wotmod uses uncompressed ZIP entries, and the installer recognizes Steam libraries and the regional game folder.

Version **0.22.20** added **World of Tanks 2.4.2.1** support in the source. A local build used an unsupported compression method; use version 0.22.21 or newer.

Version **0.22.19** adds compatibility with **World of Tanks 2.4.2.0**. Existing records keep their original client version. Live verification on 2.4.2.0 is pending.

Version **0.22.18** identifies **Black Signal** with its Spanish/English name and native event icon in filters, battle details and daily history. It uses native battle bonus111, keeping it separate from Dark Tower despite an overlapping number in the client's separate GUI enum. It also identifies **Steel Hunter · Platoon** (native bonus30).

Already recorded battles gain the correct display labels without rewriting their financial values. Black Signal's zero ammunition expense comes from the native financial report; no per-shot price is subtracted. Complete native per-vehicle breakdowns and vehicle filters remain available without duplicating battle totals. This update retains the garage interface only, with no in-battle widget.

Version **0.22.17** removes the in-battle widget and live expense observers. It retains the garage widget, matchmaking visibility, goals, history and final Frontline per-vehicle breakdown. Earnings, repairs, consumables and reserve bonuses remain available after battle using the native financial result.

Version **0.22.15** adds final per-vehicle earnings for Frontline: gross earnings, repairs, ammunition, consumables, reserve bonuses and profit or loss. Native vehicle amounts must reconcile with the battle total. Vehicle filters and daily history use each vehicle's share without duplicating the battle. Older results without this breakdown remain explicitly unavailable.

Version **0.22.14** extended matchmaking visibility to native event queues (Halloween and Last Stand), Topography and Steel Hunter tournaments, alongside the common queue used by Random Battles and Onslaught and the Strongholds queue. It recognizes native queue classes and subclasses without initializing inactive event modes. Canceling a search preserves the widget position, state and goal. The garage widget hides when entering battle and on other garage pages.

Version **0.22.13** starts an editable **100,000 additional-credit goal** from the synced account balance for new accounts and each new history/server-day period. Existing positive goals and progress are preserved. Empty zero goals left by earlier resets are initialized; explicitly entering 0 still disables the goal for the current period. The widget remains visible while matchmaking. This fix still needs visual confirmation in the game.

Version **0.22.12** keeps the widget visible while matchmaking, including native battle and Strongholds queues. Canceling the search preserves the widget state, position, goal and history. It hides when entering battle and remains hidden in the tech tree, Service Record and other pages. This fix still needs visual confirmation in the game.

The entire circle highlights on hover, including its outer edge. Click anywhere on the disk to expand, or drag the Move handle to reposition it. Highlighting does not change the actual goal percentage.

Version 0.22.11 applies the approved goal circle: a thicker green ring, percentage, target amount and “Goal” label inside a 112 × 112 px disk. The transparent window includes a “Move” handle that appears on hover or keyboard navigation and remains visible while dragging. Click the center to expand. New accounts start with a **100,000 additional-credit goal** based on their synced balance. Existing saved goals, including disabled goals, remain unchanged. Starting with 0.22.13, history resets start an editable 100,000-credit goal. Progress bars are thicker and green. The player confirmed the circle and full hover highlight in the game on 0.22.11. This release has no beta label and includes the installer inside the ZIP.

Release 0.22.8 gives the mod and installer a shared 8pt layout: 8/16/24/32px spacing, aligned cards, clearer controls and a less crowded widget. Goals, history and financial calculations are preserved. Validation passed 432 Python tests, 117 rendered UI checks and 32 installer tests. The player subsequently confirmed the 0.22.11 circle in the game; the live confirmations below refer to earlier releases.

For **Wargaming World of Tanks PC in Americas (NA), Europe (EU) and Asia (ASIA)**. The installer supports clients **2.4.2.1, 2.4.2.0, 2.4.1.1 and 2.4.1.0**, including Steam installations.

The widget and details hide when you open the tech tree, Service Record or another garage page, then return when you go back to the garage. Earlier live accounting checks used 2.4.1.0 in NA, EU and ASIA. The garage visibility check used 2.4.1.1.

The minimized state and saved positions are retained. Accounting continues while other pages are open; navigating never resets your goal or history.

Credit Ledger tracks your battle income, expenses and profit or loss after costs. A movable garage widget shows your credit goal; **View details** opens the full breakdown. The mod reads native battle results and your synchronized account balance. It does not change your actual credits.

**Daily battle history** now has a clear gold **[+] / [−]** control. **+** expands the history and **−** collapses it; the whole header is clickable and keyboard accessible.

Mode icons are larger: 40 pixels in filters and selected battle details, and 24 pixels alongside each battle in the history list. The five-battle viewport, wheel scrolling and scrollbar are preserved for current and archived days.

Native modes 14 and 15 are now identified as **Tournament Battle** and **Clan Tournament**, using the client's special-battle emblem. Their names update in current filters, individual battle details and daily history, including existing records. Amounts and battle identities are preserved.

## Choose your language

The interface starts in **Spanish**. Open **Ver detalles**, then select **English** beside the button that returns to the widget. The entire interface switches immediately, without restarting the game, and your preference is saved for future sessions. Select **Español** to switch back.

English uses comma separators for credit amounts, such as **1,000,000**, and a decimal point for percentages, such as **45.5%**. Spanish uses **1.000.000** and **45,5 %**. The underlying amounts do not change. Vehicle and mission names follow the language supplied by your game client.

Changing the language preserves your goal, unsaved goal amount, filters, selected battle, history and account balance. If saving the preference fails, the interface reports the problem and lets you retry.

## Goals and daily results

Your goal is the number of **additional credits** you want to earn. For example, starting at 22,000,000 credits with a 3,000,000 goal means you begin at 0% and finish at 25,000,000.

- Updating the goal amount keeps your original starting balance and accumulated progress.
- Enter **0** to turn the goal off. Your progress reference remains available during the same tracking period.
- Use the separate goal reset button to start a new goal from your current balance without clearing battles.
- The arrows change the goal by 100,000 credits. You can also type an amount.

The widget stays available in the garage. Its corner circle minimizes it to a live progress ring; click anywhere on the disk to restore it, or use the hover-only Move handle to reposition it. Drag the expanded widget by its header. It is hidden during battles. Clicks outside the panel remain available to the garage.

The widget uses the game's final battle report to show earnings in green, expenses in red and then the net result. In the compact view, the amount appears above the ring so the percentage stays legible. Progress follows the count when the battle amounts reconcile with the account balance. If other transactions occurred, the widget shows the real goal progress alongside the battle result.

When you reach a new goal, the green **“Goal reached! Well done!”** celebration appears in the circle, expanded widget or details panel. It waits for the garage to finish loading, then pulses every two seconds until you click the view. With reduced motion, the message stays visible without animation.

Drag any corner of the expanded widget or details panel to resize it. Hover over the reset icon to reveal **“Reset size”**.

The battle breakdown can be filtered by **game mode and vehicle**. Each battle shows the tank's native image, name and tier, its mode, gross income, expenses and final profit or loss. Positive values are green, negative values red and zero neutral. Tank comparison rankings are not included.

Personal and clan reserve bonuses appear as separate breakdown rows. They are **already included in gross income** and are never added twice. A dash means an older captured result does not contain that optional detail; its known income and expenses remain available. An actual zero is displayed as zero.

## Daily battle history

At each new **server game day**, current battle statistics restart at zero and a new editable 100,000-credit goal starts at 0%. The new tracking period uses your current synchronized balance. This is built in and does not require choosing a local reset time. Reconnecting during the same server day does not reset the period again.

The manual history reset button remains available with confirmation. It resets the current period and starts a new editable 100,000-credit goal from the current balance while preserving your real account balance and captured evidence.

**Daily battle history** is collapsed at the bottom of the details panel. Open it to select an earlier recorded day, then filter by game mode or tank. Browsing earlier days does not change today's goal or statistics. Additional identified rewards are shown separately for the whole day because they cannot safely be assigned to a specific tank or mode.

The archive contains **only results captured by the mod**, not a download of your account's entire history. Each selection displays its latest 100 battles, with five complete rows before scrolling. Totals include every recorded battle in that selection. Older captured days are retained.

## Missions and account balance

Identified mission rewards and other credits are tracked using native receipts. Rewards already included in a battle are annotated without being counted twice. Purchases, sales and other movements without an identified receipt appear as other account movements. Goals follow the real change in your synchronized balance, including those movements.

## Installation and updates

Close the game, extract the ZIP to a separate folder and open `CreditLedger-Setup-0.22.28.exe`. The installer detects the active client version, installs one copy and removes Credit Ledger from older client folders. It deletes those folders only when empty, keeping other files and your data.

For manual installation on **WoT 2.4.2.1**, copy the package from the ZIP to this path.

```text
<GAME_FOLDER>\mods\2.4.2.1\local.credit_ledger.wotmod
```

If your client still uses **2.4.1.0**, **2.4.1.1** or **2.4.2.0**, use the included installer. Keep one copy of the mod in the active client folder. Account data is stored under `mods\configs\credit_ledger` and captures under `captures\<REALM>\<account>`. Daily resets follow the connected server's game day.

Download updates from the official portal listing. The public player ZIP contains no account data, external updater, service or scheduled task. To uninstall, remove only the `.wotmod` while the game is closed; local data is retained. Local development uses a separate windowless update helper, which is not part of the public package.

The mod source is original. The build compiles the Python code with the installed client's Python 2.7 DLL. The interface switches between Spanish and English without a restart.
