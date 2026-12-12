# Ends King of the Hill now, as if its time had run out, winner and all.
execute unless score #koth ev.state matches 1.. run return run tellraw @s {"text":"King of the Hill isn't running.","color":"red"}
function monkey:events/koth/finish
