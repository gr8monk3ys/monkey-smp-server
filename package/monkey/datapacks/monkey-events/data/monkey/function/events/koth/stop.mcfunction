# Cancels King of the Hill with no winner (koth/finish_now ends it with one).
execute unless score #koth ev.state matches 1.. run return run tellraw @s {"text":"King of the Hill isn't running.","color":"red"}
scoreboard players set #koth ev.state 0
scoreboard players set #koth ev.timer 0
bossbar remove monkey:koth
tellraw @a {"text":"Staff stopped King of the Hill.","color":"gray"}
