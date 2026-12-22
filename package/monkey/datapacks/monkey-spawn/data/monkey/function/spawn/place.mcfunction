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
tag @e[type=marker,tag=monkey.spawn,tag=monkey.down] remove monkey.down
execute if block ~ ~0 ~-59 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~1 ~-59 ~5 ~5 ~-59 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-3 ~-59 ~5 ~-1 ~-59 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~0 ~-59 ~5 ~0 ~-59 red_nether_brick_stairs[facing=south]
execute if block ~ ~-1 ~-60 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~0 ~-60 ~5 ~4 ~-60 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-4 ~-60 ~5 ~-2 ~-60 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-1 ~-60 ~5 ~-1 ~-60 red_nether_brick_stairs[facing=south]
execute if block ~ ~-2 ~-61 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-1 ~-61 ~5 ~3 ~-61 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-5 ~-61 ~5 ~-3 ~-61 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-2 ~-61 ~5 ~-2 ~-61 red_nether_brick_stairs[facing=south]
execute if block ~ ~-3 ~-62 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-2 ~-62 ~5 ~2 ~-62 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-6 ~-62 ~5 ~-4 ~-62 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-3 ~-62 ~5 ~-3 ~-62 red_nether_brick_stairs[facing=south]
execute if block ~ ~-4 ~-63 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-3 ~-63 ~5 ~1 ~-63 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-7 ~-63 ~5 ~-5 ~-63 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-4 ~-63 ~5 ~-4 ~-63 red_nether_brick_stairs[facing=south]
execute if block ~ ~-5 ~-64 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-4 ~-64 ~5 ~0 ~-64 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-8 ~-64 ~5 ~-6 ~-64 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-5 ~-64 ~5 ~-5 ~-64 red_nether_brick_stairs[facing=south]
execute if block ~ ~-6 ~-65 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-5 ~-65 ~5 ~-1 ~-65 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-9 ~-65 ~5 ~-7 ~-65 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-6 ~-65 ~5 ~-6 ~-65 red_nether_brick_stairs[facing=south]
execute if block ~ ~-7 ~-66 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-6 ~-66 ~5 ~-2 ~-66 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-10 ~-66 ~5 ~-8 ~-66 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-7 ~-66 ~5 ~-7 ~-66 red_nether_brick_stairs[facing=south]
execute if block ~ ~-8 ~-67 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-7 ~-67 ~5 ~-3 ~-67 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-11 ~-67 ~5 ~-9 ~-67 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-8 ~-67 ~5 ~-8 ~-67 red_nether_brick_stairs[facing=south]
execute if block ~ ~-9 ~-68 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-8 ~-68 ~5 ~-4 ~-68 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-12 ~-68 ~5 ~-10 ~-68 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-9 ~-68 ~5 ~-9 ~-68 red_nether_brick_stairs[facing=south]
execute if block ~ ~-10 ~-69 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-9 ~-69 ~5 ~-5 ~-69 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-13 ~-69 ~5 ~-11 ~-69 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-10 ~-69 ~5 ~-10 ~-69 red_nether_brick_stairs[facing=south]
execute if block ~ ~-11 ~-70 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-10 ~-70 ~5 ~-6 ~-70 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-14 ~-70 ~5 ~-12 ~-70 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-11 ~-70 ~5 ~-11 ~-70 red_nether_brick_stairs[facing=south]
execute if block ~ ~-12 ~-71 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-11 ~-71 ~5 ~-7 ~-71 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-15 ~-71 ~5 ~-13 ~-71 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-12 ~-71 ~5 ~-12 ~-71 red_nether_brick_stairs[facing=south]
execute if block ~ ~-13 ~-72 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-12 ~-72 ~5 ~-8 ~-72 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-16 ~-72 ~5 ~-14 ~-72 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-13 ~-72 ~5 ~-13 ~-72 red_nether_brick_stairs[facing=south]
execute if block ~ ~-14 ~-73 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-13 ~-73 ~5 ~-9 ~-73 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-17 ~-73 ~5 ~-15 ~-73 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-14 ~-73 ~5 ~-14 ~-73 red_nether_brick_stairs[facing=south]
execute if block ~ ~-15 ~-74 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-14 ~-74 ~5 ~-10 ~-74 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-18 ~-74 ~5 ~-16 ~-74 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-15 ~-74 ~5 ~-15 ~-74 red_nether_brick_stairs[facing=south]
execute if block ~ ~-16 ~-75 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-15 ~-75 ~5 ~-11 ~-75 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-19 ~-75 ~5 ~-17 ~-75 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-16 ~-75 ~5 ~-16 ~-75 red_nether_brick_stairs[facing=south]
execute if block ~ ~-17 ~-76 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-16 ~-76 ~5 ~-12 ~-76 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-20 ~-76 ~5 ~-18 ~-76 red_nether_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-5 ~-17 ~-76 ~5 ~-17 ~-76 red_nether_brick_stairs[facing=south]
tag @e[type=marker,tag=monkey.spawn,tag=monkey.down] remove monkey.down
execute if block ~ ~0 ~59 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~1 ~59 ~4 ~5 ~59 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-3 ~59 ~4 ~-1 ~59 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~0 ~59 ~4 ~0 ~59 mud_brick_stairs[facing=north]
execute if block ~ ~-1 ~60 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~0 ~60 ~4 ~4 ~60 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-4 ~60 ~4 ~-2 ~60 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-1 ~60 ~4 ~-1 ~60 mud_brick_stairs[facing=north]
execute if block ~ ~-2 ~61 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-1 ~61 ~4 ~3 ~61 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-5 ~61 ~4 ~-3 ~61 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-2 ~61 ~4 ~-2 ~61 mud_brick_stairs[facing=north]
execute if block ~ ~-3 ~62 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-2 ~62 ~4 ~2 ~62 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-6 ~62 ~4 ~-4 ~62 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-3 ~62 ~4 ~-3 ~62 mud_brick_stairs[facing=north]
execute if block ~ ~-4 ~63 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-3 ~63 ~4 ~1 ~63 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-7 ~63 ~4 ~-5 ~63 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-4 ~63 ~4 ~-4 ~63 mud_brick_stairs[facing=north]
execute if block ~ ~-5 ~64 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-4 ~64 ~4 ~0 ~64 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-8 ~64 ~4 ~-6 ~64 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-5 ~64 ~4 ~-5 ~64 mud_brick_stairs[facing=north]
execute if block ~ ~-6 ~65 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-5 ~65 ~4 ~-1 ~65 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-9 ~65 ~4 ~-7 ~65 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-6 ~65 ~4 ~-6 ~65 mud_brick_stairs[facing=north]
execute if block ~ ~-7 ~66 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-6 ~66 ~4 ~-2 ~66 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-10 ~66 ~4 ~-8 ~66 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-7 ~66 ~4 ~-7 ~66 mud_brick_stairs[facing=north]
execute if block ~ ~-8 ~67 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-7 ~67 ~4 ~-3 ~67 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-11 ~67 ~4 ~-9 ~67 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-8 ~67 ~4 ~-8 ~67 mud_brick_stairs[facing=north]
execute if block ~ ~-9 ~68 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-8 ~68 ~4 ~-4 ~68 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-12 ~68 ~4 ~-10 ~68 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-9 ~68 ~4 ~-9 ~68 mud_brick_stairs[facing=north]
execute if block ~ ~-10 ~69 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-9 ~69 ~4 ~-5 ~69 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-13 ~69 ~4 ~-11 ~69 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-10 ~69 ~4 ~-10 ~69 mud_brick_stairs[facing=north]
execute if block ~ ~-11 ~70 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-10 ~70 ~4 ~-6 ~70 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-14 ~70 ~4 ~-12 ~70 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-11 ~70 ~4 ~-11 ~70 mud_brick_stairs[facing=north]
execute if block ~ ~-12 ~71 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-11 ~71 ~4 ~-7 ~71 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-15 ~71 ~4 ~-13 ~71 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-12 ~71 ~4 ~-12 ~71 mud_brick_stairs[facing=north]
execute if block ~ ~-13 ~72 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-12 ~72 ~4 ~-8 ~72 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-16 ~72 ~4 ~-14 ~72 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-13 ~72 ~4 ~-13 ~72 mud_brick_stairs[facing=north]
execute if block ~ ~-14 ~73 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-13 ~73 ~4 ~-9 ~73 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-17 ~73 ~4 ~-15 ~73 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-14 ~73 ~4 ~-14 ~73 mud_brick_stairs[facing=north]
execute if block ~ ~-15 ~74 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-14 ~74 ~4 ~-10 ~74 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-18 ~74 ~4 ~-16 ~74 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-15 ~74 ~4 ~-15 ~74 mud_brick_stairs[facing=north]
execute if block ~ ~-16 ~75 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-15 ~75 ~4 ~-11 ~75 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-19 ~75 ~4 ~-17 ~75 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-16 ~75 ~4 ~-16 ~75 mud_brick_stairs[facing=north]
execute if block ~ ~-17 ~76 #monkey:spawn/land run tag @e[type=marker,tag=monkey.spawn] add monkey.down
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-16 ~76 ~4 ~-12 ~76 air
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-20 ~76 ~4 ~-18 ~76 mud_bricks
execute unless entity @e[type=marker,tag=monkey.spawn,tag=monkey.down] run fill ~-4 ~-17 ~76 ~4 ~-17 ~76 mud_brick_stairs[facing=north]
fillbiome ~-64 ~-20 ~-64 ~-33 ~3 ~-33 jungle
fillbiome ~-64 ~-20 ~-32 ~-33 ~3 ~-1 jungle
fillbiome ~-64 ~-20 ~0 ~-33 ~3 ~31 jungle
fillbiome ~-64 ~-20 ~32 ~-33 ~3 ~63 jungle
fillbiome ~-64 ~4 ~-64 ~-33 ~27 ~-33 jungle
fillbiome ~-64 ~4 ~-32 ~-33 ~27 ~-1 jungle
fillbiome ~-64 ~4 ~0 ~-33 ~27 ~31 jungle
fillbiome ~-64 ~4 ~32 ~-33 ~27 ~63 jungle
fillbiome ~-64 ~28 ~-64 ~-33 ~51 ~-33 jungle
fillbiome ~-64 ~28 ~-32 ~-33 ~51 ~-1 jungle
fillbiome ~-64 ~28 ~0 ~-33 ~51 ~31 jungle
fillbiome ~-64 ~28 ~32 ~-33 ~51 ~63 jungle
fillbiome ~-64 ~52 ~-64 ~-33 ~75 ~-33 jungle
fillbiome ~-64 ~52 ~-32 ~-33 ~75 ~-1 jungle
fillbiome ~-64 ~52 ~0 ~-33 ~75 ~31 jungle
fillbiome ~-64 ~52 ~32 ~-33 ~75 ~63 jungle
fillbiome ~-32 ~-20 ~-64 ~-1 ~3 ~-33 jungle
fillbiome ~-32 ~-20 ~-32 ~-1 ~3 ~-1 jungle
fillbiome ~-32 ~-20 ~0 ~-1 ~3 ~31 jungle
fillbiome ~-32 ~-20 ~32 ~-1 ~3 ~63 jungle
fillbiome ~-32 ~4 ~-64 ~-1 ~27 ~-33 jungle
fillbiome ~-32 ~4 ~-32 ~-1 ~27 ~-1 jungle
fillbiome ~-32 ~4 ~0 ~-1 ~27 ~31 jungle
fillbiome ~-32 ~4 ~32 ~-1 ~27 ~63 jungle
fillbiome ~-32 ~28 ~-64 ~-1 ~51 ~-33 jungle
fillbiome ~-32 ~28 ~-32 ~-1 ~51 ~-1 jungle
fillbiome ~-32 ~28 ~0 ~-1 ~51 ~31 jungle
fillbiome ~-32 ~28 ~32 ~-1 ~51 ~63 jungle
fillbiome ~-32 ~52 ~-64 ~-1 ~75 ~-33 jungle
fillbiome ~-32 ~52 ~-32 ~-1 ~75 ~-1 jungle
fillbiome ~-32 ~52 ~0 ~-1 ~75 ~31 jungle
fillbiome ~-32 ~52 ~32 ~-1 ~75 ~63 jungle
fillbiome ~0 ~-20 ~-64 ~31 ~3 ~-33 jungle
fillbiome ~0 ~-20 ~-32 ~31 ~3 ~-1 jungle
fillbiome ~0 ~-20 ~0 ~31 ~3 ~31 jungle
fillbiome ~0 ~-20 ~32 ~31 ~3 ~63 jungle
fillbiome ~0 ~4 ~-64 ~31 ~27 ~-33 jungle
fillbiome ~0 ~4 ~-32 ~31 ~27 ~-1 jungle
fillbiome ~0 ~4 ~0 ~31 ~27 ~31 jungle
fillbiome ~0 ~4 ~32 ~31 ~27 ~63 jungle
fillbiome ~0 ~28 ~-64 ~31 ~51 ~-33 jungle
fillbiome ~0 ~28 ~-32 ~31 ~51 ~-1 jungle
fillbiome ~0 ~28 ~0 ~31 ~51 ~31 jungle
fillbiome ~0 ~28 ~32 ~31 ~51 ~63 jungle
fillbiome ~0 ~52 ~-64 ~31 ~75 ~-33 jungle
fillbiome ~0 ~52 ~-32 ~31 ~75 ~-1 jungle
fillbiome ~0 ~52 ~0 ~31 ~75 ~31 jungle
fillbiome ~0 ~52 ~32 ~31 ~75 ~63 jungle
fillbiome ~32 ~-20 ~-64 ~63 ~3 ~-33 jungle
fillbiome ~32 ~-20 ~-32 ~63 ~3 ~-1 jungle
fillbiome ~32 ~-20 ~0 ~63 ~3 ~31 jungle
fillbiome ~32 ~-20 ~32 ~63 ~3 ~63 jungle
fillbiome ~32 ~4 ~-64 ~63 ~27 ~-33 jungle
fillbiome ~32 ~4 ~-32 ~63 ~27 ~-1 jungle
fillbiome ~32 ~4 ~0 ~63 ~27 ~31 jungle
fillbiome ~32 ~4 ~32 ~63 ~27 ~63 jungle
fillbiome ~32 ~28 ~-64 ~63 ~51 ~-33 jungle
fillbiome ~32 ~28 ~-32 ~63 ~51 ~-1 jungle
fillbiome ~32 ~28 ~0 ~63 ~51 ~31 jungle
fillbiome ~32 ~28 ~32 ~63 ~51 ~63 jungle
fillbiome ~32 ~52 ~-64 ~63 ~75 ~-33 jungle
fillbiome ~32 ~52 ~-32 ~63 ~75 ~-1 jungle
fillbiome ~32 ~52 ~0 ~63 ~75 ~31 jungle
fillbiome ~32 ~52 ~32 ~63 ~75 ~63 jungle
setworldspawn ~ ~1 ~14 180 0
gamerule respawn_radius 2
forceload remove ~-77 ~-77 ~77 ~77
tellraw @a[gamemode=creative] {"text":"Spawn is up.","color":"gold"}
