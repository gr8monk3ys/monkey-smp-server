import copy

import pytest

import store
from repo import REPO


def test_generated_files_are_current():
    """Edit tools/store.py's tables, then run it; the configs and the packages page are never edited by hand."""
    for path, body in store.outputs(REPO).items():
        assert path.read_text(encoding="utf-8") == body, f"{path.name} is stale: run python tools/store.py"


def test_the_catalog_has_no_problems():
    assert store.problems() == []


def test_everything_granted_is_cosmetic():
    """No package or rank may grant homes, kits, fly, money, keys or anything else that changes play."""
    for p in store.packages():
        for cmd in p["initial"] + p["renewal"]:
            parts = cmd.split()
            assert parts[:3] == ["lp", "user", "{username}"], cmd
            if parts[3] == "permission":
                assert parts[5].startswith(store.COSMETIC_NODES), cmd
            else:
                allowed = {r["id"] for r in store.RANKS} | {store.PASS_GROUP, store.STARTER_GROUP}
                assert parts[3] == "parent" and parts[5] in allowed, cmd
    # The Starter's group may only stand in for a cosmetic rank: its whole setup is inheriting one.
    setup = [c for c in store.luckperms_commands() if f" {store.STARTER_GROUP} " in c + " "]
    assert setup == [f"lp creategroup {store.STARTER_GROUP}", f"lp group {store.STARTER_GROUP} parent add ember"]


@pytest.mark.parametrize("bad", ["essentials.fly", "essentials.sethome.multiple.vip", "ultracosmetics.gadgets.tsunami",
                                 "ultracosmetics.treasurechests.buykey", "huskclaims.claim_blocks.1000"])
def test_a_gameplay_permission_on_a_rank_is_caught(monkeypatch, bad):
    monkeypatch.setattr(store, "rank_nodes", lambda r: [bad])
    assert any(bad in p for p in store.problems())


def test_cape_shaped_holiday_and_earned_cosmetics_are_never_sold(monkeypatch):
    for category, name in [("Particle-Effects", "SuperHero"), ("Pets", "Pumpling")]:
        shop = copy.deepcopy(store.SHOP)
        shop.setdefault(category, []).append(name)
        monkeypatch.setattr(store, "SHOP", shop)
        assert any("never sold" in p for p in store.problems()), name
        monkeypatch.undo()
    monkeypatch.setattr(store, "SHOP_TAGS", [*store.SHOP_TAGS, "founder"])
    assert any("earned only" in p for p in store.problems())


def test_a_name_ultracosmetics_lacks_is_caught(monkeypatch):
    shop = copy.deepcopy(store.SHOP)
    shop["Pets"].append("Phantom")
    monkeypatch.setattr(store, "SHOP", shop)
    assert "Pets Phantom isn't an UltraCosmetics cosmetic" in store.problems()


def test_gameplay_categories_and_random_boxes_are_off():
    config = store.ultracosmetics_config()
    for category in store.UC_OFF:
        assert f"  {category}: false" in config
    assert "TreasureChests:\n  Enabled: false" in config
    assert "Allow-Purchase: false" in config and "GENERIC_ARMOR: 2" not in config
    for name in store.CAPE_LIKE["Particle-Effects"]:
        assert f"  {name}:\n    Enabled: false" in config


def test_each_cosmetic_is_sold_one_way_and_ranks_climb():
    """A one-off never duplicates a rank or pass reward, and each rank costs more than the one below."""
    assert store.problems() == []
    monthly = [r["monthly"] for r in store.RANKS]
    lifetime = [r["lifetime"] for r in store.RANKS]
    assert monthly == sorted(monthly) and lifetime == sorted(lifetime)
    assert all(life >= 5 * month for life, month in zip(lifetime, monthly, strict=True))


def test_the_pass_rewards_every_tier_and_sells_no_skips():
    assert sorted(store.PREMIUM_TRACK) == list(range(1, 31))
    names = [p["name"].lower() for p in store.packages()]
    assert not any(word in n.split() for n in names for word in ("tier", "tiers", "skip", "xp", "boost"))


def test_the_pass_group_grants_only_the_premium_track():
    lines = [c for c in store.luckperms_commands() if c.startswith(f"lp group {store.PASS_GROUP} ")]
    assert lines == [f"lp group {store.PASS_GROUP} permission set {store.PASS_PERMISSION} true"]


def test_nothing_sold_or_given_is_broken_on_bedrock(monkeypatch):
    """Every cosmetic works for Bedrock players through Geyser; the ones that don't are never handed out."""
    have = store.assigned()
    for category, names in store.NOT_ON_BEDROCK.items():
        assert not any((category, n) in have for n in names), names
    ranks = copy.deepcopy(store.RANKS)
    ranks[-1]["cosmetics"]["Projectile-Effects"].append("MagicCrit")
    monkeypatch.setattr(store, "RANKS", ranks)
    assert any("not on Bedrock" in p for p in store.problems())


def test_the_starters_ember_time_is_kept_apart_from_a_subscription():
    # LuckPerms merges temp time on one group, and `removetemp` with no duration takes all of it. The Starter's 30 days
    # live on a group of their own (which inherits Ember), so its expiry or refund can't end a paid subscription.
    starter = next(p for p in store.packages() if p["name"].endswith("Starter (pass + 30 days of Ember)"))
    monthly = next(p for p in store.packages() if p["name"] == "Ember (monthly)")
    grant = f"lp user {{username}} parent addtemp {store.STARTER_GROUP} 32d accumulate"
    take = f"lp user {{username}} parent removetemp {store.STARTER_GROUP}"
    assert store.STARTER_GROUP != "ember" and grant in starter["initial"]
    assert starter["expiry"] == [take] and take in starter["refund"]
    every = [c for p in (starter, monthly) for e in ("initial", "renewal", "expiry", "refund") for c in p[e]]
    assert not [c for c in starter["initial"] + starter["expiry"] + starter["refund"] if " ember " in c + " "]
    assert all(store.STARTER_GROUP not in c for c in monthly["expiry"] + monthly["refund"]), every
    lp = store.luckperms_commands()
    assert lp.index(f"lp creategroup {store.STARTER_GROUP}") > lp.index("lp creategroup ember")
    assert f"lp group {store.STARTER_GROUP} parent add ember" in lp
