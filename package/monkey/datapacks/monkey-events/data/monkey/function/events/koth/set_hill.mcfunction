# Macro {radius:6}, run standing at the hill's centre, outside spawn and the market (they have no PvP).
execute unless dimension minecraft:overworld run return run tellraw @s {"text":"The hill has to be in the overworld.","color":"red"}
execute if score #koth ev.state matches 1.. run return run tellraw @s {"text":"King of the Hill is running. /function monkey:events/koth/stop first.","color":"red"}
$scoreboard players set #koth_r ev.timer $(radius)
execute unless score #koth_r ev.timer matches 3..16 run return run tellraw @s {"text":"radius must be 3 to 16 blocks.","color":"red"}
execute store result storage monkey:events koth.x int 1 run data get entity @s Pos[0]
execute store result storage monkey:events koth.y int 1 run data get entity @s Pos[1]
execute store result storage monkey:events koth.z int 1 run data get entity @s Pos[2]
$data modify storage monkey:events koth.r set value $(radius)
tellraw @s [{"text":"Hill set here, radius ","color":"green"},{"storage":"monkey:events","nbt":"koth.r","color":"white"},{"text":" blocks.","color":"green"}]
