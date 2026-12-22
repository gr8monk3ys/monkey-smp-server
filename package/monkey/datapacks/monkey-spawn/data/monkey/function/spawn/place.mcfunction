place template monkey:spawn/p000 ~-64 ~-30 ~-64 none none 1.0 0 strict
place template monkey:spawn/p001 ~-64 ~-30 ~-21 none none 1.0 0 strict
place template monkey:spawn/p002 ~-64 ~-30 ~22 none none 1.0 0 strict
place template monkey:spawn/p010 ~-64 ~18 ~-64 none none 1.0 0 strict
place template monkey:spawn/p011 ~-64 ~18 ~-21 none none 1.0 0 strict
place template monkey:spawn/p012 ~-64 ~18 ~22 none none 1.0 0 strict
place template monkey:spawn/p100 ~-21 ~-30 ~-64 none none 1.0 0 strict
place template monkey:spawn/p101 ~-21 ~-30 ~-21 none none 1.0 0 strict
place template monkey:spawn/p102 ~-21 ~-30 ~22 none none 1.0 0 strict
place template monkey:spawn/p110 ~-21 ~18 ~-64 none none 1.0 0 strict
place template monkey:spawn/p111 ~-21 ~18 ~-21 none none 1.0 0 strict
place template monkey:spawn/p112 ~-21 ~18 ~22 none none 1.0 0 strict
place template monkey:spawn/p200 ~22 ~-30 ~-64 none none 1.0 0 strict
place template monkey:spawn/p201 ~22 ~-30 ~-21 none none 1.0 0 strict
place template monkey:spawn/p202 ~22 ~-30 ~22 none none 1.0 0 strict
place template monkey:spawn/p210 ~22 ~18 ~-64 none none 1.0 0 strict
place template monkey:spawn/p211 ~22 ~18 ~-21 none none 1.0 0 strict
place template monkey:spawn/p212 ~22 ~18 ~22 none none 1.0 0 strict
fillbiome ~-64 ~-20 ~-64 ~64 ~60 ~64 jungle
setworldspawn ~ ~1 ~14 180 0
gamerule respawn_radius 2
forceload remove ~-64 ~-64 ~64 ~64
tellraw @a[gamemode=creative] {"text":"Spawn is up.","color":"gold"}
