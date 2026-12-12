# Run once the arena's WorldGuard region exists with heartloss deny: /rg flag arena heartloss deny
# (LifeStealZ's flag). Until then the arena won't open, since a kill there would move a heart.
data modify storage monkey:events arena.hearts_safe set value 1b
tellraw @s {"text":"Noted: the arena region keeps hearts. You can open the arena now.","color":"green"}
