# Time is up: whoever has the most seconds on the hill wins. The sidebar stays up (koth/clear takes it
# down), so staff can read the whole result, offline players included.
scoreboard players set #koth ev.state 0
scoreboard players set #koth ev.timer 0
bossbar remove monkey:koth
scoreboard players set #koth_best ev.timer 0
scoreboard players operation #koth_best ev.timer > * ev.koth
execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
execute if score #koth_best ev.timer matches ..0 run return run tellraw @a [{"text":"King of the Hill","color":"gold"},{"text":" is over. Nobody held the hill.","color":"yellow"}]
execute as @a if score @s ev.koth = #koth_best ev.timer run tag @s add ev.king
title @a times 10 70 20
title @a subtitle {"selector":"@a[tag=ev.king]","color":"white"}
title @a title {"text":"King of the Hill","color":"gold"}
tellraw @a [{"text":"King of the Hill","color":"gold"},{"text":" is over! ","color":"yellow"},{"selector":"@a[tag=ev.king]","color":"white"},{"text":" held the hill longest: ","color":"yellow"},{"score":{"name":"#koth_best","objective":"ev.timer"},"color":"white"},{"text":" seconds. Staff will hand out the prize.","color":"yellow"}]
tag @a remove ev.king
