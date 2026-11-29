# FM2 cheat menu (opened with F6 since 2026-11-29; earlier builds used Insert) — current state (2026-11-26)

Build: `.\tools\build-mod.ps1 [-Deploy] [-Debug]` → `mod\Data\BasicData\CommonEvent.dat` (built from the pristine unpacked original; `-Deploy` copies it into
`testbed\Data\BasicData`). Source: `tools\fm2mod\fm2mod.cpp` (variant `MENU1`), `evbuilder.hpp`, `warp_targets.inc`.
To undo in the testbed: copy `extracted\Data\BasicData\CommonEvent.dat` over `testbed\Data\BasicData\CommonEvent.dat`.

## Controls
F6 opens (field only) · Up/Down move (wraps) · **Confirm** (Z / pad confirm) use · **Cancel** (X / pad cancel) back (closes from the main page) · Insert closes.
Navigation uses the engine's BASIC input (results 8 up / 2 down / 10 confirm / 11 cancel), which merges keyboard and the game's configured controller buttons, and keeps working under `BanInput 496` (verified). **Opening** with a controller is not done yet: needs real button codes — build with `-PadProbe` to read them (see below).
While open the field is frozen (V2000009=0 + `BanInput 496`); closing waits until X/F6/Z are released.

## Pages
- **Currency & items:** +10000/+100000 AP, +10000/+100000 Linel, +1000/+10000 casino coins (V47), +5 meal tickets (V45), +10 lottery tickets (2300012).
- **Time:** Morning/Midday/Night, ±1 slot, freeze, reset move counter, New day (see `time-system.md`).
- **Unlocks** (set the flag to 1, the value the game itself writes): world-map access (V21), Wechina tour (V46), Linel circle (2200085), assassin display (2200086),
  subjugation challenge (2200090), Jasmine scene unlock (2900031), Wechina scene unlock (2900035).
- **Dungeon floor-skip flags:** 50F (V77), 70F (V79), 100F (V71) = 1; "all off" = 0. The game tests each `== 1` in ★ダンジョン用移動処理.
- **Map zoom:** 100/150/250/300 set V10 *and* turn on a small parallel event (slot 7, runs before the game's field-zoom event) that re-applies the chosen value every frame, because the game resets V10 on area changes (reported by user). "Game default" turns the pinning off and sets 200.
- **Move speed (attempt 3, untested):** the game's walking driver is **event 120** (☆☆キャラチップ移動用): every frame, in its normal branch (V37 is 0 or 1), it reads the 8-way input and issues `Move [-2]` with route `29(n)` = *set move speed* — **3 for straight moves, 2 for diagonals** — so 3 is the game's normal speed, and any speed set once from outside is overwritten the next frame (attempts 1-2 failed for that reason, and attempt 1 also used the wrong target). Now each of those five Move commands is replaced by `if SE == 1 then Move with the chosen speed (straight = SS, diagonal = SS-1) else the original Move`. The page offers 2-8 (3 = normal) and "Back to the game's own speed". Whether the engine caps values above 6 is unknown. **To drop the feature from a build:** `$env:FM2_NO_SPEED=1; .	oolsuild-mod.ps1 -Deploy` (the page, the main-menu row and the event-120 patch all disappear; code stays in `fm2mod.cpp`). Not covered: the second group in event 120 (H-scene states, V37 >= 2, speeds 0/1) and the dungeon system (113/115, speed 6 via a variable target).
- **Warp to map:** 41 targets over 4 pages. Entry coordinates + options are the most common ones used by the game's own Teleport commands to that map.
  The menu closes, then sets WPF=1; an **auto-run** (blocking) event in slot 8 does the work: V11=1, V9=0, `Teleport [-1,x,y,map,opt]`, call event 122; the clock/move counter are saved before and restored after so a warp costs no time.
  (v1 did the Teleport from the menu's *parallel* event and did nothing – user report – so it was moved to an auto-run event, like the game's own map events.)

## Status of each piece
| Piece | Status |
|---|---|
| Insert open/close, freeze, navigation, AP/Linel items, time items | **tested in the testbed** (earlier builds) |
| Paging / sub-menus, new item layout | structure validated offline (balanced if/else blocks, terminators, all variables exist); **not yet run** |
| Lottery tickets | **works** (user) |
| Casino coins, meal tickets | **still need testing** (user hasn't unlocked them yet); labelled "(untested)" in the menu. Casino coin count is a plain counter; meal-ticket semantics (count vs 0/1) unclear |
| Unlock flags | not run; values from the game's own writes. 2900031 (Jasmine) is only ever written 0 in the data → effect unconfirmed |
| Floor-skip flags | not run (area not unlocked on the test save) – by request, to be tested later |
| Map zoom | **works** (user). Reset on area change → fixed with a pinning event, not yet re-tested |
| Warp | v1 (Teleport from a parallel event) did nothing; **v2 (auto-run event) also just closes the menu (user)**. v3 adds on-screen diagnostics: after closing, `FM2 warp queued -> map N` appears at the bottom-left; the warp event replaces it with `FM2 warp event running` and erases both when it finishes. What you see tells where it stops (see NOTES). Remaining risks: arrival state (V9 stays 0 until the destination map's own init sets it, like after a door); debug-room coordinates (12,10) are a guess; dungeon maps deliberately not included |

## Bugs found from user reports
- **Warp target 0 = "none":** the pending-warp variable WP held the map id, and the first target ("Rouge's Room") is map **0**, which the menu treats as "no warp pending" — so picking it closed the menu with no debug text (user screenshots). WP now holds the target index + 1. (fixed in the current build, awaiting re-test)
- **Page-entry cascade:** the confirm dispatch was a series of `if PG == p` blocks; an action that changed the page ("Warp to map >") was followed, in the same frame, by the later pages' blocks, which then saw the new page and ran *its first row*. Entering the warp page therefore warped to row 0 and closed the menu (user: "instantly closes"); entering Currency/Time/Unlocks/Zoom/Speed pages silently ran their first rows too. Fix: dispatch on a snapshot of page and row (C1/C2).
- **Wrong Move target for speed:** -2 is "this event" (the calling map event), **-1 is the hero** (sleep event 520: -2 faces right, -1 faces left = two people facing each other; Teleport also uses -1 for the hero). Speed event now targets -1.

## Left out on purpose
- Lower-route flags V55–V57: they hold route states 0–6, not on/off flags.
- Tutorial skip: the tutorial table lives in the runtime database (CDB), which the menu can't write yet.
- Dungeon/hidden-dungeon maps as warp targets: need dungeon state initialised by the dungeon system.

## Free variables used (global, allocated but unreferenced by the game)
M 2800000 · S 2800005 · LI 2800006 · LU 2800007 · LD 2800008 · LZ 2800009 · LX 2900000 · CL 2900009 · FZ 2900010 · PT 2900013 · PC 2900017 ·
PG 2900021 (page) · WP 2900022 (pending warp) · PS 2900036 (saved main cursor) · T31 2900043 / T22 2900044 (clock saved around a warp).
Event slots used: 6 (time freeze), 500 (opener), 934 (menu), optional debug 82 / 929.

## Controller support (2026-11-26)
- Navigation: engine BASIC input (keyboard + the game's configured controller buttons): up/down/confirm/cancel.
- **Open/close with a controller: hold L3 + R3 (click both sticks).** Pressing it again closes the menu. Insert still works on the keyboard.
- Game pad codes (measured by the user with the probe; code = 300 + bit position in the mask; specific reads `InputKey [var, 4608, code]` work and several buttons can be read at once):

| button | code | mask bit |
|---|---|---|
| L1 | 305 | 32 |
| R1 | 306 | 64 |
| Select/Back | 307 | 128 |
| Start | 308 | 256 |
| L3 | 309 | 512 |
| R3 | 310 | 1024 |
| L3+R3 | 309 (mask 1536) | |

- Select+Start is **not usable**: Steam grabs it (Steam overlay / on-screen keyboard). L3+R3 is not used by the game (the game uses confirm, cancel, sub and a map button that becomes a virtual V key press) and was readable.
- Probe build for finding more codes: `.	oolsuild-mod.ps1 -PadProbe -Deploy`.
- Status: **not yet run in the game** (the code was added after the user's probe readings).

## Warp — arrival problem (round 5)
User: warp now moves the hero but into "eternal darkness"; the hero can walk, but the in-game menu, the cheat menu and Call Heroine are dead (= V9 stays 0).
Findings: event 124 (画面表示コモン) is the arrival routine, started by each map's own "イベント設置処理" event: it draws the black picture 999999, lays out the map's events from DB 18, sets **V9 = 1**, erases the black picture and clears V11. The hero standing in black with a normal HUD = 124 started but never finished. Entry coordinates are fine (`tools/check_warp_bounds.py`: with the 'precise' bit the numbers are half-tile units and all 41 fit their maps).
Changes (untested): the warp event now copies the game's own menu-driven warp (event 556): black fade picture -> staging Teleport to map 28 -> Teleport to the destination (option | 0x20 = fade) -> Move -> V30=0 -> events 122, 584, **582** -> V8=0 -> Wait 1. A **watchdog** (slot 9, parallel while WF=2600001 == 1) forces V9=1, V11=0, V13=1 and erases picture 999999 if V9 is still 0 after 180 frames. `build-mod.ps1 -WarpDebug` adds a top-left readout `V9 V11 V13 V17 V18 WF WC` (appears after the first menu open).

## Warp — round 6 (user: warp works on other maps; Rouge's Room black; stuck inside props)
- Warp to ordinary maps **works** (HUD name updates, field control returns, watchdog idle: WF=0 WC=0).
- "Rouge's Room" was map **0 = the title-screen map** (black). The real Rouge's Room is map **2** (the 50x50 map with the 33 events) — swapped in.
- Stuck in props: the arrival points were the *most common* ones from all Teleports in the data, which for many maps are **story-scene spots** (Nagi's chair, the infirmary bed, ...). `tools/gen_warp_targets.py` now prefers, in order: (1) Teleports inside map events preceded by a door/drawer/step/open sound, (2) map-event Teleports using the fade option 33, (3) any map-event Teleport, (4) common-event Teleports (last resort). Result: 25 door-based, 11 map-fade, 1 map, 4 common (32 Entertainment Area, 48 Amda's Hideout, 51 Forest Depths, 74 Piera's Arcade (2), 97 Inn Interior, 98 Elevator are the least certain).
- If a destination still traps the hero, warp again from the cheat menu (it works while stuck because V9 is 1).

## Round 7 additions (2026-11-26) — untested
- **Warp pages scroll with Left/Right** (basic input 4/6, wraps around). The "Next/Previous page" rows still exist. Left/Right do nothing on other pages except the custom-amount page.
- **Custom amount** (Currency & items -> "Custom amount (add or subtract)"): a signed amount `CA` (V2500000) is edited with Left/Right on the first row by a step `STEP` (V2700000: 1/10/100/1000/10000/100000, cycled with Confirm on the second row; starts at 100). Rows: flip sign, set to 0, then "Add amount to" AP / Linel / lottery tickets / casino coins (untested) / meal tickets (untested). Negative amounts subtract. **Results are clamped at 0** (a variable that goes below 0 is set back to 0) because it is unknown how the game treats a negative AP/Linel.
- Left/Right latches LL 2600004 / LR 2600009. The warp debug readout is OFF in the normal build (`-WarpDebug` brings it back).

## Round 8 fixes (2026-11-26) — untested
- **Stray cursor after Back:** the custom-amount page is opened from the Currency page, but Back/Cancel returned to the *main* page and restored the Currency page's cursor row (8), which doesn't exist on the main page (8 rows, 0-7), so the arrow pointed at nothing. Now Back and Cancel on the custom page return to the **Currency page with the cursor on the "Custom amount" row**; entering the custom page no longer overwrites the saved main-menu cursor (PS).
- **Hold Left/Right on the amount row:** first press acts at once; after ~15 frames it repeats every 3rd frame; after ~60 frames every frame (frame counter HC = V2900020, reset on close). Uses `ifGt` (op 1 = ">") and `%=` (op 0x500). Step size still sets how much each repeat changes.

## Round 9 — Party, items & shop (2026-11-26) — ALL UNTESTED
Main menu -> **Party, items & shop**:
- **Give equipment** (18 pages, 188 items, Left/Right flip pages): each row runs the game's own "obtain equipment" event **197** with the same call the battle-victory/dungeon events use, `CommonEvent [500197, 4, 10100, 512, 384, <equipment id>]` (the 4th argument is the id into UserDB 15 ★装備品管理). The game itself updates the inventory (runtime table CDB 13) and plays the pickup effect. Unknowns: whether the pickup popup waits for a keypress (it uses basic-input confirm), and whether the inventory has a size cap.
- **Love level:** target level 0-10 (Left/Right on the first row), then per character or "all": writes runtime table **CDB 9 "PTキャラステ"** item = character (1 Rouge, 2 Romario, 3 Sylphina, 4 Lillie, 5 Memel, 6 Nagi), field 12 love level = target, field 13 love exp = 0, field 23 "level lock released" = 1. (Event 645 treats level > 9 specially unless the lock is released.) Which of these characters actually use the love system is not verified.
- **Learn all skills:** CDB 5 "party member skills learned / power", field 0 "learned?" = 1 for all 80 entries.
- **Shop: make every perk purchasable:** CDB 6 "Sebas shop owned count", field 1 "purchasable?" = 1 for all 46 named perks (UserDB 33: Max SP +1, Overkiller, Healing Mastery, Equip Slots +1, tomes, fishing perks, lucky cats ...).
- Back/Cancel now go to the page's parent (equipment/love -> Party hub, custom amount -> Currency, others -> main).
- How Database writes are built: `Database [type, item, field, packed, value]`, packed = (7<<16) [type/item/field constants] | (0<<8) [runtime DB, write] | (op<<4); verified against the game's own constant writes (packed 458752). `tools/dbdecode.py <eventId>` prints any event's Database commands readably.
- Not done: **allies** (events 858/860/880 are gacha/bonus-ally flows with their own state; the owned-flag location is not found yet), **fish encyclopedia** (CDB 19; fields written by event 598 not decoded). The scene album is done, see Round 13.

## Casino anti-cheat variable (V2900019 "★カジノ不正防止") — findings
The only reference in the whole data (942 common events + 122 maps) is `SetVariable [2900019, 1800]` in event 566 (load processing). Nothing reads it: no condition, no calculation, no text code, no indirect/range access. 1800 frames = 30 seconds at 60 fps, so it looks like a leftover "after loading a save, casinos are locked for 30 s" timer whose check was removed or never written. Caveat: absence in the event data isn't proof about the engine, and the casino games themselves haven't been run.

## Round 10 — equipment search/filter (2026-11-26) — untested
"Give equipment" is now a hub (Party, items & shop -> Give equipment):
- **Browse everything (by page):** the previous 18-page list (Left/Right flips pages).
- **Filter by type:** Swords 29, Spears 19, Axes & hammers 23, Armor & robes 25, Bows 19, Staves 24, Shields 19, Gauntlets & claws 13, Charms & consumables 13, Gems 4 (from UserDB 15 field 2: types 1,2,3,4,5,9,10,11,8,7+12). Each category is its own run of pages.
- **Find by first letter:** letters that start at least one name, 13 per selection page (Left/Right flips the selection pages), then one run of pages per letter. Names that start with a non-letter go under "#". There is no free-text search (the game has no text-input command usable from here).
- Back/Cancel return to the screen you came from, with the cursor on the row you opened (parentOf table); Left/Right wrap inside the current run of pages (groups table).
- Event 934 grew to ~12,000 commands (event 123 in the game has 5,000+); only the current page's block runs each frame.
- Equipment name cleanup now strips `\f[16]\-[02]`-style text codes (they leaked into a few names before).

## Round 11 — live equipment search (2026-11-26) — works (after the comparison-op fix below)
Door in the equipment hub: **Search by typing (live, keyboard)**. Shows every item at first; each key press filters the list on the fly.
- Keys read each frame by event 937 (`InputKey [var,4352,100+DIK]`): A-Z, 0-9, space, `-`, `'`; Backspace erases one character, Delete clears; max 8 characters (key codes kept in 8 spare variables, count in V2000082, text rebuilt into string var 3000021).
- Event 935 (refresh): scans all 188 names (unrolled). Match = text empty, or "remove every occurrence of the typed text from the lowercase name" changes the name (SetString op 8 on a copy in string var 3000022, then StringCondition !=). Draws the matches in the window starting at OFFS (11 rows per page) as pictures; MC = match count, RC = rows shown.
- Event 936 (give): same scan, runs the pickup event 197 for the match whose rank == GT (= OFFS + cursor + 1).
- Up/Down move in the results, Left/Right flip result pages, Enter / pad A gives, Esc / pad B returns to the hub. Z, X and Space are letters on this page, so the basic confirm/cancel are ignored while a typing key is held (LASTK != 0). Opening the page sets LASTK = 999 so the key that selected the row isn't typed.
- Keyboard only for typing; names are matched case-insensitively (lowercased literals vs. typed lowercase text).
- UNVERIFIED engine assumptions (decoded from samples, never run): SetString op 8 with a string-variable source, StringCondition "!=" encoding, text code `\s[21]`, variable picture numbers on text pictures (used by the game on image pictures).
- Variables: typed chars V2000007/16/19/25/26/49/80/81, count V2000082, LASTK V2100017, MC V2100050, OFFS V2100065, GT V2100069, RC V2200018, strings 3000021/3000022.

### Round 11 fixes (after first test)
- Both reported bugs had one cause: in this engine, VariableCondition op 0 behaves as a STRICT ">" (not "≥"). `K0 >= 1` hid rank 1, and `TN >= n` made the typed text lag one key behind. Op 3 (<=) was confirmed inclusive. New code avoids op 0/1 boundaries: the typed text is rebuilt from the 8 slots (unused = 0), cursor wrapping uses ==, rank test is `K0 > 0`. NOTE: `ifOp(.., 0, ..)` means ">" ; `ifGt` (op 1) is probably ">=" — only used where the difference doesn't matter.

## Round 12 — action feedback toast (2026-11-26) — confirmed working by the user
Every cheat row now shows a line under the help text for ~2.5 s (150 frames): "Done: <row text>" plus the new value where useful (AP / Linel / casino coins / meal tickets / lottery tickets / time slot / freeze state / custom amount / step). Equipment rows and the search "give" show "Done: <id> <name>". Navigation rows (">" / "<" / Next page / Close menu / warp targets) give none. Picture 99917 (PIC_TOAST), timer variable V2200013 (FB); close() erases it. Implemented generically in `toastFor()` in fm2mod.cpp (Row.nofb opts a row out).

## Round 13 — scene album and the publisher full-version patch (2026-11-27)
**Album unlock.** Album screens 825/842 read CDB 31 item n field 0 ("seen", n = 1..45) from the COMMON save slot 101 (`SaveData101.sav`) with command 221 `[var, 101, pointer, 1]`; each scene event writes its flag with command 222 (SaveGame) `[1, 101, 1131000000 + n*100, 0]`. Pointer format: `1,1TT,0000,00` is CDB type TT (`1,0TT` is a user DB type), plus item*100 plus field. The Unlocks page row "Unlock all album scenes (1-45)" emits 45 such commands. Not yet confirmed in play. Backups of the original slot 101: `backup/saves_*` and `Save_MTool`.

**Publisher full-version patch (en 20261119).** An Inno Setup installer (PatchWorker, Python) that checks the stock archives against a manifest, then replaces 22 archives (Back, BasicData, BattlePic, CharaChip, MapData, Picture, face, 16 cv* voice archives), deletes `CG.wolf` and adds `HCG.wolf`. The earlier 20261109 patch does NOT match the current Steam build (26781484). The patch refuses to run while the mod is installed (archives moved), so the order is: uninstall mod -> patch -> install mod. The patcher recognizes both game states by archive SHA256 ("profiles" in package.json) and builds the mod from the installed one; `tools/compat_check.py` compares a patched dump with stock for everything the mod depends on (events 120/122/124/197/556/582 numerically identical, only translation wording differs; all reusable slots blank; no new references to the mod's variables; databases identical; 40 of 41 warp targets still present as teleports). Confirmed in play: menu works and H scenes still show.

**Tools added.** `tools/snapshot-game.ps1` (hash snapshot + diff of a game folder), `tools/compat_check.py`, `tools/make-release.ps1` (patcher zip with no game data).

## Round 14 — heroine mood (2026-11-27) — untested
Party, items & shop -> **Heroine mood**. Runtime table 9 ("PTキャラステ") field 11 "ご機嫌ゲージ" (mood gauge): the game clamps additions at 100 and its HUD (event 646, top-left mood) shows levels at 20 / 40 / 70 / 99, so the range is 0..100. The page edits a target value (V2100013, Left/Right in steps of 10, 0..100; starts at 100 on the first visit via flag V2100014) and writes it to heroines 1-6 (Rouge, Romario, Sylphina, Lillie, Memel, Nagi) or all of them. Not touched: field 15 "今日の気分" (today's mood, values 1..3 in event 586, labels not decoded), field 17 "今日のH気分" and field 16 "連れ出し可能か？" (look like a per-day H counter and its cap, read together in event 645).

## Round 15 — dungeon menu (2026-11-29) — UNTESTED
Inside a map dungeon the movement flag V9 is 0 (event 111), so the field opener never runs. New parallel event **938** is the dungeon opener: active while V2200017 ("in a dungeon") == 1, only when the menu is closed (M == 0), V9 == 0 (the hidden dungeon's floors are walked in field mode and keep the normal menu) and no battle is running (V2100000 == 0). Insert / L3+R3 opens **DUNGEON CHEATS** (the only page in this mode) and sets DM (V2100047) = 1 so closing does not set V9 = 1.
- **Freeze:** the dungeon loop (event 113) reads input itself and BanInput does not stop it, so a pause guard is inserted in front of its step-input read: `label fm2pause; if M == 1 { wait 1; jump fm2pause }`.
- **Rows:** Refill HP and SP (CDB3 item 0 field 0 := field 1; CDB0 field 0 := field 1); Hustle gauge to 30 (CDB3 item 0 field 20); Light level to max (V2100031 = 5); Complete all goals (UDB14 fields 22/23/24 of V2200001 copied into CDB0 fields 20/21/22); Next fight: metal rabbit / treasure rabbit (V2100032 / V2100033 = 5; event 5 rolls random(0..V) - 5 <= 1 when V <= 100, only after scenario 330 / 415). A "Clear the dungeon now" row (goals + V2100021 = 200 after the menu closes, which auto-runs event 60) was tried and removed: it was buggy in play.
- New helpers: `EB::dbRead`, `EB::dbReadUdbItemVar`. Variable added: DM 2100047. The dungeon menu was tested in play by the user (install and use worked).

## Round 17 — battle menu (2026-11-29) — UNTESTED
During a battle the game's state machine is V2100000: 3 = your command phase (event 16 auto-runs), 1 = your actions play (event 43 parallel), 2 = the enemy turn (event 44 parallel). New parallel event **933** (battle opener) runs only while V2100000 == 3 and M == 0: Insert / L3+R3 opens **BATTLE CHEATS** (DM = 1, so closing leaves V9 alone). Event 16 reads input with `InputKey` in four loops (main selection, magic selection, ...) and BanInput does not stop those, so a pause guard (`label fm2bpN; if M == 1 { wait 1; jump fm2bpN }`) is inserted before each one (build throws if the number of reads changes).
- **Rows:** Refill HP and SP (CDB3 item 0 HP := max, CDB0 SP := max); Max morale (CDB3 item 0 field 12 := field 13); Enemy HP to 1 (CDB4 item 0 field 0 := 1); Break gauge to 0 (CDB4 item 0 field 11 := 0, the next hit breaks); Cancel the enemy's anger skill (V2200079 / V2200080 := 0); Cancel all enemy cards (CDB1 item 3 field n := item 4 field n for n = 1..5, so the stun check passes after your next move).

### Round 17b — battle menu in the action phase (2026-11-29) — UNTESTED
First test: the battle menu opened only in the command phase (V2100000 == 3, event 16's selection loops), not while you attack. The attack phase is V2100000 == 1: the parallel events 17 (partner), 18 (leader), 80 (backline) and 92 (change) read the keys every frame (`InputKey` with 16 / 32 / 64 / V) and 43 advances the timers and moves the state on to the enemy turn (2). Changes: a second opener, **slot 592**, parallel while V2100000 == 1 (slot 933 keeps V2100000 == 3); and **`if M == 1 { break event }`** inserted at the very start of events 17, 18, 80, 92 and 43, so while the menu is open no key reaches the action handlers and the phase cannot end. Animations already running finish, then the battle waits. The enemy turn (V2100000 == 2) still has no opener.

## Opener key changed to F6 (2026-11-29)
The keyboard opener / closer is now **F6** (specific key read `[var, 4352, 164]`, Wolf code 100 + DirectInput scancode 0x40) instead of Insert, in all four openers (field 500, dungeon 938, battle 933 / 592) and in the menu's close check. Reason: F6 is not read by any game event (the game only reads codes 101 and 147) and, from the Wolf documentation, not used by the engine (F2 error event / clipboard, F3 debug window, F4 window size, F5 frame skip, F7 picture list, F8 info, F9 variable list, F10 pause, F11 data reload, F12 reset). Steam's overlay screenshot key is F12. The controller combo L3 + R3 is unchanged.

## Round 17c — controller confirm in battle (2026-11-29) — UNTESTED
Test report: in a battle the controller could move the cursor but not activate rows (keyboard was fine). Cause: event 923 ("戦闘用ジョイコン配置", battle joycon layout, called from the battle menu and the result events) rewrites the gamepad button assignments sys9000055 / 56 / 57 (OK / cancel / sub) from the values saved in slot 101: the player's saved SUB button becomes OK, so the usual OK button no longer produces the basic-input confirm (10). Fix: a menu opened by the battle openers sets DM = 2 (field 0 / dungeon 1), and in that mode the menu loop also reads the gamepad face buttons directly (`InputKey [var, 4608, 301]` = A -> confirm, `302` = B -> cancel; pad codes follow the earlier probe: L1 305, R1 306, Select 307, Start 308, L3 309, R3 310, so XInput order A, B, X, Y = 301-304). The close routine now also waits for A / B to be released before handing control back to the battle. finalize sets V9 = 1 only when DM == 0.

## Round 17d — controller layout fix and casting gauge (2026-11-29) — UNTESTED
Test report (DualShock, the game's "JRPG" pad layout with circle = confirm, cross = back): in a battle both buttons closed the menu. Cause: the 17c fix mapped pad B (302 = circle) to cancel. In a battle only the OK assignment is swapped (event 923); the saved cancel button still produces the basic cancel (11), so cross already closed the menu correctly and circle was the one that needed to confirm. Now, in a battle-opened menu (DM == 2), the basic input is used as is and, only when it reported nothing (C0 == 0), a held pad A (301) or pad B (302) counts as confirm. Whichever of the two the player set as "back" arrives as a basic cancel first, so this works for both layouts. The close routine still waits for A / B to be released.

New battle row **Casting gauge to max (150%)**: the bottom-right gauge is CDB3 item 0 field 16 ("現在魔法％割合"), which event 73 recomputes every frame as morale (field 12) * 100 / max morale (field 13), capped at 150. The row makes sure max morale is non-zero (sets 100 when it is 0, since it can be 0 outside a chant), writes morale = max * 3 / 2 and sets field 16 := 150 at once.

### Round 17e — separate HP and SP refill in battle (2026-11-29)
The battle page's "Refill HP and SP" row is now two rows, "Refill HP" (CDB3 item 0 field 0 := field 1) and "Refill SP" (CDB0 field 0 := field 1). The dungeon page was split the same way afterwards.

## Round 18 — AP and Linel gain multipliers (2026-11-29) — UNTESTED
Every won battle pays through **event 196** ("戦闘金リネル習得"), called by the victory events 4 and 569 as `CALL 196(2, linel, ap)`, so c0 = Linel and c1 = AP; it adds them to V2000002 / V2000001 (the hidden-dungeon branch too) and draws the result digits. The generator inserts two commands at the start of event 196: `if APM != 0 { c1 *= APM }` and `if LNM != 0 { c0 *= LNM }`, so both the payout and the on-screen numbers are multiplied. Variables: APM = V2100039, LNM = V2100042 (spare 1, unreferenced by the game, 0 = never set = normal).
- **Page REWARD MULTIPLIERS** (REWARD_PG): rows "AP gain: xN" and "Linel gain: xN" (Left / Right on the row, 1 to 20; the page sets 0 to 1 when opened), Back. Reached from the main page ("Reward multipliers (AP, Linel)") and from the battle page; Back / cancel returns to whichever page opened it (DM == 2 means battle).
- Not covered: AP / Linel from other sources (dungeon exit reward, minigames, shops, events). Only battle wins are multiplied. The values are stored in the save like any other game variable.

### Round 18b — multipliers in half steps (2026-11-29) — UNTESTED
The multipliers now go in steps of 0.5 from x1 to x5. APM / LNM count half steps (2 = x1.0, 3 = x1.5 ... 10 = x5.0, 0 = never set = normal); event 196 does `c1 *= APM; c1 /= 2` (and `c0` for Linel), so odd values round down on the payout. The page clamps both to 2..10 when it opens, and draw() prints the row text per value (a chain of 9 conditions per row), because the engine can only print whole numbers.

### Round 18c — multiplied AP on the results screen (2026-11-29) — UNTESTED
Test report: the AP and Linel actually gained were multiplied, but the results screen still showed the base AP. The "AP Gain" number is a text picture (`\cself[12]`, picture 1530) drawn by the victory events 4 and 569 after `c12 += c16` (the bonus percentages) and before `CALL 196(2, linel, c12)`, so a multiplier inside event 196 came too late for the display. The AP multiplier now sits in events 4 and 569 right after `c12 += c16` (`if APM != 0 { c12 *= APM; c12 /= 2 }`; the generator throws if that command is not found exactly once), so the picture and the payout both use the multiplied value, and event 196 keeps only the Linel multiplier. The Linel gems ("RINNEL" row) are drawn inside event 196 from the digits of c0 after the Linel multiplier, so they already reflect it. "Basic AP" and the bonus lines stay base values on purpose. tools/compat_check.py now also compares events 4, 569 and 196.

## Round 19 — treasure chest cheats (2026-11-29) — UNTESTED
How the game decides the chest after a win (events 4 and 569): (1) the overkill number V2200072 (event 66: min(999, -HP * 200 / max HP) at the killing blow) must beat a random 1..100, else no chest; it is not used for anything else. (2) The chest TYPE c50 (1 / 2 / 3, the three chest pictures) comes from the enemy: a fixed-drop equipment gives its own rarity; enemy category 5 = chest 2 (5 % chest 3; difficulty <= 3 caps at 2), category 4 = chest 3 (first kill: fixed item 87), category 2 = chest 1 (20 % chest 2), others = chest 1 (5 % chest 2). (3) The chest type sets thresholds c62 / c63 / c64 (per mille) for the rarity of the item: chest 1 -> rarity 1 (+5 % rarity 2), chest 2 -> rarity 2 (+1 % rarity 3, none at difficulty <= 3), chest 3 -> rarity 3 (+5 % rarity 4; capped by difficulty); difficulty 1 zeroes all. The item is then drawn from the equipment with the rank range of the dungeon difficulty (1: 1, 2: 1-2, 3: 2-3, 4: 3-4, 5: 4-5, 6+: 5-7) and that rarity.
Two battle-page toggles (the row text shows ON / OFF): **Guaranteed treasure chest** (CHF = V2100049): before `CALL 117` in events 4 / 569, `if CHF != 0 { V2200072 = 999 }`, so the roll always succeeds and the screen shows 999 %. **Best chest rarity** (CHR = V2400015): `if CHR != 0 { c50 = 3 }` in front of the threshold block (the best chest type) and `if CHR != 0 and c51 != 1 { c62 = 1000 }` in front of the first rarity roll (`c67 = random 1..1000`), so the game's top-rarity roll always succeeds; the game's own difficulty caps still apply, difficulty 1 is left alone, and enemies with a fixed drop keep their item. Both stay on until toggled off and are stored in the save. The generator throws if the anchors in 4 / 569 are not found.

## Round 19b - fix: "Best chest rarity" crashed with "DB operation: data number is negative" (CommonEv 4 line 690)

Cause: the first version forced the rarity roll (`c62 = 1000`). Event 4 picks its item pool by EXACT rarity (`IF c70 == rarity`, condition op 2 is "="), and the rank range of each difficulty only contains some rarities (rank 1: r1; 2: r1-2; 3: r1-2; 4: r1-3; 5: r1, r3; 6: r2-3; 7: r4). Rarity 3/4 at difficulty 2-3 gave an EMPTY pool (c53 = -1, c65 = -1, read of row -1). Event 569 (reject-and-retry design) would have looped forever.
Fix: the toggle now picks the best rarity the difficulty can contain: difficulty 2-3 -> 2, 4-5 -> 3, 6+ -> 4 (difficulty 1 untouched). Event 4: `c70` is set right before the `c50 == 3` block; event 569: thresholds c62/c63/c64 are set so only that rarity is accepted. Chest type 3 is forced only above difficulty 3 (the game caps it at 2 below that).

## Round 19c - "Best chest rarity" now also shows the top chest sprite

The chest picture is chosen by c50 (1 wooden, 2, 3 best), which the game caps at 2 below difficulty 4 (and fixed-drop enemies with c75 = 1 keep that cap, because type 3 + c75 selects rank 5-7 items). The toggle now forces c50 = 3 at every difficulty (c50 is only used for graphics after the patch point).
