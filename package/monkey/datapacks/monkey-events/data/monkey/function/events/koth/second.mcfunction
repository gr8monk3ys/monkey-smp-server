function monkey:events/koth/count with storage monkey:events koth
scoreboard players remove #koth ev.timer 1
execute store result bossbar monkey:koth value run scoreboard players get #koth ev.timer
scoreboard players operation #koth_min ev.timer = #koth ev.timer
scoreboard players add #koth_min ev.timer 59
scoreboard players operation #koth_min ev.timer /= #60 ev.timer
bossbar set monkey:koth players @a
bossbar set monkey:koth name [{"text":"King of the Hill","color":"gold"},{"text":": ","color":"gold"},{"score":{"name":"#koth_min","objective":"ev.timer"},"color":"white"},{"text":" min left","color":"gold"}]
execute if score #koth ev.timer matches 600 run tellraw @a [{"text":"King of the Hill","color":"gold"},{"text":": 10 minutes left.","color":"yellow"}]
execute if score #koth ev.timer matches 300 run tellraw @a [{"text":"King of the Hill","color":"gold"},{"text":": 5 minutes left.","color":"yellow"}]
execute if score #koth ev.timer matches 60 run tellraw @a [{"text":"King of the Hill","color":"gold"},{"text":": 1 minute left.","color":"yellow"}]
execute if score #koth ev.timer matches ..0 run return run function monkey:events/koth/finish
