import L from "leaflet";
import { useEffect, useMemo, useState } from "react";
import {
  CircleMarker, MapContainer, Marker, Popup, TileLayer,
  Tooltip as LTooltip, useMapEvents,
} from "react-leaflet";

import { getDistricts, getHotspots, getMapPoints, getRiskMap } from "../api";
import type { District, DistrictRisk, Hotspot, MapPoint } from "../api/types";
import { Badge, PageHeader, Panel } from "../components/ui/core";

const TYPE_COLORS: Record<string, string> = {
  Theft: "#22d3ee", Burglary: "#f59e0b", "Vehicle Theft": "#3b82f6",
  "Chain Snatching": "#a78bfa", Robbery: "#f43f5e", Assault: "#fb7185",
  Cybercrime: "#34d399", Fraud: "#facc15", "Drug Offense": "#f472b6",
  Extortion: "#f97316", Kidnapping: "#e879f9", Murder: "#ef4444",
};

const TIME_WINDOWS = [
  { label: "All Hours", from: 0, to: 24 },
  { label: "Night 00–06", from: 0, to: 6 },
  { label: "Morning 06–12", from: 6, to: 12 },
  { label: "Afternoon 12–18", from: 12, to: 18 },
  { label: "Evening 18–24", from: 18, to: 24 },
];

const hotspotIcon = (radiusPx: number) =>
  L.divIcon({
    className: "",
    html: `<div class="hotspot-ring" style="width:${radiusPx}px;height:${radiusPx}px"></div>`,
    iconSize: [radiusPx, radiusPx],
    iconAnchor: [radiusPx / 2, radiusPx / 2],
  });

/** Current zoom track karta hai taaki markers zoom-in par bade ho jayein. */
function ZoomWatcher({ onZoom }: { onZoom: (z: number) => void }) {
  const map = useMapEvents({ zoomend: () => onZoom(map.getZoom()) });
  useEffect(() => { onZoom(map.getZoom()); }, [map, onZoom]);
  return null;
}

export default function MapView() {
  const [points, setPoints] = useState<MapPoint[]>([]);
  const [hotspots, setHotspots] = useState<Hotspot[]>([]);
  const [districts, setDistricts] = useState<District[]>([]);
  const [risk, setRisk] = useState<DistrictRisk[]>([]);
  const [windowIdx, setWindowIdx] = useState(0);
  const [showHotspots, setShowHotspots] = useState(true);
  const [showRisk, setShowRisk] = useState(false);
  const [zoom, setZoom] = useState(7);

  useEffect(() => {
    getMapPoints().then(setPoints);
    getHotspots().then((h) => setHotspots(h.hotspots));
    getDistricts().then(setDistricts);
    getRiskMap().then((r) => setRisk(r.districts));
  }, []);

  const tw = TIME_WINDOWS[windowIdx];
  const filtered = useMemo(
    () => points.filter((p) => {
      const h = new Date(p.occurred_at).getHours();
      return h >= tw.from && h < tw.to;
    }),
    [points, tw],
  );

  return (
    <div>
      <PageHeader
        title="Geo Intelligence"
        sub="Spatiotemporal crime clusters · district drill-down · red-zone monitoring"
        right={<Badge level="HIGH">{hotspots.length} ACTIVE HOTSPOTS</Badge>}
      />

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-4">
        <Panel className="xl:col-span-3 !p-2">
          <div className="h-[540px] overflow-hidden rounded-lg">
            <MapContainer center={[14.5, 76.2]} zoom={7} className="h-full w-full" preferCanvas>
              <TileLayer
                url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
                attribution="&copy; OpenStreetMap &copy; CARTO"
              />
              <ZoomWatcher onZoom={setZoom} />

              {/* incident layer — zoom-in par markers bade hote hain aur
                  transparent hit-area (stroke weight) click aasan banata hai */}
              {filtered.map((p) => {
                const color = TYPE_COLORS[p.type] ?? "#94a3b8";
                const base = 3 + p.severity * 0.7;
                const radius = base * (zoom >= 13 ? 2.2 : zoom >= 11 ? 1.7 : zoom >= 9 ? 1.3 : 1);
                return (
                  <CircleMarker
                    key={p.id}
                    center={[p.lat, p.lon]}
                    radius={radius}
                    // bada transparent stroke = bada clickable area
                    pathOptions={{
                      color, fillColor: color, fillOpacity: 0.75,
                      weight: 10, opacity: 0.001,
                    }}
                    eventHandlers={{
                      mouseover: (e) => e.target.setStyle({ fillOpacity: 1, weight: 12 }),
                      mouseout: (e) => e.target.setStyle({ fillOpacity: 0.75, weight: 10 }),
                    }}
                  >
                    <Popup>
                      <div className="min-w-[170px]">
                        <div className="font-mono text-[12px] font-bold" style={{ color }}>
                          {p.type}
                        </div>
                        <div className="mt-1 flex justify-between font-mono text-[10px] text-slate-400">
                          <span>SEVERITY</span><span className="text-slate-200">{p.severity} / 5</span>
                        </div>
                        <div className="flex justify-between font-mono text-[10px] text-slate-400">
                          <span>OCCURRED</span>
                          <span className="text-slate-200">
                            {new Date(p.occurred_at).toLocaleDateString("en-IN")}
                          </span>
                        </div>
                        <div className="flex justify-between font-mono text-[10px] text-slate-400">
                          <span>TIME</span>
                          <span className="text-slate-200">
                            {new Date(p.occurred_at).toLocaleTimeString("en-IN",
                              { hour: "2-digit", minute: "2-digit" })}
                          </span>
                        </div>
                      </div>
                    </Popup>
                  </CircleMarker>
                );
              })}
              {/* pulsing hotspot rings */}
              {showHotspots && hotspots.map((h) => (
                <Marker
                  key={h.cluster_id}
                  position={[h.centroid.lat, h.centroid.lon]}
                  icon={hotspotIcon(Math.min(90, 30 + h.incident_count / 18))}
                >
                  <Popup>
                    <div className="min-w-[190px]">
                      <div className="font-mono text-[12px] font-bold text-danger">
                        HOTSPOT #{h.cluster_id}
                      </div>
                      <div className="mt-1 space-y-0.5 font-mono text-[10px] text-slate-400">
                        <div className="flex justify-between">
                          <span>INCIDENTS</span><span className="text-slate-200">{h.incident_count}</span>
                        </div>
                        <div className="flex justify-between">
                          <span>PEAK WINDOW</span><span className="text-slate-200">{h.peak_window}</span>
                        </div>
                        <div className="flex justify-between">
                          <span>AVG SEVERITY</span><span className="text-slate-200">{h.avg_severity}</span>
                        </div>
                        <div className="flex justify-between">
                          <span>RADIUS</span><span className="text-slate-200">{h.radius_km} km</span>
                        </div>
                      </div>
                      <div className="mt-1.5 border-t border-edge pt-1.5">
                        <div className="text-[9px] uppercase tracking-wider text-slate-500">Dominant types</div>
                        <div className="mt-1 flex flex-wrap gap-1">
                          {h.dominant_types.map((t) => (
                            <span key={t.type}
                              className="rounded-full border border-danger/40 bg-danger/10 px-1.5 py-0.5 font-mono text-[9px] text-danger">
                              {t.type} · {t.count}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>
                  </Popup>
                </Marker>
              ))}
              {/* risk choropleth (district circles) */}
              {showRisk && risk.map((r) => (
                <CircleMarker
                  key={r.district_id}
                  center={[r.lat, r.lon]}
                  radius={8 + r.risk_score / 5}
                  pathOptions={{
                    color: r.risk_level === "HIGH" ? "#f43f5e" : r.risk_level === "MEDIUM" ? "#f59e0b" : "#34d399",
                    fillOpacity: 0.12, weight: 1.5, dashArray: "4 4",
                  }}
                >
                  <LTooltip direction="top">
                    <span className="font-mono text-[11px]">{r.district} · risk {r.risk_score}</span>
                  </LTooltip>
                </CircleMarker>
              ))}
            </MapContainer>
          </div>
        </Panel>

        <div className="space-y-4">
          <Panel title="Temporal Filter">
            <input
              type="range" min={0} max={TIME_WINDOWS.length - 1} step={1}
              value={windowIdx}
              onChange={(e) => setWindowIdx(Number(e.target.value))}
              className="w-full accent-cyan"
            />
            <div className="mt-1 text-center font-mono text-[12px] text-cyan">{tw.label}</div>
            <div className="mt-1 text-center text-[11px] text-slate-500">
              {filtered.length} incidents visible
            </div>
            <p className="mt-2 text-[10px] leading-relaxed text-slate-600">
              Slider ghumao — hotspots time ke saath shift hote dikhenge (raat = burglary
              clusters, subah = chain snatching).
            </p>
          </Panel>

          <Panel title="Layers">
            {[
              { label: "Pulsing Hotspot Rings", val: showHotspots, set: setShowHotspots },
              { label: "District Risk Overlay", val: showRisk, set: setShowRisk },
            ].map((l) => (
              <label key={l.label} className="mb-2 flex cursor-pointer items-center justify-between text-[12px] text-slate-300">
                {l.label}
                <input type="checkbox" checked={l.val} onChange={(e) => l.set(e.target.checked)} className="accent-cyan" />
              </label>
            ))}
          </Panel>

          <Panel title="Top Hotspots">
            <div className="space-y-2">
              {hotspots.slice(0, 4).map((h) => (
                <div key={h.cluster_id} className="flex items-center gap-2 text-[11px]">
                  <span className="pulse-dot shrink-0" style={{ transform: "scale(0.7)" }} />
                  <span className="flex-1 text-slate-300">
                    #{h.cluster_id} · {h.dominant_types[0]?.type}
                  </span>
                  <span className="font-mono text-slate-500">{h.incident_count}</span>
                  <Badge level={h.avg_severity >= 3 ? "HIGH" : "MEDIUM"}>{h.peak_window}</Badge>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      </div>
    </div>
  );
}
