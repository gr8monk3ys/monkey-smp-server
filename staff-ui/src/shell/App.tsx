// The staff page's frame: the header (with the server's status word on every tab and the account menu), the tabs
// (a rail on a wide screen, a sideways-scrolling row on a phone) and the open tab. The hash says which tab is open
// (#players), as the old page did, so links and the back button keep working.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity, ClipboardList, FolderOpen, KeyRound, Puzzle, ScrollText, Server, SlidersHorizontal, Terminal, UsersRound,
  type LucideIcon,
} from "lucide-react";
import { get } from "../lib/api";
import { roleAtLeast, SessionProvider, useSession as useSessionLike, type Me, type Role } from "../lib/session";
import { currentVerdict, StatusProvider, useStatus, agoMs } from "../lib/status";
import { cx, Mark } from "../ui/kit";
import { Account } from "./Account";
import { TABS, tabName } from "./tabs";

const ICONS: Record<string, LucideIcon> = {
  status: Activity, players: UsersRound, console: Terminal, reports: ClipboardList, server: Server,
  settings: SlidersHorizontal, mods: Puzzle, modcfg: ScrollText, files: FolderOpen, users: KeyRound,
};

const CLOCK = new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" });

function useHashTab(ids: string[]) {
  const read = useCallback(() => {
    const wanted = location.hash.slice(1);
    return ids.includes(wanted) ? wanted : "status";
  }, [ids]);
  const [tab, setTab] = useState(read);
  useEffect(() => {
    const on = () => setTab(read());
    window.addEventListener("hashchange", on);
    on();
    return () => window.removeEventListener("hashchange", on);
  }, [read]);
  return tab;
}

export function App() {
  const [me, setMe] = useState<Me | null>(null);
  const [meError, setMeError] = useState(false);
  const loadMe = useCallback(() => {
    get<Me>("/api/me").then((m) => {
      setMe(m);
      setMeError(false);
    }, () => setMeError(true));
  }, []);
  useEffect(loadMe, [loadMe]);
  const session = useMemo(() => ({ me, can: (need: Role) => roleAtLeast(me?.role, need), refresh: loadMe }), [me, loadMe]);

  return (
    <SessionProvider value={session}>
      <StatusProvider>
        <Frame meError={meError} />
      </StatusProvider>
    </SessionProvider>
  );
}

function Frame({ meError }: { meError: boolean }) {
  const { me } = useSessionLike();
  const visible = useMemo(
    () => TABS.filter((t) => !t.need || roleAtLeast(me?.role, t.need)).map((t) => ({ ...t, label: tabName(t, me?.server_type) })),
    [me],
  );
  const ids = useMemo(() => visible.map((t) => t.id), [visible]);
  const current = useHashTab(ids);
  // A tab stays mounted once opened: an open file, a typed command or a search survives a look elsewhere.
  const [opened, setOpened] = useState<Set<string>>(() => new Set([current]));
  useEffect(() => setOpened((s) => (s.has(current) ? s : new Set(s).add(current))), [current]);
  const main = useRef<HTMLElement>(null);
  const first = useRef(true);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    window.scrollTo({ top: 0 });
  }, [current]);

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
      <a href="#main" className="btn btn-primary fixed left-3 top-3 z-50 -translate-y-24 focus:translate-y-0">Skip to content</a>
      <Rail tabs={visible} current={current} />
      {/* A container, so a picture in a tab can reach both edges of it (100cqw). */}
      <div className="@container flex min-w-0 flex-col">
        <TopBar tabs={visible} current={current} />
        <main id="main" ref={main} tabIndex={-1} className="mx-auto w-full max-w-[84rem] grow px-4 pb-16 pt-11 outline-none sm:px-6 lg:px-10 lg:pt-14">
          {meError && (
            <p className="msg msg-error mb-4" role="alert">
              The page couldn't ask who you are, so buttons that need a role stay off. Reload to try again.
            </p>
          )}
          {visible.map((t) =>
            opened.has(t.id) ? (
              <div key={t.id} hidden={t.id !== current} id={`tab-${t.id}`}>
                <t.component active={t.id === current} />
              </div>
            ) : null,
          )}
        </main>
        <Bedrock />
      </div>
    </div>
  );
}

function Brand({ className, small }: { className?: string; small?: boolean }) {
  return (
    <a href="#status" aria-label="Monkey SMP staff" className={cx("shrink-0 text-bone no-underline hover:text-bone", className)}>
      {small ? (
        // On a phone the mark alone: the row has the status word and the account menu to fit.
        <img src="/img/monkey.svg" alt="" width={36} height={36} className="pixelated size-9" />
      ) : (
        <>
          <img src="/img/logo.png" alt="" width={176} height={32} className="pixelated h-8 w-44" />
          <span className="mt-1.5 block font-display text-sm leading-none text-sage">Staff</span>
        </>
      )}
    </a>
  );
}

/** The bottom of the page, on a phone and a tablet: there is no rail there, so bedrock is here. */
function Bedrock() {
  return (
    <footer className="layer layer-bedrock mt-24 px-4 pb-8 pt-6 sm:px-6 lg:hidden">
      <Thief className="absolute bottom-[calc(100%-4px)] right-6 w-24" />
      <p className="fine">Every change here is logged with your name. Keep the address and your password to yourself.</p>
    </footer>
  );
}

const Thief = ({ className }: { className?: string }) => (
  <img src="/img/thief-sit.webp" alt="" width={480} height={628} className={cx("pointer-events-none h-auto", className)} loading="lazy" />
);

/** The status word and its mark, linked to the Status tab, in the header of every tab. */
function Pulse() {
  const status = useStatus();
  const v = currentVerdict(status);
  useEffect(() => {
    document.title = v ? `${v.word}: Monkey SMP staff` : "Monkey SMP staff";
  }, [v?.word]); // eslint-disable-line react-hooks/exhaustive-deps
  const checked = status.data ? new Date(status.data.checked) : null;
  return (
    <a href="#status" className="flex min-h-11 min-w-0 items-center gap-2.5 text-bone no-underline hover:text-bone hover:underline hover:decoration-gold hover:decoration-2 hover:underline-offset-4" aria-live="polite">
      <span className="sr-only">Server: </span>
      <Mark kind={v?.kind ?? "unknown"} className="size-3.5" />
      <span className="min-w-0 truncate font-bold">{v?.word ?? "Checking"}</span>
      {checked && (
        <span className="meta hidden truncate sm:inline">
          checked {agoMs(status.now - checked.getTime())}, {CLOCK.format(checked)}
        </span>
      )}
    </a>
  );
}

function TopBar({ tabs, current }: { tabs: typeof TABS; current: string }) {
  return (
    <div className="sticky top-0 z-30 bg-shade">
      <header className="flex items-center gap-2 px-4 py-2.5 sm:gap-3 sm:px-6 lg:px-10">
        <Brand small className="lg:hidden" />
        <div className="ml-auto flex min-w-0 items-center gap-2 lg:ml-0">
          <Pulse />
        </div>
        <div className="ml-auto hidden lg:block" />
        <Account />
      </header>
      <PhoneTabs tabs={tabs} current={current} />
      <div className="canopy" aria-hidden="true" />
    </div>
  );
}

/** On a phone: one row of tabs that scrolls sideways, the open one kept in view. */
function PhoneTabs({ tabs, current }: { tabs: typeof TABS; current: string }) {
  const row = useRef<HTMLElement>(null);
  useEffect(() => {
    const nav = row.current;
    const a = nav?.querySelector<HTMLElement>('[aria-current="page"]');
    if (!nav || !a) return;
    // Only the row moves: scrollIntoView would move the page too.
    const r = nav.getBoundingClientRect();
    const b = a.getBoundingClientRect();
    if (b.left < r.left) nav.scrollLeft -= r.left - b.left + 16;
    else if (b.right > r.right) nav.scrollLeft += b.right - r.right + 16;
  }, [current, tabs.length]);
  return (
    <nav ref={row} aria-label="Sections" className="flex gap-1 overflow-x-auto px-2 [scrollbar-width:none] lg:hidden">
      {tabs.map((t) => (
        <a
          key={t.id}
          href={`#${t.id}`}
          aria-current={t.id === current ? "page" : undefined}
          className={cx(
            "shrink-0 whitespace-nowrap border-b-4 px-3 pb-2 pt-1 font-bold no-underline",
            t.id === current ? "border-gold text-bone" : "border-transparent text-sage hover:text-bone",
          )}
        >
          {t.label}
        </a>
      ))}
    </nav>
  );
}

/** On a wide screen: the tabs in a rail on the left, grouped by job, down through the ground (app.css, "the rail"). */
const LAYERS = [
  { group: "Watching", look: "pb-14 short:pb-9" },
  { group: "Running", look: "layer layer-dirt pb-14 pt-5 short:pb-9" },
  { group: "Owner", look: "layer layer-bedrock grow pt-5" },
] as const;

function Rail({ tabs, current }: { tabs: typeof TABS; current: string }) {
  const rail = useRef<HTMLElement>(null);
  useEffect(() => {
    // On a screen too short for the whole rail, keep the open tab in it. Only the rail moves, as with PhoneTabs.
    const box = rail.current;
    const link = box?.querySelector("[aria-current]");
    if (!box || !link) return;
    const a = link.getBoundingClientRect();
    const r = box.getBoundingClientRect();
    if (a.top < r.top) box.scrollTop -= r.top - a.top + 16;
    else if (a.bottom > r.bottom) box.scrollTop += a.bottom - r.bottom + 16;
  }, [current, tabs]);
  return (
    <aside ref={rail} className="sticky top-0 hidden h-dvh overflow-y-auto bg-shade [scrollbar-width:thin] lg:block">
      <div className="flex min-h-full flex-col">
        <Brand className="px-5 pb-5 pt-4 short:pb-3" />
        <nav aria-label="Sections" className="flex grow flex-col">
          {LAYERS.map(({ group, look }) => {
            const mine = tabs.filter((t) => t.group === group);
            return (
              <div key={group} className={cx("flex flex-col px-3", look)}>
                {mine.length > 0 && <p className="mb-1 px-3.5 text-sm text-sage">{group}</p>}
                <ul className="m-0 flex list-none flex-col p-0">
                  {mine.map((t) => {
                    const Icon = ICONS[t.id];
                    return (
                      <li key={t.id}>
                        <a href={`#${t.id}`} aria-current={t.id === current ? "page" : undefined} className="rail-link">
                          {Icon && <Icon aria-hidden="true" className="size-[18px] shrink-0" strokeWidth={2.25} />}
                          {t.label}
                        </a>
                      </li>
                    );
                  })}
                </ul>
                {group === "Owner" && (
                  <div className="mt-auto flex items-end gap-2 pb-4 pl-3.5 pt-4 short:hidden">
                    <p className="text-xs text-sage">Every change here is logged with your name.</p>
                    <Thief className="rail-thief w-20 shrink-0" />
                  </div>
                )}
              </div>
            );
          })}
        </nav>
      </div>
    </aside>
  );
}
