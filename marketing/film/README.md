# Filming the server

Films the packaged server in the real game, on GitHub's runners, so nobody has to sit and record it. Push a branch
named `film/<anything>` and the Film workflow boots the server from this repo, starts a Minecraft client beside it,
and films every shot in `shots.py`. The takes and stills land on a throwaway branch, `film-out-rig` for a branch called `film/rig`.

It's the real build with stand-in players: mannequins at the stalls, and bots (`bot.js`) for the auctions and the
fight. Say so wherever a film from it is shown.

| File | What |
|---|---|
| `shots.py` | The shot list: where the camera goes, what is on screen, what happens on which tick. |
| `direct.py` | What `shots.py` talks to the server and the camera with. |
| `mod/` | The camera: a small Fabric mod, for this job only. It draws exactly three frames a game tick, so a film is an even 60 frames a second however slow the runner is. |
| `skins.py` | Paints the stand-ins' skins. |
| `run.sh` | What the workflow runs. It turns off online mode and the plugins a film doesn't need, on its own copy. |
| `music.py` | The trailer's music, note by note, for FluidSynth and the FluidR3 sound font (MIT licence). |
| `cut.py` | Cuts the trailer from the takes, with its words and the music. |

To cut the trailer from a run's takes:

```sh
git clone --depth 1 -b film-out-rig <this repo> film-out
python3 marketing/film/music.py music.mid
fluidsynth -ni -g 0.6 -r 48000 -F music.wav FluidR3_GM.sf2 music.mid
python3 marketing/film/cut.py film-out music.wav trailer.mp4
```

The painted pictures on the site are not from here. They're `marketing/art`: `scene.py` renders the same spawn
(`tools/spawn.py`) in Blender with our own block textures, `monkey.py` the thief, `strata.py` the ground between the
front page's layers, and `cards.py` the link preview and the banners.
