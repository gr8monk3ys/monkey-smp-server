// The Status tab: reads staff.json (tools/staff_status.py, kept by the shell: useStatus) and draws it. It can only
// read. The verdict comes first, as a mark and a word and a sentence; the numbers below are the evidence for it.
import type { ReactNode } from "react";
import { LOW_DISK, agoMs, currentVerdict, isFresh, useStatus, type VerdictKind } from "../../lib/status";
import { Mark, Message, Panel, Panels, cx, type MarkKind } from "../../ui/kit";
import Charts from "./charts";
import { Cards, Heatmap } from "./cards";
import { PlayerCards, StaffWeek } from "./people";
import { Advice, Problems } from "./problems";
import { Timeline } from "./timeline";

const CRITICAL_DISK = 0.05;
const CLOCK = new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" });
const one = (n: number) => n.toFixed(1);
const gb = (kib: number) => kib / 1048576;
const diskGb = (bytes: number) => bytes / 1073741824;

const WORD_COLOUR: Record<VerdictKind, string> = {
  good: "text-ok", busy: "text-warn", slow: "text-bad", off: "text-bone-2", unknown: "text-bone-2",
};

/** A meter: how much of a whole is used, as a flat bar (SVG attributes only). */
function Meter({ share, kind }: { share: number; kind?: "busy" | "slow" }) {
  const fill = kind === "slow" ? "fill-bad" : kind === "busy" ? "fill-warn" : "fill-sage";
  return (
    <svg className="mt-1 block h-1.5 w-full" viewBox="0 0 100 6" preserveAspectRatio="none" aria-hidden="true" shapeRendering="crispEdges">
      <rect className="fill-leaf-2" width={100} height={6} />
      <rect className={fill} width={Math.min(100, Math.max(0, share * 100))} height={6} />
    </svg>
  );
}

/** One number: its label, the figure big, its unit, a line under it and optionally a meter. */
function Stat({ label, value, unit, small, meter, word }: { label: string; value?: ReactNode; unit?: string; small?: string; meter?: ReactNode; word?: boolean }) {
  return (
    <div className="min-w-0">
      <dt className="text-sm text-sage">{label}</dt>
      <dd className="m-0">
        <div className="flex flex-wrap items-baseline gap-x-1.5 wrap-anywhere">
          <span className={word ? "flex items-center gap-2 text-lg font-bold text-bone" : "text-3xl leading-tight font-bold text-bone"}>{value}</span>
          {unit && <span className="text-sage">{unit}</span>}
        </div>
        {meter}
        {small && <small className="block text-sm text-sage">{small}</small>}
      </dd>
    </div>
  );
}

function Stats({ children }: { children: ReactNode }) {
  return <dl className="m-0 grid grid-cols-1 gap-x-6 gap-y-4 xs:grid-cols-2">{children}</dl>;
}

function Skeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="flex flex-col gap-3" aria-hidden="true">
      {Array.from({ length: rows }, (_, i) => <i key={i} className="skeleton" />)}
    </div>
  );
}

function Machine({ d }: { d: any }) {
  const host = d.host || {};
  const history: any[] = d.history || [];
  const cpu = history.length ? history[history.length - 1][5] : null;
  const stats: ReactNode[] = [];
  if (host.memory) {
    const used = host.memory.total - host.memory.available;
    stats.push(<Stat key="mem" label="Memory in use" value={one(gb(used))} unit={`of ${Math.round(gb(host.memory.total))} GB`} meter={<Meter share={used / host.memory.total} />} />);
  }
  if (host.swap && host.swap.total) {
    const used = host.swap.total - host.swap.free;
    stats.push(<Stat key="swap" label="Swap in use" value={one(gb(used))} unit={`of ${one(gb(host.swap.total))} GB`} />);
  }
  // CPU in use since the reading before (the history's sixth number), the same number the chart draws; the load
  // average stays as the line under it, since it also counts work waiting for a turn.
  if (typeof cpu === "number" || host.load) {
    const threads = host.threads || 0;
    const load = host.load ? `Load ${host.load[0].toFixed(2)} over 1 minute${threads ? `, on ${threads} threads` : ""}` : "";
    stats.push(
      typeof cpu === "number"
        ? <Stat key="cpu" label="CPU in use" value={String(Math.round(cpu))} unit="%" small={load} meter={<Meter share={cpu / 100} />} />
        : <Stat key="cpu" label="CPU in use" value="reading at the next check" word small={load} />,
    );
  }
  if (host.disk) {
    const free = host.disk.free / host.disk.total;
    const kind = free < CRITICAL_DISK ? "slow" : free < LOW_DISK ? "busy" : undefined;
    stats.push(<Stat key="disk" label="Disk free" value={String(Math.round(diskGb(host.disk.free)))} unit={`of ${Math.round(diskGb(host.disk.total))} GB`} meter={<Meter share={1 - free} kind={kind} />} />);
  }
  if (!stats.length) stats.push(<Stat key="none" label="Numbers" value="No reading" word />);
  return (
    <Panel title="The machine">
      <Stats>{stats}</Stats>
    </Panel>
  );
}

export default function StatusTab({ active }: { active: boolean }) {
  const s = useStatus();
  const d = s.data;
  const now = s.now;
  const v = currentVerdict(s);
  const fresh = isFresh(s);

  const nobody = fresh && d.online && d.players && d.players.count === 0;
  const alerts: string[] = [];
  const crashed = d && d.problems && d.problems.crashes && d.problems.crashes[0];
  if (fresh && crashed) alerts.push(`The server crashed ${agoMs(now - Date.parse(crashed.when))}.`);
  if (fresh && d.backups && d.backups.offsite === "failing") alerts.push("Off-site backups are failing.");
  const disk = d && d.host && d.host.disk;
  const free = disk && disk.total ? disk.free / disk.total : null;
  if (fresh && free !== null && free < LOW_DISK) alerts.push(`The disk is nearly full: ${Math.round(free * 100)}% free.`);

  const kind: VerdictKind = v ? v.kind : "unknown";
  const checked = d ? new Date(d.checked) : null;
  const dark = v !== null && (kind === "off" || (kind === "unknown" && !(fresh && d.online)));

  return (
    <>
      <section className="mb-8 flex flex-col gap-3" aria-live="polite" aria-label="How the server is">
        {/* The spawn, edge to edge under the leaves; the gate at dusk when the server is off or can't be read. */}
        <div className="world -mt-11 mb-2 flex h-60 items-end mx-[calc(50%-50cqw)] px-[calc(50cqw-50%)] pb-5 sm:h-72 lg:-mt-14 lg:h-80">
          {dark
            ? <img src="/img/gate-1920.webp" srcSet="/img/gate-960.webp 960w, /img/gate-1920.webp 1920w" sizes="100vw" alt="" className="object-[50%_30%]" />
            : <img src="/img/spawn-1600.webp" srcSet="/img/spawn-960.webp 960w, /img/spawn-1600.webp 1600w, /img/spawn-2400.webp 2400w" sizes="100vw" alt="" className="object-[50%_78%]" />}
          <div className="relative flex min-w-0 items-center gap-3 sm:gap-5">
            <span className="flex bg-ink p-2 sm:p-3"><Mark kind={kind as MarkKind} className="size-7! sm:size-11!" /></span>
            <h1 className={cx("on-world min-w-0 text-[2.05rem]! leading-none xs:text-[2.6rem]! sm:text-7xl!", WORD_COLOUR[kind])}>{v ? v.word : "Checking"}</h1>
          </div>
        </div>
        <p className="max-w-[40em] text-xl leading-snug text-bone">{v ? v.text : "Asking the server how it is doing."}</p>
        {checked && (
          <p className="text-sage">{`Checked ${agoMs(now - checked.getTime())}, at ${CLOCK.format(checked)}`}</p>
        )}
        {nobody && <p className="text-sage">Nobody is on, so the server has little to do. These numbers will look different with a crowd.</p>}
        {alerts.length > 0 && <Message kind="warn">{alerts.join(" ")}</Message>}
        {d && s.trouble && <Message kind="warn">{s.trouble}</Message>}
      </section>

      {d ? (
        <div className="flex flex-col gap-4">
          <Cards d={d} now={now} />
          <Advice data={d} />
          <Panel title="Over time">
            <Charts data={d} />
          </Panel>
          <Panels>
            <Heatmap d={d} />
            <Timeline d={d} />
          </Panels>
          <Panels>
            <PlayerCards d={d} active={active} />
            <StaffWeek active={active} />
          </Panels>
          <Panels>
            <Problems data={d} now={now} />
            <Machine d={d} />
          </Panels>
        </div>
      ) : (
        !s.loaded && (
          <Panels>
            <Panel title="Players online"><Skeleton rows={2} /></Panel>
            <Panel title="Ticks a second"><Skeleton rows={2} /></Panel>
            <Panel title="Recent problems"><Skeleton rows={1} /></Panel>
          </Panels>
        )
      )}
    </>
  );
}

