# Macro {hours:N}, staff only: opens the window (or keeps it open) for N hours of game time from now.
# The wall clock no longer moves its end; founder/close shuts it early. Seasons 1 and 2 only.
execute unless score #season rw.day matches 1..2 run return run tellraw @s {"text":"The launch weekend's window is only for a launch season.","color":"red"}
$scoreboard players set #founder.until rw.day $(hours)
scoreboard players operation #founder.until rw.day *= #hour rw.const
execute store result score #founder.now rw.day run time query gametime
scoreboard players operation #founder.until rw.day += #founder.now rw.day
scoreboard players set #founder.open rw.day 1
scoreboard players set #founder.auto rw.day 0
$tellraw @a [{"text":"Launch weekend: ","color":"gold"},{"text":"open for $(hours) more hours. Play 10 minutes to be counted a launch-weekend founder.","color":"yellow"}]
