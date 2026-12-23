# Run once, standing where the middle of the plaza should be. Takes a few seconds.
forceload add ~-77 ~-77 ~77 ~77
tellraw @s {"text":"Building spawn. Don't move for a few seconds.","color":"gold"}
schedule function monkey:spawn/raise 5s
kill @e[type=marker,tag=monkey.spawn]
summon marker ~ ~ ~ {Tags:["monkey.spawn"]}
