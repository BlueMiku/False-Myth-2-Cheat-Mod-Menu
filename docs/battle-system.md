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
- **CDB 3 "現場戦闘キャラ" (20 rows)**: allies in battle. **Item 0 is the whole party**: field 0 HP, 1 max HP, 2 SP, 3 max SP, 12 morale (士気), 13 max morale, 14 / 15 chant power, 16 current magic %, **17 Rinnel circle (morale-gain bonus %)**, 18 / 19 change power, 20 / 21 hustle. **Items 3 to 7 are the slots** (3 leader, 4 partner, 5 extra, 6 / 7 backline): field 7 = character number, 8 / 9 start position, 4 / 5 / 6 base attack / defense / agility, 10 / 11 break gauge. HP is pooled in item 0; traps and attacks write item 0.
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

## Damage formulas (event 34, read with indentation)
**Character table CDB 9 "PTキャラステ"** (items 1-6 = Rouge, Romario, Sylphina, Lillie, Memel, Nagi ...): field 0 HP, **1 attack**, **2 defense**, 3 impact rate, 4 resistance, 5 initial chant power, **6 critical rate**, 7 initial marking rate, 8 natural recovery, 9 SP recovery, 10 level, 11 mood gauge, 12 love level, 13 love exp, 16 can be taken out, 23 level lock released. These are what the AP stat-ups raise (the menu events 537 / 538).

**Equipment totals CDB 16 "★装備品加算効果まとめ"** (14 items, each with a flat value "代入数値" and a percent "属性％"). Event 549 rebuilds it from the 5 equipped items (CDB 11 → UDB 15) using event 541, which maps item → UDB 15 field: item 0 max HP (field 8), 1 attack (7), 2 magic attack (16), 3 defense (9), 4 critical rate (10), 5 marking display rate (17), 6 auto HP recovery % (15), 7 impact up (12), 8 trick rate up (11), 9 EXP up % (13), 10 / 11 Linel up % (14) and cost (6), 12 / 13 SP recovery (18 / 19). The percent column is the **element set bonus**: equipping 3 / 4 / 5 pieces of one element (UDB 15 / CDB 13 "属性番号") gives 115 / 150 / 200 % (110 / 125 / 150 % for the two smaller slots) to that item's stat.

**Your hit on the enemy** (attacker slot c3, skill id c0):
1. `A = attack of the acting character (CDB9 field 1)`. A partner or the leader other than Rouge uses **Rouge's attack (CDB9 item 1) times the character's base ratio (UDB 10 field 32)** / 100; a backline caster (slot 5) uses CDB9 item 3's attack plus the equipment **magic attack** (CDB16 item 2) instead.
2. `A += equipment flat attack (CDB16 item 1)`; if the percent column is at least 100: `A = A * percent / 100`.
3. `A = A * skill power % (UDB 8 field 2) / 100`.
4. `D = enemy defense (UDB 12 field 2)` (times the hidden-dungeon multiplier).
5. **`damage = ((A / 2) - (D / 3)) * random(90..110) / 100`** (op 0x6300 multiplies by a random number between its two arguments, 90 and 110).
6. A backline caster multiplies by the current magic % (CDB3 item 0 field 16); the chant boost levels give 150 / 200 / 300 %.
7. **Break bonus:** x1.5 while the enemy is broken this turn (V2200057 = 1); a **critical hit** (c70) is also x1.5.
8. **Combo multiplier:** 100 % at combo 1, then x1.02 at 5+, x1.04 at 10+, x1.06 at 15+, x1.08 at 16+ (compounded).
9. **`damage = min(damage, 9999)`, then `max(damage, 1)`.** "Super tough" enemies: V2200002 = 1 sets the damage to 1, = 2 sets it to 0. Then `CDB4 item 0 HP -= damage`, floored at 0. **Critical chance = the critical rate in percent** (CDB9 critical rate of the leader + CDB16 item 4 flat, compared with a roll of 0 to 100).
- **Assassination = skill id 47:** the damage becomes the enemy's current HP (an instant kill), except enemies of type 5 where it is 20 % of max HP; resets the assassin chain counter V2200096. **Skill id 48** (a heavy finisher) does 50 % of max HP, or 20 % to type 3 enemies. Overkill mode (V2200059) sets the damage to the max HP.
- **Break gauge:** skill impact % (UDB 8 field 9) times the enemy's max gauge (CDB4 item 0 field 7), or the flat impact (field 6 plus CDB16 item 7), is subtracted from CDB4 item 0 field 11; at 0 the enemy **breaks**: SP is **fully refilled** (CDB0 field 0 := field 1), the enemy takes x1.5 for the turn, the break is counted for the result bonus (V2200074). **Stun** (when your card count matches the enemy's, V2200056) heals 10 % of max HP (+10 % more with Sebas shop item 13).

**The enemy's hit on you** (events 44, 34 with the attacker in slot 4-6):
- **`damage = (((enemy attack (UDB 12 field 1) * hidden-dungeon multiplier * skill power % (UDB 13 field 2) / 100) / 2) - ((leader defense (CDB9 field 2) + equipment flat defense (CDB16 item 3)) * set % / 3)) * random(90..110) / 100`**, times 2 while the **Curse** anger skill is active, reduced by the guard rate (V2200051, from Rest and Protect), at least 1; then `CDB3 item 0 HP -= damage`, floored at 0.
- The same skill also hits the party's break gauge (UDB 13 field 6 impact minus resistance / 3, x 90..110 %) and can reduce SP by 1 (field 4 interference success).

## Anger skills (UDB 51, V2200079 / 80 / 81)
Enemies with an anger gauge (UDB 11 field 33; max and auto rise in UDB 12 fields 13 / 14) count turns in V2200080 (+3 per qualifying hit, max 9). When it triggers, V2200079 holds the active anger skill number: **1 Curse** (allies take double damage, 4 turns), **2 Confusion** (one frontline skill disabled, 3), **3 Parry** (50 % chance to negate frontline attacks, 4), **4 Pressure** (allies' SP recovery -1, 2), **5 Instant Death** (after the grace turns the party's HP is zeroed, 10 turns), **6 Insanity** (allies take V2100069 % max HP, 2). Breaking the enemy halves the counter.

## Chains, dual attacks and morale (events 43 / 61, 34)
The leader and the partner acting inside a window count as a **dual** (V2200041 / 42 senses, window V2200043 = 30 frames) and chains of hits count in V2200064 (chain, with a V2200046 = 20 frame lockout) and V2200050 (combo). Each of your actions adds to morale (CDB3 item 0 field 12) by an amount scaled by the combo size (80 / 70 / 60 / 50 / 40 % steps), the magic boost level (150 / 200 / 300 %) and the Rinnel circle %; assassination multiplies it by 10. The result bonuses use the chain count and the stun / break flags.

## Forced end events
**Event 200 "forced end"** and **828 "forced draw"** are the battle teardown: reset the three enemy slots (CDB4 items 4 / 5 / 6 field 8 := 0), the four skill costs (to their initial values), break / stun / anger flags, chant power, morale and the backline permissions, return the hero to the saved dungeon tile (V2200069 / 70 / 71), and re-enter the dungeon loop (CALL 113); 828 also sets V2100021 = 151 for the field. Calling them from outside a running battle is not verified (the caller of the battle would continue afterwards).

## The battle menu loop (input handling)
Event 16's player turn is a polling loop: a label at index 2080 followed by `InputKey [c12, 4352, 147]` (the V key, magic boost) and `InputKey [c10, 65]` (arrows / confirm, no wait) every frame, jumping back at index 2480; the action keys use `[c34, 144]` / `[c55, 1]` reads. BanInput does not stop `InputKey`, so a cheat menu opened in a battle needs the same kind of pause guard as the dungeon loop: insert `IF M == 1 { wait 1; jump to the label }` right after that label. Enemy turns and animations are not input-driven and would keep running, so a battle menu should only open while the player-turn loop is active (event 44 could clear a "player turn" flag when the enemy turn starts, and the guard set it each frame). The ACT events 43 / 61 run as parallel events while V2100000 = 1.

## The card duel and stun (events 53, 54, 34, 44)
The enemy's turn is shown as a **hand of cards** before it plays (CDB 1 "敵手札ターン管理", rows = ownership / state, one field per card slot 1-5):
- **Event 53** builds the hand when the player's turn starts: the number of cards is `random(0..hand size)` capped at 5 (UDB 12 field 3, remembered in V2200060 so it does not repeat). Each card is drawn as: with chance "special rate" (UDB 12 field 7) a **special move** (type 1, and which one from UDB 12 fields 10-12 / the picture rows 10-12); otherwise with "trick rate" (field 8) type 3, with "heal rate" (field 9) type 4, else type 2 = **normal attack**. Enemy slots 2 and 3 (the extra enemies) only roll normal / heal. CDB1 item 2 field n = the card type, item 5 field n = which enemy owns it, item 4 field n = the slot is occupied; item 3 field n = the slot has been cancelled.
- **Event 54 "obstruction table" is what your Trick skills do**: a Trick (UDB 8 kind 3) cancels a random live enemy card with probability `interference success % (UDB 8 field 4)` plus the equipment **trick rate up** (CDB16 item 8), divided by 4 if more than one card is already cancelled; Sylphina's Trick has 10000 % (always works).
- **Stun (V2200056 / "R stun"):** after your action, if the number of cancelled cards equals the number of live cards, **every enemy card was cancelled** and the enemy loses its turn: you heal 10 % of max HP, SP skill costs reset to their initial values, and the stun counts toward the result bonus (+5 % AP). Otherwise the surviving cards play in order through event 44.
- Card types map to the enemy's action events: normal attack (type 2) = the enemy's "normal" event (45, 59, 132 ...), special (type 1) = its "special" event (50, 134 ...), trick = interference (event 54-like effects on you: SP drain via UDB 13 field 4), heal = recovery (event 65 / 169 for protect).

## Morale, magic % and the Rinnel circle (events 73, 97, 34)
- **Morale (士気, CDB3 item 0 fields 12 / 13)** rises with every action by a gain scaled by the combo size (80 / 70 / 60 / 50 / 40 % steps), the magic boost level (150 / 200 / 300 %) and **(100 + Rinnel circle %) / 100**; assassination (skill 47) multiplies the gain by 10. Event 73 turns it into the **magic % (CDB3 item 0 field 16) = morale / max morale x 100, capped at 150** (and doubled plus 200 while a backline chant is running, so up to 500 %), which multiplies a backline caster's damage (event 34 step 6).
- **The Rinnel circle (CDB3 item 0 field 17)** is therefore a morale-gain bonus, not a direct damage bonus; event 97 ("紫魔石", purple magic stone) is its visual and random-bonus effect (it spawns a crystal near the backline and adds morale / timing).
- Protect (UDB 8 kind 4) heals `max HP x UDB 8 field 5 % x (90..110 %)` (Rouge 15 %, Romario 30 %, Sylphina 50 %, Lin 5 %, Memel 10 %, Rick 40 %) and gives the "damage cut" rate (field 8) through V2200051 until the enemy's next hit; the partner swap version is event 105.

## Result bonuses (events 4 / 12 / 569 / 760)
AP = enemy EXP (UDB 12 field 20) x the story percent (100 / 130 / 160 / 200 / 300 %) x `(100 + bonus) / 100`, where the bonus adds: stun success 5, break success 10, chain count (V2200075) / 2 ..., speed kill 5 / 10 / 20 (V2200076 = 3 / 2 / 1 by the elapsed battle time V2200047), and 20 per met dungeon goal (the sum is scaled by one tenth before it is applied). Event 196 then pays Linel and AP.

## Other battle entry points
- **Event 854** starts a battle from a touch object on a hidden-dungeon floor (called by event 867 "接触オブジェ" with kind 0 / 1 / 2 and by 869 "？用ランダムイベント" for the mystery boxes): saves the map and position (V2200091 / 92 / 93), resets circle and bonus counters, then plays the encounter. It contains a **disabled debug block** (a `LoopTimes 0` body) that would give +100000 AP, unlock the Rinnel circle (V2200085) and assassination display (V2200086), put characters 1 to 5 in the five slots, and show every boss-challenge entry; it never runs.
- **Events 765 and 925** are pre-battle talk and tutorial hints for story / field battles; the battle itself still goes through 5 / 19 / 16 / 44.
- **Event 855** is the hidden-dungeon victory (like 4 but returns to the floor with V2100021 = 0).

## Battle start: how the party's HP, SP and slots are set (events 19-22, 5)
- **Party HP:** event 20 ("主ステ代入", leader stat assignment) sets **CDB3 item 0 HP and max HP both to `CDB9.HP[leader character] + equipment max-HP bonus (CDB16 item 0 flat)`**, so a battle begins at full HP and the party's HP is simply the leader's HP stat plus gear (the early-game character 1 branch reads CDB9 item 1). Raising the leader's HP stat (CDB9 field 0) raises the whole party's pool.
- **Max SP:** event 5 writes **CDB0 field 1 (max SP) := V2000060** at the start of every battle (582 does the same for the HUD). V2000060 is 4 at game start, 5 after the prologue, 6 for challenge fights; the hidden-dungeon victory event adds +1 / +2 per group / boss win (capped at 10), and Sebas' shop item (event 678) adds +1. CDB0 field 0 (current SP) then starts at the max.
- **Slots:** event 20 / 21 / 22 / 15 / 13 place the leader (slot 3), partner (4), extra (5, the backline caster, which also sets CDB0 fields 12-15 to that character's Burst / Blast / Trick / Protect skill ids and its chant power from CDB9 field 5) and the two backline slots (6 / 7).
- Event 19 then calls events 26 / 27 (enemy and ally UI), 73 (morale gauge), 75 (skill-cost table), 78 / 66 / 63 / 74 (HP, enemy HP, break gauge, SP gauges) and sets the camera.

## Dual and chain timing (events 43 / 61)
Event 43 runs every frame while V2100000 = 1. The leader's and partner's attack events store a "sense" value (V2200041 for the leader, V2200042 for the partner) when their strike lands: if both are set the **dual window (V2200043) opens for 30 frames**; if the two senses are within 50 of each other it is a **chain** (V2200064 + 1, assassin chain counter V2200096 + 1, and +3 morale while a backline chant is running). A chain locks out another one for 20 frames (V2200046). The chain count feeds the result bonus and event 91 (5-frame chain effect).

## Enemy skills and enemies (UDB 13, UDB 11)
UDB 13 enemy skills use the same layout as the party table. Kinds: 1 Burst-like (strong, big impact: 30 / 45 / 50 impact), 2 Blast-like (normal attack, impact 2), 3 Trick (interference, 100 % success, power 35-85 %). Each enemy has a "normal" skill (call event 45, 59, 132-205 ...) and optional specials; event 50 style special events call event 34 with the attack style 3 (normal events use 2). Enemy ids 1-29 are the story enemies (Goblin 1, Amda's Grudge Member 2, Mysterious Monster 3 (tutorial boss), Chiu 4, Don Chiu 5, ..., Metal Rabibo 28 (event 53 flags it as the rare enemy), Treasure Chest Slime 29). UDB 11 fields 22-25 are the enemy's Burst / Blast / Trick / Protect special event ids, 28 / 29 its second / third enemy, 30 the post-battle event.

## Boss challenges (UDB 52, CDB 30, events 787 / 788 / 829)
UDB 52 lists eight challenge bosses (Goblin Soldier, Don Chiu, Shadow Peetan, High Orc, Sakuya Jingu, Rita Lairan, Guardian Golem, Dwarf) with difficulty, boss id (UDB 12), the story prerequisite, the viewing event required, a **turn limit** (15 / 10 / 10 / 10 / 10 / 10 / 7 / 0) and the dungeon difficulty it uses. CDB 30 (12 rows) holds "shown" and "defeated" flags (written by event 788 for challenge number V2200089). The first win pays **AP 3500 / 5000 / 7000 / 10000 / 12000 / 14000 / 25000** for the seven bosses (events 790-801 play the post-win scene).

## Rewards and results
Event 4 (and 12, 569, 760, 855): the AP gain is the enemy's **EXP (UDB 12 field 20)** times a percentage that rises with story progress (100 % up to scenario 400, 130 % from 501, 160 % from 600, 200 % from 700, 300 % after) and with dungeon difficulty, plus result bonuses: stun success +5 %, break success +10 %, chain count, speed kill +5 / +10 / +20 %, +20 % for each dungeon goal met. It then calls **event 196** with the dropped Rinnel (UDB 12 field 21) and the AP: V2000002 (Linel) += Rinnel (doubled when V2100060 "double Rinnel from battles" is set by the hidden-dungeon perk), V2000001 (AP) += AP. The chest drop uses UDB 11 field 36 and V2200077 "chest guaranteed"; the rarity roll depends on UDB 15 field 5 of the dropped equipment. Event 708 / 843 are the result screens.

## Defeat (event 831) and retries
Defeat (party HP 0) offers three choices: **Try again** (restores HP and SP from the saved retry values V2900040 / 41 / 42), **Sebas, help me** (restores HP and SP but costs 10 % of AP and sets "coward mode" V2100041 = 1, and Sebas joins: V2900024) and **Game Over**. The saved retry state (HP, SP, Rinnel circle, boss flag V2900039, enemy id V2900038) is written by event 5 when the battle starts.

## Hidden-dungeon scaling
V2000052 "in the hidden dungeon" makes events 4, 23, 34 scale enemies: **V2000053 "enemy strength multiplier"** is applied to enemy HP (event 23) and to the defense term (event 34); floors 70 and above add a further 150 / 100.

## Variables worth knowing (battle)
V2200029 / 31 / 33 enemy picture numbers, V2200021 leader picture, V2200050 combo count, V2200064 chain count, V2200057 "break check this turn", V2200059 overkill mode, V2200058 magic boost level, V2200052 backline chant started, V2200063 FST magic circle, V2200066 assassination active, V2200073 / 74 stun / break success flags, V2200079 / 80 / 81 anger skill state, V2200082 who struck the killing blow, V2200002 "super tough" handling, V2100025 / 26 max / current turn, V2100020 first strike, V2100018 no battle-music switch, V2200089 hunt in progress, V2300001 adventure boost, V2000059 "drew a battle card" (hidden dungeon).

## What this makes possible (ideas, untested)
- **Party:** CDB3 item 0 field 0 := field 1 (full HP) and CDB0 field 0 := field 1 (full SP) at any time in a battle; morale (CDB3 item 0 field 12 up to field 13) to max for the 150 % magic multiplier; the Rinnel circle (field 17) for faster morale gain.
- **Permanent party stats:** the leader's HP (CDB9 field 0) is the party's whole HP pool; attack (field 1), defense (2), critical rate (6, in percent) and impact / resistance (3 / 4) are all in CDB9 and feed the formulas directly. **Max SP is V2000060** (cap 10 in the hidden dungeon); a "Max SP +N" cheat is a single variable write.
- **Enemies:** CDB4 item 0 field 0 := 1 (next hit ends it), break gauge field 11 := 0 (forces a break: SP refill, x1.5, break bonus), V2200080 := 0 and V2200079 := 0 to cancel an anger skill; clear the enemy's hand (CDB1 item 2 fields := 0 with item 3 matching) to force a stun.
- **Damage:** the 9999 per-hit cap and the formula above; attack (CDB9), skill power (UDB 8 field 2) and gear (CDB16) scale it; skill 47 (assassination) one-shots normal enemies.
- **Rewards:** AP and Linel come from UDB 12 fields 20 / 21 times the story percent; V2100060 doubles Linel; V2200077 := 1 forces the chest; CDB16 items 9 / 10 are the gear EXP / Linel up %.
- **Defeat:** V2900040 / 41 / 42 are the HP / SP / circle restored on retry.
- **A battle menu:** feasible with the pause guard described above, limited to the player-turn phase.

## Not yet decoded
The per-enemy action animations (they only feed event 34), the exact meaning of event 34's style arguments (c1 / c2), the chant stage values (V2200052 1-3) beyond "levels 1-3 give +50 / +100 / +200 %", the partner AI (the partner acts from the player's choices), the result screens (708 / 843-845, UI only) and the voice / effect helper events (895, 906, 923).
