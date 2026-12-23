# Product

<!-- impeccable:product-schema 1 -->

This record is for the public website in `site/` (playmonkeysmp.com). The rest of the repo is the server package; its
own docs are `README.md`, `docs/` and `GLOSSARY.md`.

## Platform

web

## Users

- **Newcomers first:** Java and Bedrock players who arrive from videos, server lists or a friend, often on a phone,
  deciding in a few seconds whether this server is worth an evening. Many are under 18.
- **Players coming back** for the address, a rule, a command, the week's event or what changed.
- **Creators** checking the terms for the Media rank and codes, and anyone taking the logo and banners.

## Product purpose

Monkey SMP is a free lifesteal economy server for Minecraft Java and Bedrock, with no mods, run by Lorenzo and Diego
Scaturchio in ten-week seasons. The site turns a curious visitor into a player: it shows the place, explains what
hearts and money do, and gets them to the right address for their edition. It is also the reference for the rules, the
commands and the season. Success is a visitor who joins without having to ask how.

## Positioning

- Kill a player and you keep one of their hearts. Mobs, falls and lava take none.
- An economy that starts at $0 for everyone: a server shop with fixed prices, and an auction house.
- Ten weeks with a border that opens, then closes, and a finale. Then a new world.
- The store sells cosmetics only.

The facts and numbers are in `docs/relaunch/` (`season-1.md`, `lifesteal.md`, `economy.md`, `rules.md`). When the site
and those files disagree, the site is wrong.

## Operating context

- Next.js, built as a static site with bun and deployed on Vercel from `site/` (`site/README.md`). Every page reads in
  full without JavaScript.
- `site/config.json` holds every link, the server address and the launch time. `tools/site_links.py --built` fails when
  a built page drifts from it: links keep `data-link` and launch times `data-launch` for that check, and the scripts in
  `site/src/components/` rely on the ids `address`, `copy`, `countdown` and `launch-label`.
- While `STORE_URL` is empty, store links go to the Discord and say so.
- Until Season I closes on 23 January 2027, a strip on the inner pages and `/season-1` tell its players what happens
  next.

## Constraints

- Mojang's usage rules: no paid advantages, and the footer's disclaimer stays on every page.
- All ages. WCAG 2.2 AA contrast, keyboard and screen reader use, real text, and a layout that works from 320 px wide.
- Never invented: player counts, reviews, uptime, or scenes from the server that didn't happen on it. Filmed scenes with
  stand-in players say so.
