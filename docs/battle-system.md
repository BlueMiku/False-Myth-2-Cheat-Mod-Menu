# Battle system (research notes, 2026-11-29)

Source: the patched game's common events (WolfTL dump) read with `tools/evdump.py`, plus the database tables. Everything is read from the scripts; none of it is tested in play. This is a first pass: the architecture, the data model and the rules that matter for cheats are decoded, the exact damage formula is only outlined.

## Shape of the system
A **turn-based** battle on a side-view field with real-time presentation. Each round the player picks commands for the leader and the partner; then the enemy plays a **hand of cards** (1 to 5 actions). The dungeon (map or hidden) and the field both start battles through **event 5** ("encounter preparation") and **event 19** ("battle start").

| event | role |
|---|---|
| 5 | encounter preparation: chooses the enemies (see the dungeon notes), resets the battle state |
| 19 | battle start: backgrounds, positions, assigns allies and enemies (events 20-25) |
| 16 (and 98, "0802" old copy) | **battle menu / player turn** (about 2,000 commands): command choice, magic selection, rest, cut-ins |
| 43, 61 | parallel timers ("ACT management"): elapsed time, dual/chain detection, effect picture numbers |
| 28, 35, 36 / 37, 40, 42 / 88-90 / 107-109 ... | the leader's Blast / Burst / Trick attacks and one set per partner (Romario, Lin, Memel, Rick, Rita, Marika, Massimo, Tubat, Ludira ...) |
| 56, 58, 105 | Protect (partner / leader / partner change) |
| 34 | **attack calculation** (about 1,600 commands) for both sides |
| 44 | enemy turn start (about 1,100 commands): runs the enemy's card hand |
| 53, 54 | enemy next-action decision, action-obstruction calculation |
| 45, 50, 59, 132-205 ... | one "normal" / "special" action event per enemy type (they call 34) |
| 33, 49, 55, 62, 63, 64, 66, 74, 78 | presentation: enemy / ally damage, HIT HP numbers, heal numbers, break gauges, enemy HP, SP gauge, party HP |
| 4, 12, 569, 760, 855, 788/829 | victory (normal, enemy continues, new version, enemy swap, hidden dungeon, boss challenge) |
| 708, 843-845 | result screen (very large, UI only) |
| 831, 875, 872 | defeat (battle, field, hidden dungeon) |
| 200, 828 | battle forcibly ended / forced draw |

## Data model (all runtime tables are CDB, templates are UDB)
- **CDB 3 "現場戦闘キャラ" (20 rows)**: allies in battle. **Item 0 is the whole party**: field 0 HP, 1 max HP, 2 SP, 3 max SP, 12 morale (士気), 13 max morale, 14 / 15 chant power, 16 current magic %, **17 Rinnel circle (damage %)**, 18 / 19 change power, 20 / 21 hustle. **Items 3 to 7 are the slots** (3 leader, 4 partner, 5 extra, 6 / 7 backline): field 7 = character number, 8 / 9 start position, 4 / 5 / 6 base attack / defense / agility, 10 / 11 break gauge. HP is pooled in item 0; traps and attacks write item 0.
- **CDB 4 "現場戦闘敵側" (20 rows)**: **item 4 / 5 / 6 are the three enemy slots** (field 8 = enemy id, 9 / 10 position); **item 0 is the enemy currently fighting**: field 0 HP, 1 max HP, 2 SP, 3 max SP, 4 base attack, 5 base defense, 6 base agility, 7 break gauge max, 11 break gauge. Events 23 / 24 / 25 ("enemy assign 1 / 2 / 3") copy the slot's enemy into item 0 (HP and max HP from UDB 12 field 0, times the hidden-dungeon multiplier V2000053 when inside the hidden dungeon, and times 150 / 100 in some cases). Enemies therefore fight **one at a time**; the second and third slot take over when the first falls (event 760, UDB 11 fields 28 / 29 "second / third enemy").
- **CDB 0 "アクションゲージ"** (one row): the SP gauge. field 0 current, 1 max, **2 / 3 / 4 / 5 cost of Blast / Burst / Trick / Protect**, 6-9 their initial costs, 12-15 skill levels, 16-19 "backline may Blast / Burst / Trick / Protect", 20-23 dungeon counters (see the dungeon notes).
- **CDB 1 "敵手札ターン管理"** (7 rows): the enemy's card hand for the turn (item 1 to 6 = card slots; item 2 = card type, item 1 = card number, item 5 = card state).
- **CDB 5 "★PTメンバー技習得、威力管理"** (80 rows): field 0 = skill learned flag (the cheat menu's "Learn all skills" writes 1 here).
- **UDB 8 "PTメンバー技表"** (80): the party's skills. field 1 kind (**1 Burst, 2 Blast, 3 Trick, 4 Protect**), 2 power multiplier (%), 3 rate-up %, 4 interference success %, 5 HP-recovery %, 6 impact, 7 common event to call, 8 defense-up %, 9 impact %, 10-12 magic circle / chant, 13 skill level, 14 power-up destination (next skill id), 15 quick-table rating, 16 assassination use. Examples: Rouge Burst 150 %, Blast 100 % (+20 rate), Trick 70 % (75 % interference); Sylphina Fire 1 500 % and Fire 2 2000 %; Nagi Fire 1 25000 %.
- **UDB 13 "敵メンバー技表"** (100): enemy skills, same layout (without the quick-table fields).
- **UDB 11 "★エネミーデーター"** (150): graphics and animation ranges, special-move event ids (22-25 Burst / Blast / Trick / Protect, 27 escape), 28 / 29 second / third enemy, 30 post-battle event, 33 / 34 anger gauge present / max, 35 turn limit, **36 "drop confirmed" equipment**, 37 background override, 38 consecutive-battle flag, 39 SP fixed.
- **UDB 12 "エネミーステータス"** (200): **max HP (0), attack (1), defense (2), hand size (3), enemy type (4), posture (5), max hand (6), special rate (7), trick rate (8), heal rate (9), special kinds (10-12), anger max (13) and auto rise (14), impact rate (15), break tolerance (16), "super tough" (17), condition (18), TR HP ratio (19), EXP (20), dropped Rinnel (21), dropped money (22), escape rate (23)**. Examples: enemy 1 = 500 HP, ATK 30, DEF 20, 50 EXP; enemy 28 (metal rabbit) = 3,500 HP, DEF -1000, 10,000 EXP; enemy 3 (tutorial boss) = 30,000 HP.
- **UDB 10 "パーティメンバー"** (31): per character: battle graphics, the **Burst / Blast / Trick / Protect common events (fields 12-15)**, 45 rarity, 46 join-add count, voice settings.
- **UDB 51 "★敵怒りバフ種類"** (10): anger-skill buffs (name, description, grace turns, icon). UDB 52 / 53: boss challenge.

## A round, as the scripts do it
1. Event 19 sets the stage, assigns allies (CDB3 items 3 to 7 from the party) and enemies (CDB4 items 4 to 6), and shows the gauges (events 26, 27, 63, 66, 74, 78).
2. **Player turn (event 16).** The leader and the partner choose among Blast, Burst, Trick, Protect, Magic, Rest, and (when allowed) Assassination. Each costs SP from CDB0 (fields 2-5); **Rest** recovers 2 SP per turn and cuts damage by a rate. Holding V plus the arrows selects Magic; V starts "Magical Boost" with levels 1-3 giving chant rate +50 / +100 / +200 %. Backline allies chant their own magic (V2200052). The game's tutorial texts confirm: "Stop them with Assassination before the count reaches 0", "Hold V + Arrow Keys to select Magic".
3. Each chosen action calls the skill's common event (UDB 8 field 7 or UDB 10 fields 12-15), which animates and calls **event 34**.
4. **Enemy turn (event 44).** It builds a hand of 1 to 5 cards (UDB 12 fields 3 / 6): per card, with probability "special rate" (field 7) a special move (kinds from fields 10-12), else a normal attack; "trick rate" (field 8) an interference card; "heal rate" (field 9) a recovery card. Event 53 writes the cards into CDB 1; each card then calls the enemy's own action event (45, 50, 59, 132-205 ...), which calls event 34 with the enemy as attacker.
5. Chains and duals: events 43 / 61 watch for the leader and the partner acting inside the same window (V2200041 / 42 "dual sensing", V2200044 / 45 "chain sensing", V2200043 "dual time", V2200064 chain count, V2200050 combo count). Chains and combos raise damage and feed the result bonuses.
6. Victory (event 4 and variants) or defeat (831) ends the battle.

## Damage (event 34), as far as decoded
- `c10` is built from: the attacker's power (UDB 8 field 2 percent of the base attack, CDB3 field 4, plus equipment bonuses from CDB 16 "★装備品加算効果まとめ"), minus the enemy defense (UDB 12 field 2, hidden-dungeon multiplier), then multiplied by modifiers: **combo count** (c42 steps 100 → 102 → 104 → 106 → 108 % by combo size), **Rinnel circle** (CDB3 item 0 field 17), chant / magic boost (150 / 200 / 300 %), **break state** (x1.5 while the enemy's break gauge is broken, V2200057), **overkill** (V2200059), assassination (V2200066), "super tough" enemies (V2200002: 1 = damage cut to 1, 2 = damage 0).
- The result is clamped: **at least 1 and at most 9999 per hit**; then `CDB4 item 0 field 0 -= damage`, floored at 0 (event 34 around index 386-390 of its dump). HP numbers are drawn by event 55.
- **Break (impact) gauge:** each skill's impact (UDB 8 field 6 / 9) times the enemy's impact rate (UDB 12 field 15) is subtracted from CDB4 item 0 field 11; at 0 the enemy is broken (V2200074 "R break success") for a turn and takes more damage; UDB 12 field 16 is the break tolerance and field 17 "super tough" ignores it.
- **Anger gauge:** enemies with UDB 11 field 33 gain anger each turn (UDB 12 fields 13 / 14); when it fills, an anger skill from UDB 51 is active for a number of turns (V2200079, V2200080, V2200081).

## Rewards and results
Event 4 (and 12, 569, 760, 855): the AP gain is the enemy's **EXP (UDB 12 field 20)** times a percentage that rises with story progress (100 % up to scenario 400, 130 % from 501, 160 % from 600, 200 % from 700, 300 % after) and with dungeon difficulty, plus result bonuses: stun success +5 %, break success +10 %, chain count, speed kill +5 / +10 / +20 %, +20 % for each dungeon goal met. It then calls **event 196** with the dropped Rinnel (UDB 12 field 21) and the AP: V2000002 (Linel) += Rinnel (doubled when V2100060 "double Rinnel from battles" is set by the hidden-dungeon perk), V2000001 (AP) += AP. The chest drop uses UDB 11 field 36 and V2200077 "chest guaranteed"; the rarity roll depends on UDB 15 field 5 of the dropped equipment. Event 708 / 843 are the result screens.

## Defeat (event 831) and retries
Defeat (party HP 0) offers three choices: **Try again** (restores HP and SP from the saved retry values V2900040 / 41 / 42), **Sebas, help me** (restores HP and SP but costs 10 % of AP and sets "coward mode" V2100041 = 1, and Sebas joins: V2900024) and **Game Over**. The saved retry state (HP, SP, Rinnel circle, boss flag V2900039, enemy id V2900038) is written by event 5 when the battle starts.

## Hidden-dungeon scaling
V2000052 "in the hidden dungeon" makes events 4, 23, 34 scale enemies: **V2000053 "enemy strength multiplier"** is applied to enemy HP (event 23) and to the defense term (event 34); floors 70 and above add a further 150 / 100.

## Variables worth knowing (battle)
V2200029 / 31 / 33 enemy picture numbers, V2200021 leader picture, V2200050 combo count, V2200064 chain count, V2200057 "break check this turn", V2200059 overkill mode, V2200058 magic boost level, V2200052 backline chant started, V2200063 FST magic circle, V2200066 assassination active, V2200073 / 74 stun / break success flags, V2200079 / 80 / 81 anger skill state, V2200082 who struck the killing blow, V2200002 "super tough" handling, V2100025 / 26 max / current turn, V2100020 first strike, V2100018 no battle-music switch, V2200089 hunt in progress, V2300001 adventure boost, V2000059 "drew a battle card" (hidden dungeon).

## What this makes possible (ideas, untested)
- **Party:** CDB3 item 0 field 0 := field 1 (full HP) and CDB0 field 0 := field 1 (full SP) at any time in a battle; set morale (CDB3 item 0 field 12) and hustle to max; set the Rinnel circle (field 17) for a standing damage bonus.
- **Enemies:** set the active enemy's HP (CDB4 item 0 field 0) to 1 to end the fight at the next hit; fill its break gauge down (item 0 field 11 := 0) to force a break; zero the anger gauge.
- **Damage:** the 9999 cap and the Rinnel circle percentage are the practical levers; both live in event 34 / CDB3.
- **Rewards:** edit the AP and Rinnel the victory event hands out (UDB 12 fields 20 / 21 are data, so a patch of the generated events could scale them); force chest drops (V2200077 = 1).
- **Escape / skip:** the forced-end events 200 / 828 end a battle; their safe use from a menu needs a look.
- **Skills:** CDB5 learned flags (already on the cheat menu) and UDB 8 power values.

## Not yet decoded
The exact damage formula (the many equipment bonus terms from CDB 16), the card-type table in CDB 1 beyond the layout above, the per-enemy action events, the exact anger-skill effects, assassination (V2200066) rules, magic circle / chant details, the dual and chain bonus values, the ally AI of the partner, and how a battle ends in event 200 / 828. The battle menu's input handling (which InputKey reads freeze the turn) is also not traced; it matters for opening the cheat menu mid-battle.
