# After the prize is handed out: takes the sidebar down and forgets the times.
execute if score #koth ev.state matches 1.. run return run tellraw @s {"text":"King of the Hill is still running.","color":"red"}
scoreboard objectives setdisplay sidebar
scoreboard players reset * ev.koth
tellraw @s {"text":"King of the Hill cleared.","color":"green"}
