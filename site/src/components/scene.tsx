/** A painted picture of the real spawn build (marketing/art), at the widths public/img has it in. `alt` is empty where
 * the words beside it already say what it shows. */
export function Scene({ name, widths, size, sizes = "100vw", alt = "", first = false, phone }: {
  name: string; widths: number[]; size: [number, number]; sizes?: string; alt?: string; first?: boolean;
  /** Another picture for a tall screen. */
  phone?: { name: string; widths: number[] };
}) {
  const set = (n: string, ws: number[]) => ws.map((w) => `/img/${n}-${w}.webp ${w}w`).join(", ");
  return (
    <picture>
      {phone && <source media="(max-width: 760px)" srcSet={set(phone.name, phone.widths)} sizes="100vw" />}
      <img src={`/img/${name}-${widths.at(-1)}.webp`} srcSet={set(name, widths)} sizes={sizes} alt={alt}
        width={size[0]} height={size[1]} loading={first ? undefined : "lazy"} fetchPriority={first ? "high" : undefined}
        decoding="async" />
    </picture>
  );
}
