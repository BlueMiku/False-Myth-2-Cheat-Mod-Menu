# Dungeon system (research notes, 2026-11-29)

Source: the patched game's common events (WolfTL dump), read with `tools/evdump.py`. Battles are out of scope here. Everything below is read from the scripts; none of it has been tried in play.

## Two kinds of dungeons
1. **Map dungeons** (the "main" dungeons and the free/replay dungeons): a real map with an action-style exploration layer. Entry event 524, setup 111, main loop 113.
2. **The hidden dungeon** (a tower of floors, up to 100F): events 857 (enter), 866 (per-floor movement), 870 (go down a floor), 871 (start/evaluation), 873/874 (field return, result rating).

Event 115 ("0816") is an old copy of 113; nothing calls it.

## Dungeon table: user database 14 "★ダンジョン設定" (17 entries, 12 named)
Every dungeon is a row. Fields used by the scripts: difficulty, special gimmick, five encounter slots (enemy group ids, field 3-7) + a special encounter (8), return map (9), start map/x/y (12-14), kind (15: 0 = normal, 1 = pocket/free type), clear flag value (16), clear map/x/y (17-19), background (20), battle background (21), **goal kills (22)**, **goal exploration points (23)**, **goal special-enemy kills (24)**, start event (25), battle-BGM switch (26), goal "APB" (29), **purchase price (32)**, required previous dungeon (34), recommended party level (35).

| id | name | diff | start map (x,y) | goals kills/points/special | price | needs |
|---|---|---|---|---|---|---|
| 1 | Pocket Dungeon | 2 | 24 (6,17) | 5/5/1 | 0 | - |
| 2 | Moon-Deceiving Forest | 1 | 57 (8,18) | 3/2/1 | 0 | - |
| 3 | Old Sewer | 2 | 30 (9,21) | 3/3/1 | 20 | - |
| 4 | Rotting Sea | 2 | 60 (6,20) | 5/4/1 | 40 | 1 |
| 5 | Ancient Research Lab Ruins | 3 | 42 (8,24) | 6/5/2 | 60 | 2 |
| 6 | Amda's Grudge Hideout | 4 | 47 (8,22) | 6/5/3 | 80 | 3 |
| 7 | Harvest Forest | 5 | 50 (8,22) | 5/6/3 | 100 | 4 |
| 8 | The Depths of the Mind | 6 | 53 (11,18) | 8/6/4 | 120 | 5 |
| 9 | Harvest Forest (Battlefield) | 6 | 87 (8,20) | 4/4/2 | 0 | - |
| 10 | Student District (Battlefield) | 6 | 92 (11,24) | 4/4/2 | 0 | - |
| 11 | Sebas' Mansion | 8 | 24 (6,17) | 7/8/3 | 200 | 6 |
| 12 | Research Lab Ruins: Deep Area | 7 | 103 (9,22) | 1/1/0 | 200 | - |

## Flow of a map dungeon
1. **524 "dungeon entrance"** (called from the area's entrance event with the dungeon id as argument): fills the party/camera state, reads UDB14 (name, start map/x/y), asks Enter / Leave, sets **V2200001 "潜るダンジョン" = the dungeon id**, sets V2100030 "free dungeon" (1 when replaying a cleared dungeon), plays the entry event, calls 111 and teleports to the start tile, then calls 113.
2. **111 "init"**: zeroes the field state and the run counters (below), picks the light level (UDB14 field 2 gimmick), sets V2200017 "in dungeon".
3. **113 "dungeon system"** (about 2,000 commands) is the loop. It reads the map-chip event id under the player each step (`SetVariableEx 73728` at the player's x,y) and acts on it. The on-screen help says "Move / (Hold) Jump / (Hold longer) Jump Slash". Jumps cost SP from the action gauge ("Not enough SP! (2 required)" and "(5 required)"). Enemies are symbols on the map: touching them starts the battle (event 5), with a first-strike check (V2100020). Position is saved in V2200069 map / V2200070 x / V2200071 y so that **event 3** can teleport back after a battle and save an autosave to slot 103.
4. Tile (chip) meanings: see the chip table below.
5. **60 "dungeon clear"** and **590 "clear presentation"**: compare the live counters to the UDB14 goals; each goal met adds 20 to a rating that is stored in CDB 18 (the free-dungeon record table) when it beats the stored best; then the clear flag / return map from UDB14 is applied.

## Live counters: CDB 0 "アクションゲージ" (one row)
field 0 current action gauge (SP), 1 its maximum, 2-5 skill costs, 6-9 initial costs, 12-15 skill levels, 16-19 backline allowed flags, **20 current kills (討伐数)**, **21 current adventure/exploration points**, **22 current mini-boss kills**, **23 bonus accumulation**. Event 111 zeroes 20-23 at the start of a run. Event 60 compares 20/21/22 with UDB14 fields 22/23/24.

## Free (replay) dungeons
V2100030 = 1 means a replay of a cleared dungeon: V2100029 is the "reserve switch" that event 524 uses to set it. CDB 18 ("★フリーダンジョン用", 12 rows) stores per-dungeon records (field 3 = dungeon id, field 1 = best rating). Events 588 (free dungeon hub), 650 (main dungeon hub), 680 (buy a free dungeon, price = UDB14 field 32).

## The hidden dungeon (floors)
- **V2000054 "現在階層" = current floor** (866 adds 1 each time the player moves to the next floor; 870 handles the descent, party checks, boss floors at 50/60/70/80/90/99 etc.).
- **V2000071 / V2000079 / V2000077 = skip flags for 100F / 70F / 50F** ("到達スキップ"): when set, event 871 starts a new run at floor 70 / 50 / 30 instead of 0. Event 866 sets the 50F and 70F flags when the player first reaches those floors. These are the flags on the cheat menu's "Floor-skip flags" page.
- **V2000064 "評価ポイント" = rating points of the current run**, V2000065 = the value saved at the start; event 874 compares and keeps the best; UDB 60 "ボーナス設定用" holds the reward table (field 1).
- 857 enters, 873 returns to the field and pays the reward (V2000002 Linel), 872 handles defeat.

## Other state
V2100024 dungeon-or-field marker, V2100031 light level (0 or 1; 1 = dark with a mask), V2100027 first-time-in flag, V2200068 "this encounter came from the dungeon", V2000052 "in the hidden dungeon", V2200089 "hunt (討伐) running", V2200017 "in a dungeon" (set to 1 by event 111).

## Why the cheat menu does not open in dungeons (confirmed from the scripts)
The menu's opener (event 500) is a parallel event that only runs while **V2000009 ("movement") = 1**, like the game's own menu key (event 529) and the zoom event (119). **Event 111 sets V2000009 = 0** when a map dungeon starts, and the dungeon loop (113) handles movement itself, so V9 stays 0 for the whole run and every field-only parallel event is off. The ACT management events (43, 61) are parallel on **V2100000 ("attack start") = 1** instead. A dungeon menu therefore needs its own opener: a parallel event conditioned on V2200017 = 1 (in a dungeon), and the menu's close routine must not set V9 = 1 there (it would let the field events run inside the dungeon). BanInput should still freeze the dungeon loop (113 reads input with `InputKey [var, 241]`).

## How tiles are stored (decoded)
Dungeon maps contain **placeholder map events with no commands**. The tile type is the **graphic chip number of the event's page 0** (the first integer of the page; `fm2mod map-dump <map.mps>` prints it as `unk1=`). Page 1 has chip number -1 (invisible) and a self-variable condition, so an event is "used up" (defeated / collected) by switching to page 1. `SetVariableEx [var, 73728, x, y]` returns the event id at a tile, `SetVariableEx [var, 4096, eventId, 20]` returns its chip number (properties 14 and 5 are read too), and self variables of other events are reached through the pointer `1000000 + eventId...` (112 builds it with op 0x2108). Terrain tags of the tile under the hero are read with `SetVariableEx [var, 139264 / 401408, x, y]`; the step logic treats tag 1 (light/dark patch) and tag 40 (treasure tile, calls event 197 to give an equipment) specially.

### Chip numbers (decoded from events 112, 113 and the 80 dungeon maps; confidence in brackets)
Event 112 draws every placeholder event as a picture chosen by its chip number, event 113 reacts to the chip of the tile the hero steps on or jumps to. The step test is `c37 = chip`; the code uses **ranges**: 401-402 (enemy), 419-420 (enemy), 407-408 (scripted event) and **c37 >= 425 means "blocked"** (obstacle).

| chip | what it is |
|---|---|
| 401, 402 | random enemy symbol (402 = group enemy, star icon). Touching it: first-strike check (V2100020), then event 5 starts the battle [certain] |
| 419, 420 | second kind of enemy symbol (419 faces a direction, 420 = the patrolling kind with animation by direction); same battle call with kind 1 [certain] |
| 407, 408 | **scripted event tile** (407 has a star = important / boss). Stepping on it removes the symbol, fades to staging map 28 and sets V2100021 = 110, which auto-runs event 2; event 2 calls the dungeon's next scripted common event from **UDB 16 "☆DEV走破"** (row = dungeon id, columns = the events in order, e.g. Moon-Deceiving Forest 252, 253, 255, 826; Old Sewer 230, 231, 233, 525) and clears the battle state afterwards [likely] |
| 421 | story sub-event tile: if the current map matches a row of **UDB 17 "☆DEVサブイベ管理"** and the DEV progress flag is high enough it calls that row's common event (e.g. Sewer: Close Friends? = event 232 on map 29; Hideout: Captive of Terror = 528 on map 72) [certain] |
| 418 | **exploration point**: +1 to CDB0 field 21, clamped to the goal [certain] |
| 406 / 422 | healing: HP +10% / +15% of max; 422 is the Rotting Sea herb picture [certain] |
| 423 / 410 | damage: HP -8% (never below 1) / -5% (can reach 0); 423 is drawn as a flame on a bridge [certain] |
| 412 | SP refill to max [certain] |
| 405 / 409 | hint sign: event 698 shows a hint box, chosen from a table by the scenario progress (V2000023) [likely] |
| 413 | stairs: sets V2100021 = 102, event 3 teleports to the next floor map from the map settings and re-enters the loop [certain] |
| 414 / 415 | exit: sets V2100021 = 200, event 60 (clear) runs [certain] |
| 417 | light: V2100031 + 1, max 5 [certain] |
| 400, 403, 404, 411, 416, 424 | **inert**: no event tests them (they are drawn by the tileset, not by event 112) and they do not block. They appear on the hidden-dungeon floor maps (Map001, 1_1, 1_2, 1_3), the pocket dungeon and some deep-lab maps; 403 appears on no map [certain that nothing reads them; their pictures are unknown] |
| 425 | rock obstacle (1x1) [certain] |
| 426, 427 | big tree (Rotting Sea) / pillar, 2x2 obstacles [certain] |
| 428 | small rock, 1x1 [certain] |
| 431, 432 | sewer barrels, 1x1 obstacles [certain] |
| 433, 434, 435 / 436, 437, 438 | sewer water flowing right 1-3 / left 1-3: drawn as animated pictures and registered with attribute 18 (the "slippery / current" type; the pushing itself comes from terrain tags 48-117 read in 113) [likely] |
| 439 | sewer pillar, 2x2 obstacle; placed on nearly every dungeon map as a blocker [certain] |
| 440 | "no entry" sign (blocks), 441, 442 Rotting Sea obstacles, 443 big tree 2 (2x2) [certain] |
| 444, 445, 446 | research lab obstacles [certain] |
| 447 | hideout pillar (2x2); 448, 449, 450 hideout objects [certain] |
| 451, 452 | Harvest Forest obstacles; 453 mind-world obstacle [certain] |
| 454, 456 | bridge handrail / bridge rubble (battlefield maps); 455 not drawn (inert marker) [certain] |
| 457, 458 | deep lab obstacles (458 also gets attribute 18) [certain] |
| 429, 430 | 430 appears on sewer and hideout maps and is not drawn: inert marker [certain that nothing reads it] |

Attribute codes registered by event 112 with command 242 `[2, x, y, w, h, kind]`: 16 = obstacle on the 1x1 or 2x2 area, 17 = 1x1 obstacle, 18 = current / slippery tile.

**Dispatcher variable V2100021** ("flag management"): the dungeon loop sets it and auto-run events pick it up (trigger value in brackets): event 3 "dungeon movement / next floor" [102], event 2 "dungeon event display" [110], event 60 "dungeon clear" [200], event 873 "hidden dungeon return to the field" [156]. After each, the loop restarts from its "最初から" label.

**Treasure spots** are not events: the hero steps or jumps onto a tile whose terrain tag is 1 and whose second tag (read with `SetVariableEx [var, 401408, x, y]`) is 40; the sparkle picture plays and `CommonEvent 197 [4, 10100, 512, 384, 5]` gives equipment **5** (a fixed item, "Twin Cult" in the patched game).

**Terrain tags** read by 113 under the hero (`SetVariableEx [var, 335872 ...]`): 48-117 set the push direction and effects for conveyors, wind and water; event 116 maps the tag (read with 532480) to a footstep sound. Event 27 draws the ally portraits, event 75 the skill-cost gauges (CDB0 fields 2-3 and 6-7), event 74 the SP gauge, event 78 the HP gauge, event 698 the hint box.

Special gimmick (UDB14 field 2): 0 none, 1 dark (light mask) in the lab and Sebas' mansion, 2 in the sewer / sea / Amda hideout, 3 battlefield. Event 113 tests it to choose the light level.

## Encounters and enemy choice (events 5 and 113)
Event 5 ("encounter preparation") is called with arguments (kind, ...): kind 0 normal, 1 mini boss, 2+ bosses. It picks up to three enemies into CDB4 "現場戦闘敵側" item 4/5/6 field 8 from the dungeon's five encounter slots (UDB14 fields 3-7, chosen at random) or from the special encounter (field 8) for bosses; UDB11 "★エネミーデーター" fields 28/29 add the second and third enemy; field 36 "drop confirmed" and the treasure flag V2200077 control the drop. Two rare enemies can replace a normal one: **metal rabbit (enemy 28)** with chance V2100032 and **treasure rabbit (enemy 29)** with chance V2100033 (a counter that grows with steps and is reset to 1000 after they appear; the tutorial forces them once at scenario 330 / 415). Battle details are left for the battle-system study.

## Hustle gauge and rating (event 114)
CDB3 item 0 field 20 is the **hustle gauge (0-30)** drawn as "N/30". At 20 / 25 / 30 it gives a boost in V2300001 ("冒険ブースト数値"), shown as "+N%" and used as a multiplier on the AP bonus. Each of the three goals met (kills, exploration points, special kills) adds 20 to the rating shown at the bottom.

## Clear rewards (event 590)
On the exit tile in a normal dungeon, 590 picks a star rating from the three goals, writes it to CDB18 (field 1 = best "max AP bonus value", field 2 = achieved before, field 3 = which dungeon, field 5 = purchasable) when it is a new best, and gives a **reward equipment** with `CALL 197 [4, 30100, 512, 384, equipmentId]` chosen from UDB15 by rarity band (c60/c61 from the dungeon difficulty). UDB14 field 28 holds a fixed "first achievement" equipment.

## The hidden dungeon: runs, rating and perks
Rating points V2000064 are built by event 874: floors reached (floor/2 P), group enemies (5 P each), "insane" bosses (20 P each), arrival bonuses at 30F (+15), 50F (+35), 70F (+50), 90F (+70), and so on. The best result is kept in V2000065 and in **UDB 60 "ボーナス設定用"**, a table of 14 run perks unlocked by the best bonus value: Initial Rinnel +1000 (10), +5000 (35), Rouge battle count +10 (20, twice), Crystal triggers twice (140), all N / R / SR characters added at start (40 / 60 / 80), a UR character at start (100), double Rinnel from battles (80), blue crystal spawn rate up (60), yellow hole spawn rate up (60), initial SP +3 (120), Rinnel can be carried back (140). Each perk switches a variable (V2100051..2100064); the number in brackets is the required bonus value. UDB 57 "◆隠しダンジョン敵グループ" holds the 12 enemy groups (5 normal, 2 strong, 1 "insane").

## Tools
`tools/evdump.py <dump dir> <event id> [--from N --to M] [--all]` prints an event with variable names. `fm2mod map-dump <map.mps> [maxCmds]` prints every map event with position, page chip number (`unk1`), condition bytes and commands. `fm2mod show-event <CommonEvent.dat> <id>` prints raw commands.

## What this makes possible (ideas, untested)
- **Instant goal completion:** write UDB14's goal numbers into CDB 0 fields 20/21/22 and walk to the exit.
- **Full SP / HP:** CDB0 field 0 := field 1; CDB3 item 0 field 0 := field 1.
- **Hustle gauge to 30** (CDB3 item 0 field 20) for the maximum AP boost.
- **Jump to a floor in the hidden dungeon** (V2000054), raise rating points (V2000064), or force perks by setting the V2100051..64 switches.
- **Unlock / buy free dungeons:** CDB18 field 0 (unlocked), field 5 (purchasable), price in UDB14 field 32.
- **No encounters or forced rare enemies:** set V2100032 / V2100033 to force the rabbit encounters (or gate event 5).
- **A dungeon menu page set:** an opener on V2200017 = 1 and a menu mode variable that selects the dungeon pages instead of the field ones.

## Still not decoded
What the inert chips (400, 404, 411, 416, 424) look like (they come from the tileset); the exact push logic of the conveyor terrain tags (48-117); the free-dungeon hub events 588/650/680 in detail; the hint table (UDB 83); the exact rule for how many scripted events each dungeon plays (CDB2 "☆DEVフラグ管理"); battle details (next study).
