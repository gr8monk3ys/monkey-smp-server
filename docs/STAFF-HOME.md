# The staff page at home

The staff page (docs/LIVE.md, "The staff page") on the owner's own Linux machine, for the people he lets into his
private Tailscale network and nobody else. The page keeps its own logins, with two-step login. No port is opened, no
DNS record is made and the house's address stays private.

```
phone or laptop, with Tailscale on
  --> https://MACHINE.TAILNET.ts.net   Tailscale's private network; its certificate
  --> tailscaled on the box            `tailscale serve`
  --> 127.0.0.1:8131                   monkey-staff-web.service: a Caddy that listens on this machine only
  --> 127.0.0.1:8130                   monkey-panel.service: the logins and the controls
```

Someone has to be in the network **and** have a login. Being in the network alone shows the login page.

## When

After Season 1's release is on the box (Sun 24 Jan in the plan, relaunch/platform.md): the scripts come with that
release. The launch doesn't wait for this. Until then staff work in game and over RCON. The move script
(`move.sh rebuild-minecraft`, gr8monk3ys/discord-server) leaves the staff page's jobs off, which is right: step 4 starts them.

## Set it up (once, about 15 minutes)

These are the owner's steps. Run each command on the box.

**Before you sign up:** Tailscale's free Personal plan has up to 6 users and is for non-commercial use only. Monkey SMP
has a store, so decide which plan fits before step 2. The cheapest paid one, Standard, was $8 a user a month on 22 Dec
2026 (https://tailscale.com/pricing). Someone you only share the box with uses their own account.

1. Install Tailscale and Caddy (Arch). Step 4 stops if Caddy is older than 2.11.4; this brings the whole box up to
   date, so do it while nobody plays.

   ```sh
   sudo pacman -Syu --needed tailscale caddy
   ```

2. Start Tailscale and sign in. The second command prints a link: open it and sign in, which makes your account the
   first time. Turn on two-step login for the account you sign in with, since it lets people into the network.

   ```sh
   sudo systemctl enable --now tailscaled
   sudo tailscale up
   ```

   Then, on the Machines page of Tailscale's admin console, open the box's menu (the three dots) and choose **Disable
   Key Expiry**. Otherwise the box drops out of the network after 180 days and the page stops loading.

3. Give the box a plain name if its name says something private. The next steps put `MACHINE.TAILNET.ts.net` in the
   public list of certificates, where anyone can read the name (not open the page).

   ```sh
   sudo tailscale set --hostname=monkeybox
   ```

4. Start the page. It ends with `next: sudo tailscale serve --bg 8131`. If a visit with no login gets in, it takes the
   page away again and says so.

   ```sh
   sudo sh /srv/monkey/repo/deploy/monkey-staff-home.sh --install
   ```

5. Share it with your network. The first time, it prints a link that asks to turn on HTTPS for your network: open it
   and agree. It stays on after a restart.

   ```sh
   sudo tailscale serve --bg 8131
   ```

6. Make your login. It prints a link, good once, for 24 hours. Skip this if you had a login on the old server and its
   files came over with the move: the logins came too.

   ```sh
   sudo sh /srv/monkey/repo/deploy/monkey-staff.sh --add-user lorenzo owner
   ```

7. Put the Tailscale app on your phone, sign in with the same account and turn it on. Open the link from step 6 there,
   set your password, log in, and turn on two-step login in the menu at the top right. Until you do, an owner's login
   works as a moderator's.

8. Check it. Every line should be free of `PROBLEM`.

   ```sh
   sudo sh /srv/monkey/repo/deploy/monkey-staff-home.sh --check
   ```

The page is at `https://MACHINE.TAILNET.ts.net`, which steps 4 and 8 print in full.

## Let another staff member in

1. First narrow what a shared person can reach: by default that is every port on the box, SSH included. In Tailscale's
   admin console, on the Access controls page, find the `"grants"` list and replace the one entry in it that allows
   everything (`"src": ["*"], "dst": ["*"]`) with these two. Leave the rest of the file. People you share with
   (`autogroup:shared`) then reach port 443 only:

   ```json
   {"src": ["autogroup:member"], "dst": ["*"], "ip": ["*"]},
   {"src": ["autogroup:shared"], "dst": ["*"], "ip": ["443"]},
   ```

2. On the Machines page, share the box with them (Share, then an invite link). They get this one machine and nothing
   else of your network.

3. Make their login (`moderator`, `admin` or `owner`) and pass its link on privately:

   ```sh
   sudo sh /srv/monkey/repo/deploy/monkey-staff.sh --add-user NAME moderator
   ```

To take someone out, disable their login on the page's Users tab and stop sharing the machine in the console.

## Later

- **After a release** that changes the staff page's Python or its settings, run step 4 again. The page itself (its
  look) updates with every deploy.
- **Backups from the page** need the root helper, as on the old server: `sudo sh
  /srv/monkey/repo/deploy/monkey-staff.sh --install-helper` (docs/LIVE.md, "Root's own copies", first).
- **When the box changes networks** nothing changes: the page answers again at the same address once the box is online.
- **Never** run `tailscale funnel` for it: that shows the login page to the whole internet. `--check` says `PROBLEM`
  if it is on.
- **Turn it off:** the logins and the history stay.

  ```sh
  sudo tailscale serve --https=443 off
  sudo sh /srv/monkey/repo/deploy/monkey-staff-home.sh --remove
  ```

## If it doesn't open

| What you see | What to do |
|---|---|
| The address doesn't load at all | Tailscale is off on the phone, or the box is off or waiting for its disk password |
| It stopped loading after months | The box's Tailscale key ran out (step 2): `sudo tailscale up --force-reauth`, at the box itself, then turn key expiry off |
| 502, or "the page does not answer" in `--check` | `journalctl -u monkey-staff-web -u monkey-panel -n 30`, then step 4 again |
| 403 with an empty page | It was opened by something other than its `ts.net` name |
| "No reading yet" | The status job runs every 2 minutes. Longer than that: `journalctl -u monkey-staff -n 30` |
| Lost the password, or the phone with the codes | `sudo sh /srv/monkey/repo/deploy/monkey-staff.sh --reset-link NAME`; another owner can turn two-step login off |

Where this was read, 22 Dec 2026: Tailscale's docs for [Serve](https://tailscale.com/docs/features/tailscale-serve), the
[serve command](https://tailscale.com/docs/reference/tailscale-cli/serve),
[HTTPS](https://tailscale.com/docs/how-to/set-up-https-certificates),
[key expiry](https://tailscale.com/docs/features/access-control/key-expiry) and
[sharing](https://tailscale.com/docs/features/sharing). The page's web server was tried with the real Caddy and the real
panel; the Tailscale steps have not been run on the box yet.
