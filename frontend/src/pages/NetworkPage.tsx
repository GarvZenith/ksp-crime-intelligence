import { Component, useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import ForceGraph2D from "react-force-graph-2d";
import ForceGraph3D from "react-force-graph-3d";

import { getNetwork } from "../api";
import type { GraphNode, Network } from "../api/types";
import { Badge, PageHeader, Panel } from "../components/ui/core";

/**
 * Gang colours. Known demo gangs ko fixed colour milta hai; koi bhi NAYA gang
 * name (real data) automatically palette se ek stable colour pa jata hai —
 * isliye real dataset lagane par yahan koi code change nahi karna padta.
 */
const PALETTE = ["#22d3ee", "#f43f5e", "#f59e0b", "#34d399", "#a78bfa",
                 "#60a5fa", "#f472b6", "#fbbf24", "#4ade80", "#c084fc"];

const KNOWN_GANGS: Record<string, string> = {
  "Silk Board Gang": "#22d3ee",
  "Highway 48 Network": "#f43f5e",
  "Old City Syndicate": "#f59e0b",
  "Cyber Cell X": "#34d399",
  "Port Road Cartel": "#a78bfa",
};

const GANG_COLORS = new Proxy(KNOWN_GANGS, {
  get(target, key: string) {
    if (key in target) return target[key];
    if (!key || key === "null" || key === "undefined") return "#64748b";
    let h = 0;
    for (let i = 0; i < key.length; i++) h = (h * 31 + key.charCodeAt(i)) >>> 0;
    return PALETTE[h % PALETTE.length];
  },
}) as Record<string, string>;

/** 3D render crash ho to auto 2D par gir jao — demo kabhi blank nahi. */
class GraphErrorBoundary extends Component<
  { onError: () => void; children: ReactNode }, { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch() { this.props.onError(); }
  render() { return this.state.failed ? null : this.props.children; }
}

export default function NetworkPage() {
  const [net, setNet] = useState<Network | null>(null);
  const [selected, setSelected] = useState<GraphNode | null>(null);
  const [mode3d, setMode3d] = useState(true);
  const wrapRef = useRef<HTMLDivElement>(null);
  const fgRef = useRef<any>(null);
  const [size, setSize] = useState({ w: 0, h: 520 });
  // hover callout card (sketch-style: node -> leader line -> glass card)
  const [hoverNode, setHoverNode] = useState<any>(null);
  const [hoverPos, setHoverPos] = useState<{ x: number; y: number } | null>(null);

  useEffect(() => { getNetwork().then(setNet); }, []);

  // Node ki screen position har frame track karo (camera ghoomta rehta hai)
  useEffect(() => {
    if (!hoverNode) { setHoverPos(null); return; }
    let raf = 0;
    const track = () => {
      const fg = fgRef.current;
      if (fg && hoverNode.x !== undefined) {
        try {
          const p = fg.graph2ScreenCoords(hoverNode.x, hoverNode.y, hoverNode.z ?? 0);
          setHoverPos({ x: p.x, y: p.y });
        } catch { /* ignore */ }
      }
      raf = requestAnimationFrame(track);
    };
    raf = requestAnimationFrame(track);
    return () => cancelAnimationFrame(raf);
  }, [hoverNode]);

  useEffect(() => {
    const measure = () => {
      if (wrapRef.current) setSize({ w: wrapRef.current.clientWidth, h: 520 });
    };
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, []);

  // Cinematic setup: neon bloom + slow auto-rotate + spread-out clusters
  // GUARD: onEngineStop baar-baar fire hota hai — bloom pass sirf EK baar add ho,
  // warna passes stack ho ke screen white/overexposed ho jati hai.
  const didSetup = useRef(false);
  const setup3d = useCallback(() => {
    if (didSetup.current) return;
    didSetup.current = true;
    const fg = fgRef.current;
    if (!fg) return;
    try {
      fg.d3Force("charge")?.strength(-140);           // clusters spread out
      const controls = fg.controls();
      controls.autoRotate = true;                      // slow cinematic orbit
      controls.autoRotateSpeed = 0.6;
      fg.cameraPosition({ x: 0, y: 0, z: 420 });
      // halka neon glow (bloom) — fail ho to bina glow ke chalega
      import("three/examples/jsm/postprocessing/UnrealBloomPass.js")
        .then(({ UnrealBloomPass }) => {
          const bloom = new UnrealBloomPass(undefined as any, 0.5, 0.35, 0.3);
          fg.postProcessingComposer().addPass(bloom);
        })
        .catch(() => undefined);
    } catch { /* optional polish — core graph phir bhi chalega */ }
  }, []);

  const graphData = useMemo(() => {
    if (!net) return { nodes: [], links: [] };
    return {
      nodes: net.nodes.map((n) => ({ ...n })),
      links: net.edges.map((e) => ({ source: e.source, target: e.target, weight: e.weight })),
    };
  }, [net]);

  const colorOf = (n: any) => GANG_COLORS[n.gang] ?? "#64748b";

  return (
    <div>
      <PageHeader
        title="Network Analysis"
        sub="Co-offending link graph · organized crime structures · 3D relational view"
        right={<Badge level="HIGH">{net?.components?.length ?? 0} ACTIVE GROUPS</Badge>}
      />

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-4">
        <Panel
          className="xl:col-span-3 !p-1 overflow-hidden"
          right={
            <div className="flex gap-1">
              {[true, false].map((m) => (
                <button
                  key={String(m)}
                  onClick={() => {
                    didSetup.current = false;
                    setHoverNode(null);   // mode switch par purana callout hata do
                    setMode3d(m);
                  }}
                  className={`rounded-md border px-2.5 py-1 font-mono text-[10px] font-bold transition-all ${
                    mode3d === m
                      ? "border-cyan/40 bg-cyan/10 text-cyan"
                      : "border-edge text-slate-500 hover:text-slate-300"
                  }`}
                >
                  {m ? "3D" : "2D"}
                </button>
              ))}
            </div>
          }
        >
          <div ref={wrapRef} className="relative h-[520px] rounded-lg">
            {net && size.w > 0 && (
              mode3d ? (
                <GraphErrorBoundary onError={() => setMode3d(false)}>
                  <ForceGraph3D
                    ref={fgRef}
                    graphData={graphData}
                    width={size.w}
                    height={size.h}
                    backgroundColor="#04070f"
                    onEngineStop={setup3d}
                    cooldownTicks={120}
                    nodeLabel={() => ""}
                    onNodeHover={(n: any) => setHoverNode(n ?? null)}
                    nodeColor={colorOf}
                    nodeVal={(n: any) => Math.max(3, n.case_count / 3)}
                    nodeResolution={16}
                    nodeOpacity={0.95}
                    linkColor={(l: any) => colorOf(typeof l.source === "object" ? l.source : { gang: null })}
                    linkWidth={(l: any) => Math.min(2.5, l.weight * 0.7)}
                    linkOpacity={0.5}
                    linkDirectionalParticles={3}
                    linkDirectionalParticleSpeed={0.004}
                    linkDirectionalParticleWidth={1.8}
                    onNodeClick={(n: any) => {
                      setSelected(n as GraphNode);
                      const fg = fgRef.current;
                      if (fg) fg.controls().autoRotate = false; // click ke baad rotation ruk jaye
                    }}
                    showNavInfo={false}
                  />
                </GraphErrorBoundary>
              ) : (
                <ForceGraph2D
                  ref={fgRef}
                  graphData={graphData}
                  width={size.w}
                  height={size.h}
                  backgroundColor="#04070f"
                  nodeLabel={() => ""}
                  onNodeHover={(n: any) => setHoverNode(n ?? null)}
                  nodeCanvasObject={(n: any, ctx, scale) => {
                    const r = Math.max(4, n.case_count / 4);
                    const col = colorOf(n);
                    // glow halo
                    const grad = ctx.createRadialGradient(n.x, n.y, r * 0.3, n.x, n.y, r * 2.6);
                    grad.addColorStop(0, col + "66");
                    grad.addColorStop(1, "transparent");
                    ctx.fillStyle = grad;
                    ctx.beginPath(); ctx.arc(n.x, n.y, r * 2.6, 0, 2 * Math.PI); ctx.fill();
                    // core
                    ctx.fillStyle = col;
                    ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, 2 * Math.PI); ctx.fill();

                    // HAR node par naam — pehle sirf 20+ cases walon par tha
                    const fontSize = Math.max(9, 11 / scale);
                    ctx.font = `${fontSize}px JetBrains Mono, monospace`;
                    ctx.textAlign = "center";
                    ctx.textBaseline = "bottom";
                    const label = String(n.name);
                    const ty = n.y - r - 3 / scale;
                    // halka backdrop taaki naam links ke upar bhi readable rahe
                    const w = ctx.measureText(label).width;
                    ctx.fillStyle = "rgba(4,7,15,0.72)";
                    ctx.fillRect(n.x - w / 2 - 2, ty - fontSize, w + 4, fontSize + 3);
                    ctx.fillStyle = "#e2e8f0";
                    ctx.fillText(label, n.x, ty);
                  }}
                  // click/hover ke liye node ka actual hit-area
                  nodePointerAreaPaint={(n: any, color, ctx) => {
                    const r = Math.max(4, n.case_count / 4);
                    ctx.fillStyle = color;
                    ctx.beginPath(); ctx.arc(n.x, n.y, r + 4, 0, 2 * Math.PI); ctx.fill();
                  }}
                  linkColor={(l: any) => colorOf(typeof l.source === "object" ? l.source : { gang: null }) + "55"}
                  linkWidth={(l: any) => Math.min(3, l.weight * 0.6)}
                  linkDirectionalParticles={2}
                  linkDirectionalParticleSpeed={0.005}
                  onNodeClick={(n: any) => setSelected(n as GraphNode)}
                />
              )
            )}

            {/* ---- sketch-style hover callout: node -> leader line -> card ----
                 3D aur 2D dono modes mein kaam karta hai ---- */}
            {hoverNode && hoverPos && (() => {
              const CARD_W = 264, CARD_H = 210;
              const flipX = hoverPos.x + 70 + CARD_W > size.w;   // right edge par flip
              const flipY = hoverPos.y - 90 - CARD_H < 0;        // top edge par flip
              const cx = flipX ? hoverPos.x - 70 - CARD_W : hoverPos.x + 70;
              const cy = flipY ? hoverPos.y + 90 : hoverPos.y - 90 - CARD_H;
              const anchorX = flipX ? cx + CARD_W : cx;          // card ka nazdeeki corner
              const anchorY = flipY ? cy : cy + CARD_H;
              const col = GANG_COLORS[hoverNode.gang ?? ""] ?? "#64748b";
              return (
                <div className="pointer-events-none absolute inset-0 z-10">
                  <svg className="absolute inset-0 h-full w-full">
                    <line x1={hoverPos.x} y1={hoverPos.y} x2={anchorX} y2={anchorY}
                      stroke={col} strokeWidth="1.5" opacity="0.9" />
                    <circle cx={hoverPos.x} cy={hoverPos.y} r="4" fill="none"
                      stroke={col} strokeWidth="1.5" />
                    <circle cx={anchorX} cy={anchorY} r="2.5" fill={col} />
                  </svg>
                  <div
                    className="absolute rounded-xl border bg-panel/90 p-3 backdrop-blur-md"
                    style={{ left: cx, top: cy, width: CARD_W, borderColor: col + "66",
                             boxShadow: `0 0 24px ${col}33` }}
                  >
                    <div className="flex items-center gap-3">
                      <div
                        className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg border font-mono text-sm font-bold"
                        style={{ borderColor: col + "88", color: col, background: col + "14" }}
                      >
                        {String(hoverNode.name).split(" ").map((w: string) => w[0]).join("")}
                      </div>
                      <div className="min-w-0">
                        <div className="truncate font-mono text-[13px] font-bold text-slate-100">
                          {hoverNode.name}
                        </div>
                        <div className="truncate text-[10px]" style={{ color: col }}>
                          {hoverNode.gang ?? "Unaffiliated"}
                        </div>
                      </div>
                    </div>
                    <div className="mt-2 space-y-1 font-mono text-[10px] text-slate-400">
                      <div className="flex justify-between gap-2">
                        <span className="shrink-0 text-slate-500">AGE / SEX</span>
                        <span className="text-slate-200">{hoverNode.dossier?.age} / {hoverNode.dossier?.gender}</span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="shrink-0 text-slate-500">ADDRESS</span>
                        <span className="truncate text-right text-slate-200">{hoverNode.dossier?.address}</span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="shrink-0 text-slate-500">PHONE</span>
                        <span className="text-slate-200">{hoverNode.dossier?.phone}</span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="shrink-0 text-slate-500">FINGERPRINT</span>
                        <span className="text-slate-200">{hoverNode.dossier?.fingerprint_id}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-500">LINKED CASES</span>
                        <span className="text-slate-200">{hoverNode.case_count}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-500">ASSOCIATES</span>
                        <span className="text-slate-200">{hoverNode.degree}</span>
                      </div>
                    </div>
                    <div className="mt-2 border-t border-edge pt-1.5 text-center text-[9px] uppercase tracking-widest"
                      style={{ color: col }}>
                      Click node → full criminal record
                    </div>
                  </div>
                </div>
              );
            })()}
          </div>
        </Panel>

        <div className="space-y-4">
          <Panel title="Criminal Record" right={selected && <Badge level="HIGH">ON FILE</Badge>}>
            {selected ? (() => {
              const col = GANG_COLORS[selected.gang ?? ""] ?? "#64748b";
              const d = selected.dossier;
              return (
                <div className="space-y-3 text-[12px]">
                  <div className="flex items-center gap-3">
                    <div
                      className="flex h-14 w-14 shrink-0 items-center justify-center rounded-lg border font-mono text-base font-bold"
                      style={{ borderColor: col + "88", color: col, background: col + "14" }}
                    >
                      {selected.name.split(" ").map((w) => w[0]).join("")}
                    </div>
                    <div className="min-w-0">
                      <div className="truncate font-mono text-[15px] font-bold text-slate-100">{selected.name}</div>
                      <div className="text-[11px]" style={{ color: col }}>{selected.gang ?? "Unaffiliated"}</div>
                      <div className="font-mono text-[10px] text-slate-500">
                        {d?.age} yrs · {d?.gender} · ID #{selected.id}
                      </div>
                    </div>
                  </div>

                  {d && (
                    <div className="space-y-1 rounded-lg border border-edge bg-base/50 p-2.5 font-mono text-[10px]">
                      <div className="flex justify-between gap-2">
                        <span className="shrink-0 text-slate-500">ADDRESS</span>
                        <span className="text-right text-slate-300">{d.address}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-500">PHONE</span>
                        <span className="text-slate-300">{d.phone}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-500">FINGERPRINT ID</span>
                        <span className="text-slate-300">{d.fingerprint_id}</span>
                      </div>
                    </div>
                  )}

                  <div className="grid grid-cols-2 gap-2">
                    <div className="rounded-lg border border-edge bg-base/60 p-2 text-center">
                      <div className="font-mono text-xl font-bold text-slate-100">{selected.case_count}</div>
                      <div className="text-[10px] uppercase tracking-wider text-slate-500">Linked Cases</div>
                    </div>
                    <div className="rounded-lg border border-edge bg-base/60 p-2 text-center">
                      <div className="font-mono text-xl font-bold text-slate-100">{selected.degree}</div>
                      <div className="text-[10px] uppercase tracking-wider text-slate-500">Associates</div>
                    </div>
                  </div>

                  {d && (
                    <div>
                      <div className="panel-title mb-1.5">Charged Cases</div>
                      <div className="max-h-44 space-y-1.5 overflow-y-auto pr-1">
                        {d.charged_cases.map((c) => (
                          <div key={c.fir_number} className="rounded-md border border-edge/70 bg-base/40 p-2">
                            <div className="flex items-center justify-between">
                              <span className="font-mono text-[11px] text-cyan">{c.fir_number}</span>
                              <Badge level={c.severity >= 4 ? "HIGH" : "MEDIUM"}>{c.severity}</Badge>
                            </div>
                            <div className="mt-0.5 flex items-center justify-between text-[10px]">
                              <span className="text-slate-300">{c.crime_type} · {c.year}</span>
                              <span className={c.status === "Convicted" ? "text-danger" : "text-slate-500"}>
                                {c.status}
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              );
            })() : (
              <p className="text-[12px] text-slate-500">
                Kisi glowing node par hover karo quick dossier ke liye, click karo full
                criminal record ke liye. Drag se rotate, scroll se zoom.
              </p>
            )}
          </Panel>

          <Panel title="Detected Associations">
            <div className="space-y-2">
              {net?.components?.map((c, i) => {
                const gang = net.nodes.find((n) => c.members.includes(n.id))?.gang ?? `Group ${i + 1}`;
                return (
                  <div key={i} className="flex items-center gap-2 text-[12px]">
                    <span className="h-2 w-2 rounded-full" style={{ background: GANG_COLORS[gang ?? ""] ?? "#64748b" }} />
                    <span className="flex-1 truncate text-slate-300">{gang}</span>
                    <span className="font-mono text-[11px] text-slate-500">{c.size} members</span>
                  </div>
                );
              })}
            </div>
            <p className="mt-3 text-[10px] leading-relaxed text-slate-600">
              Associations co-offending records se automatically detect hui hain — Excel
              silos mein ye connections invisible the.
            </p>
          </Panel>
        </div>
      </div>
    </div>
  );
}
