// A small street map: OpenStreetMap tiles under your lines and markers, with drag, wheel, pinch and +/− zoom. No map library:
// tiles are plain images placed by Web Mercator maths (lib/outdoors.ts). With `streets` off it draws the lines on a plain grid, so
// nothing about where you went leaves TrackCal until you choose the street map.
import { t } from "@/lib/i18n";
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import { TILE, TILE_ATTRIBUTION, fit, latAt, lonAt, tileUrl, worldX, worldY, type LatLon } from "@/lib/outdoors";

export type MapLine = { points: LatLon[]; tone?: "route" | "plan" | "heat" | "trail" | "ghost"; width?: number };
export type MapMarker = { at: LatLon; kind: "start" | "end" | "me" | "point" | "km"; label?: string };
type View = { zoom: number; x: number; y: number };   // x, y: the centre in world pixels at this zoom
const MIN_ZOOM = 3, MAX_ZOOM = 18;

export function StreetMap({ lines, markers = [], fitTo, streets, interactive = true, onTap, height = 320, label, follow, className = "" }: {
  lines: MapLine[]; markers?: MapMarker[]; fitTo?: LatLon[]; streets: boolean; interactive?: boolean; onTap?: (at: LatLon) => void;
  height?: number; label: string; follow?: LatLon | null; className?: string;
}) {
  const box = useRef<HTMLDivElement>(null), [width, setWidth] = useState(360);
  const [view, setView] = useState<View | null>(null);
  const drag = useRef<{ id: number; x: number; y: number; moved: number; start: View } | null>(null), pinch = useRef<Map<number, { x: number; y: number }>>(new Map()), pinchStart = useRef<{ d: number; zoom: number } | null>(null);
  useLayoutEffect(() => {
    const el = box.current; if (!el) return;
    const measure = () => setWidth(Math.max(200, el.clientWidth));
    measure();
    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(measure) : null; ro?.observe(el);
    return () => ro?.disconnect();
  }, []);
  // Fit the map to the route (or the given points) when they change.
  const fitKey = useMemo(() => JSON.stringify((fitTo ?? lines.flatMap(l => l.points)).filter((_, i, a) => i === 0 || i === a.length - 1 || i % 25 === 0)), [fitTo, lines]);
  useEffect(() => {
    const pts = fitTo ?? lines.flatMap(l => l.points);
    const f = fit(pts.length ? pts : [], width, height, 32, pts.length === 1 ? 16 : 17);
    setView({ zoom: f.zoom, x: worldX(f.lon, f.zoom), y: worldY(f.lat, f.zoom) });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fitKey, width, height]);
  // Keep the person in view while recording.
  useEffect(() => {
    if (!follow || !view) return;
    const px = worldX(follow[1], view.zoom), py = worldY(follow[0], view.zoom);
    if (Math.abs(px - view.x) > width * 0.3 || Math.abs(py - view.y) > height * 0.3) setView({ ...view, x: px, y: py });
  }, [follow, view, width, height]);

  if (!view) return <div ref={box} className={`street-map ${className}`} style={{ height }} />;
  const { zoom } = view, left = view.x - width / 2, top = view.y - height / 2;
  const toScreen = (p: LatLon): [number, number] => [worldX(p[1], zoom) - left, worldY(p[0], zoom) - top];
  const tiles: { key: string; x: number; y: number; src: string }[] = [];
  if (streets) {
    const n = 2 ** zoom;
    for (let ty = Math.floor(top / TILE); ty <= Math.floor((top + height) / TILE); ty++) {
      if (ty < 0 || ty >= n) continue;
      for (let tx = Math.floor(left / TILE); tx <= Math.floor((left + width) / TILE); tx++) {
        const wrapped = ((tx % n) + n) % n;
        tiles.push({ key: `${zoom}/${tx}/${ty}`, x: tx * TILE - left, y: ty * TILE - top, src: tileUrl(zoom, wrapped, ty) });
      }
    }
  }
  const zoomBy = (dz: number, cx = width / 2, cy = height / 2) => setView(v => {
    if (!v) return v;
    const z = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, v.zoom + dz)); if (z === v.zoom) return v;
    const k = 2 ** (z - v.zoom), wx = v.x - width / 2 + cx, wy = v.y - height / 2 + cy;   // keep the point under the cursor still
    return { zoom: z, x: wx * k - cx + width / 2, y: wy * k - cy + height / 2 };
  });
  const down = (e: ReactPointerEvent) => {
    if (!interactive) return;
    (e.currentTarget as HTMLElement).setPointerCapture?.(e.pointerId);
    pinch.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pinch.current.size === 2) { const [a, b] = [...pinch.current.values()]; pinchStart.current = { d: Math.hypot(a.x - b.x, a.y - b.y), zoom: view.zoom }; drag.current = null; return; }
    drag.current = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: 0, start: view };
  };
  const move = (e: ReactPointerEvent) => {
    if (pinch.current.has(e.pointerId)) pinch.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pinchStart.current && pinch.current.size === 2) {
      const [a, b] = [...pinch.current.values()], ratio = Math.hypot(a.x - b.x, a.y - b.y) / Math.max(1, pinchStart.current.d);
      const want = pinchStart.current.zoom + Math.round(Math.log2(ratio));
      if (want !== view.zoom) zoomBy(want - view.zoom);
      return;
    }
    const d = drag.current; if (!d || d.id !== e.pointerId) return;
    const dx = e.clientX - d.x, dy = e.clientY - d.y; d.moved = Math.max(d.moved, Math.hypot(dx, dy));
    if (d.moved > 4) setView({ ...d.start, x: d.start.x - dx, y: d.start.y - dy });
  };
  const up = (e: ReactPointerEvent) => {
    pinch.current.delete(e.pointerId); if (pinch.current.size < 2) pinchStart.current = null;
    const d = drag.current; drag.current = null;
    if (d && d.id === e.pointerId && d.moved <= 6 && onTap) {
      const r = box.current!.getBoundingClientRect(), sx = e.clientX - r.left, sy = e.clientY - r.top;
      onTap([+latAt(top + sy, zoom).toFixed(6), +lonAt(left + sx, zoom).toFixed(6)]);
    }
  };
  const scale = (() => { // a scale bar of a round number of metres, about 70 px wide
    const mpp = 156543.03392 * Math.cos(latAt(view.y, zoom) * Math.PI / 180) / 2 ** zoom;
    const nice = [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000].find(m => m / mpp >= 60) ?? 50000;
    return { metres: nice, px: nice / mpp };
  })();
  return <div ref={box} className={`street-map ${streets ? "has-streets" : "no-streets"} ${onTap ? "is-tappable" : ""} ${className}`} style={{ height }}
    role="img" aria-label={label} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}
    onWheel={interactive ? e => { const r = box.current!.getBoundingClientRect(); if (Math.abs(e.deltaY) > 4) zoomBy(e.deltaY < 0 ? 1 : -1, e.clientX - r.left, e.clientY - r.top); } : undefined}>
    {streets && <div className="street-tiles" aria-hidden="true">{tiles.map(tl => <img key={tl.key} src={tl.src} alt="" width={TILE} height={TILE} draggable={false} loading="lazy" decoding="async" referrerPolicy="strict-origin-when-cross-origin" style={{ transform: `translate(${tl.x}px, ${tl.y}px)` }} />)}</div>}
    <svg className="street-lines" width={width} height={height} viewBox={`0 0 ${width} ${height}`} aria-hidden="true">
      {lines.map((l, i) => l.points.length > 1 && <polyline key={i} className={`map-line map-line-${l.tone ?? "route"}`} points={l.points.map(p => toScreen(p).map(v => v.toFixed(1)).join(",")).join(" ")} strokeWidth={l.width} />)}
      {markers.map((m, i) => { const [x, y] = toScreen(m.at); return <g key={i} className={`map-marker map-marker-${m.kind}`} transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`}>
        {m.kind === "me" ? <><circle r="14" className="me-halo" /><circle r="7" /></> : m.kind === "km" ? <><circle r="9" /><text dy="3.5">{m.label}</text></> : <circle r={m.kind === "point" ? 5 : 7} />}
      </g>; })}
    </svg>
    {interactive && <div className="street-zoom"><button type="button" aria-label={t("Zoom in")} onPointerDown={e => e.stopPropagation()} onClick={() => zoomBy(1)}>+</button><button type="button" aria-label={t("Zoom out")} onPointerDown={e => e.stopPropagation()} onClick={() => zoomBy(-1)}>−</button></div>}
    <div className="street-scale" aria-hidden="true"><span style={{ width: scale.px }} />{scale.metres >= 1000 ? `${scale.metres / 1000} km` : `${scale.metres} m`}</div>
    {streets && <a className="street-credit" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer" onPointerDown={e => e.stopPropagation()}>{TILE_ATTRIBUTION}</a>}
  </div>;
}

/** The "show streets" switch, with what it means for privacy. */
export function StreetsToggle({ on, onChange }: { on: boolean; onChange: (on: boolean) => void }) {
  return <label className="streets-toggle"><input type="checkbox" checked={on} onChange={e => onChange(e.target.checked)} /> <span><strong>{t("Show streets")}</strong>
    <small>{t("Loads map pictures of this area from OpenStreetMap. Your route itself is never sent.")}</small></span></label>;
}
