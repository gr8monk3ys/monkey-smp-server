# Macro {minutes:60}: starts King of the Hill on the hill set with koth/set_hill.
execute unless data storage monkey:events koth.x run return run tellraw @s {"text":"Set the hill first: /function monkey:events/koth/set_hill {radius:6}","color":"red"}
execute if score #koth ev.state matches 1.. run return run tellraw @s {"text":"King of the Hill is already running.","color":"red"}
$scoreboard players set #koth_new ev.timer $(minutes)
execute unless score #koth_new ev.timer matches 5..120 run return run tellraw @s {"text":"minutes must be 5 to 120.","color":"red"}
scoreboard players reset * ev.koth
scoreboard players set #koth ev.state 1
scoreboard players operation #koth ev.timer = #koth_new ev.timer
scoreboard players operation #koth ev.timer *= #60 ev.timer
# A new event, so everyone who turns up (attend) is counted once for it.
scoreboard players add #event ev.state 1
scoreboard objectives setdisplay sidebar ev.koth
bossbar remove monkey:koth
bossbar add monkey:koth {"text":"King of the Hill","color":"gold"}
execute store result bossbar monkey:koth max run scoreboard players get #koth ev.timer
execute store result bossbar monkey:koth value run scoreboard players get #koth ev.timer
bossbar set monkey:koth color yellow
bossbar set monkey:koth players @a
bossbar set monkey:koth visible true
title @a times 10 60 20
title @a subtitle {"text":"Stand on the hill. Most time wins.","color":"gray"}
title @a title {"text":"King of the Hill","color":"gold"}
tellraw @a [{"text":"King of the Hill","color":"gold"},{"text":" has started! The hill is at ","color":"yellow"},{"text":"","color":"white","extra":[{"storage":"monkey:events","nbt":"koth.x"},{"text":" "},{"storage":"monkey:events","nbt":"koth.y"},{"text":" "},{"storage":"monkey:events","nbt":"koth.z"}]},{"text":". Every second you stand on it counts; the most time after ","color":"yellow"},{"score":{"name":"#koth_new","objective":"ev.timer"},"color":"white"},{"text":" minutes wins. Hearts are at stake.","color":"yellow"}]
playsound minecraft:event.raid.horn master @a ~ ~ ~ 1000 1
