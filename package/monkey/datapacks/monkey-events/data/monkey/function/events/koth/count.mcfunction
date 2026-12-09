# Macro: the hill. @e skips dead players (@a would count a body on the hill).
$execute in minecraft:overworld positioned $(x) $(y) $(z) as @e[type=player,gamemode=survival,tag=!ev.arena,distance=..$(r)] run scoreboard players add @s ev.koth 1
