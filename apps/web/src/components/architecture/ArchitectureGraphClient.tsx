"use client";

import { useMemo, useState } from "react";
import { RiskBadge } from "@/components/ui/RiskBadge";
import type { ArchitectureEdge, ArchitectureNode, RiskLevel } from "@/types/legacyx";

interface ArchitectureGraphClientProps {
  nodes: ArchitectureNode[];
  edges: ArchitectureEdge[];
}

const NODE_WIDTH = 148;
const NODE_HEIGHT = 60;

const RISK_STROKE: Record<RiskLevel, string> = {
  critical: "#c23b4f",
  high: "#d17e45",
  medium: "#bda24b",
  low: "#565e6d",
};

export function ArchitectureGraphClient({
  nodes,
  edges,
}: ArchitectureGraphClientProps) {
  const [selectedId, setSelectedId] = useState<string>(nodes[1]?.id ?? nodes[0]?.id ?? "");

  const nodeMap = useMemo(() => {
    const map = new Map<string, ArchitectureNode>();
    nodes.forEach((n) => map.set(n.id, n));
    return map;
  }, [nodes]);

  const selected = nodeMap.get(selectedId) ?? nodes[0];

  const inbound = useMemo(
    () =>
      edges
        .filter((e) => e.to === selected?.id)
        .map((e) => ({ edge: e, node: nodeMap.get(e.from) }))
        .filter((item): item is { edge: ArchitectureEdge; node: ArchitectureNode } =>
          Boolean(item.node),
        ),
    [edges, nodeMap, selected],
  );

  const outbound = useMemo(
    () =>
      edges
        .filter((e) => e.from === selected?.id)
        .map((e) => ({ edge: e, node: nodeMap.get(e.to) }))
        .filter((item): item is { edge: ArchitectureEdge; node: ArchitectureNode } =>
          Boolean(item.node),
        ),
    [edges, nodeMap, selected],
  );

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Interactive Dependency Topology */}
        <section
          aria-label="Sample dependency graph"
          className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] xl:col-span-8"
        >
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-subtle)] px-5 py-4">
            <div>
              <h2 className="text-sm font-semibold text-[var(--text-primary)]">
                Dependency Topology (Interactive Sample)
              </h2>
              <p className="mt-0.5 text-xs text-[var(--text-muted)]">
                Select a module node to inspect coupling, blast radius, and connections.
              </p>
            </div>
            <div className="flex items-center gap-3 text-[11px] text-[var(--text-muted)]">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-[#c23b4f]" aria-hidden="true" />
                Critical
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-[#d17e45]" aria-hidden="true" />
                High
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-[#bda24b]" aria-hidden="true" />
                Medium
              </span>
            </div>
          </div>

          <div className="overflow-x-auto p-4">
            <svg
              viewBox="0 0 920 340"
              role="img"
              aria-label="Interactive architecture dependency graph showing sample modules and edges"
              className="h-auto w-full min-w-[680px] rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)]"
            >
              <defs>
                <marker
                  id="arrow-muted"
                  viewBox="0 0 10 10"
                  refX="9"
                  refY="5"
                  markerWidth="6"
                  markerHeight="6"
                  orient="auto-start-reverse"
                >
                  <path d="M 0 0 L 10 5 L 0 10 z" fill="#474754" />
                </marker>
                <marker
                  id="arrow-active"
                  viewBox="0 0 10 10"
                  refX="9"
                  refY="5"
                  markerWidth="6"
                  markerHeight="6"
                  orient="auto-start-reverse"
                >
                  <path d="M 0 0 L 10 5 L 0 10 z" fill="#c23b4f" />
                </marker>
              </defs>

              {/* Edges */}
              {edges.map((edge, idx) => {
                const src = nodeMap.get(edge.from);
                const dst = nodeMap.get(edge.to);
                if (!src || !dst) return null;

                const isHighlighted =
                  edge.from === selected?.id || edge.to === selected?.id;
                const x1 = src.x + NODE_WIDTH / 2;
                const y1 = src.y;
                const x2 = dst.x - NODE_WIDTH / 2;
                const y2 = dst.y;

                return (
                  <line
                    key={`${edge.from}-${edge.to}-${idx}`}
                    x1={x1}
                    y1={y1}
                    x2={x2}
                    y2={y2}
                    stroke={isHighlighted ? "#c23b4f" : "#383844"}
                    strokeWidth={isHighlighted ? 1.8 : 1.1}
                    strokeDasharray={edge.kind === "external" ? "4 3" : undefined}
                    markerEnd={
                      isHighlighted ? "url(#arrow-active)" : "url(#arrow-muted)"
                    }
                  />
                );
              })}

              {/* Nodes */}
              {nodes.map((node) => {
                const isSelected = node.id === selected?.id;
                const x = node.x - NODE_WIDTH / 2;
                const y = node.y - NODE_HEIGHT / 2;

                return (
                  <g
                    key={node.id}
                    role="button"
                    tabIndex={0}
                    aria-label={`${node.label}, ${node.layer} layer, ${node.riskLevel} risk`}
                    aria-pressed={isSelected}
                    onClick={() => setSelectedId(node.id)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        setSelectedId(node.id);
                      }
                    }}
                    className="cursor-pointer focus:outline-none"
                  >
                    <rect
                      x={x}
                      y={y}
                      width={NODE_WIDTH}
                      height={NODE_HEIGHT}
                      rx={8}
                      fill={isSelected ? "#1d1418" : "#121216"}
                      stroke={isSelected ? "#c23b4f" : RISK_STROKE[node.riskLevel]}
                      strokeWidth={isSelected ? 2 : 1.2}
                    />
                    <text
                      x={node.x}
                      y={node.y - 6}
                      textAnchor="middle"
                      fill="#f4f4f6"
                      fontSize="12"
                      fontWeight="600"
                    >
                      {node.label}
                    </text>
                    <text
                      x={node.x}
                      y={node.y + 13}
                      textAnchor="middle"
                      fill="#8f8f9e"
                      fontSize="10"
                      style={{ fontFamily: "var(--font-geist-mono)" }}
                    >
                      {node.layer} · {node.files} files
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        </section>

        {/* Node Inspector */}
        <aside
          aria-label="Selected module inspector"
          className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 xl:col-span-4"
        >
          {selected ? (
            <div className="space-y-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                    Selected Node (Sample)
                  </p>
                  <h3 className="mt-1 text-base font-semibold text-[var(--text-primary)]">
                    {selected.label}
                  </h3>
                  <p className="font-mono text-xs text-[var(--text-muted)]">
                    {selected.repository}
                  </p>
                </div>
                <RiskBadge variant={selected.riskLevel} />
              </div>

              <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
                {selected.notes}
              </p>

              <dl className="grid grid-cols-3 gap-2 text-center text-xs">
                <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-2.5">
                  <dt className="text-[10px] uppercase text-[var(--text-muted)]">Files</dt>
                  <dd className="mt-1 font-mono font-semibold text-[var(--text-primary)] tabular-nums">
                    {selected.files}
                  </dd>
                </div>
                <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-2.5">
                  <dt className="text-[10px] uppercase text-[var(--text-muted)]">Fan-In</dt>
                  <dd className="mt-1 font-mono font-semibold text-[var(--text-primary)] tabular-nums">
                    {selected.fanIn}
                  </dd>
                </div>
                <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-2.5">
                  <dt className="text-[10px] uppercase text-[var(--text-muted)]">Fan-Out</dt>
                  <dd className="mt-1 font-mono font-semibold text-[var(--text-primary)] tabular-nums">
                    {selected.fanOut}
                  </dd>
                </div>
              </dl>

              <div className="border-t border-[var(--border-subtle)] pt-3">
                <p className="text-xs font-medium text-[var(--text-primary)]">
                  Incoming Dependencies ({inbound.length})
                </p>
                {inbound.length === 0 ? (
                  <p className="mt-1 text-xs text-[var(--text-muted)]">None in sample graph.</p>
                ) : (
                  <ul className="mt-2 space-y-1.5 text-xs">
                    {inbound.map(({ edge, node }) => (
                      <li
                        key={`in-${node.id}-${edge.kind}`}
                        className="flex items-center justify-between rounded border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-2.5 py-1.5"
                      >
                        <button
                          type="button"
                          onClick={() => setSelectedId(node.id)}
                          className="text-left text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                        >
                          {node.label}
                        </button>
                        <span className="font-mono text-[10px] text-[var(--text-muted)]">
                          {edge.kind}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="border-t border-[var(--border-subtle)] pt-3">
                <p className="text-xs font-medium text-[var(--text-primary)]">
                  Outgoing Dependencies ({outbound.length})
                </p>
                {outbound.length === 0 ? (
                  <p className="mt-1 text-xs text-[var(--text-muted)]">None in sample graph.</p>
                ) : (
                  <ul className="mt-2 space-y-1.5 text-xs">
                    {outbound.map(({ edge, node }) => (
                      <li
                        key={`out-${node.id}-${edge.kind}`}
                        className="flex items-center justify-between rounded border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-2.5 py-1.5"
                      >
                        <button
                          type="button"
                          onClick={() => setSelectedId(node.id)}
                          className="text-left text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                        >
                          {node.label}
                        </button>
                        <span className="font-mono text-[10px] text-[var(--text-muted)]">
                          {edge.kind}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          ) : null}
        </aside>
      </div>

      {/* Structured Module Table */}
      <section className="overflow-hidden rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)]">
        <div className="border-b border-[var(--border-subtle)] px-5 py-3.5">
          <h2 className="text-sm font-semibold text-[var(--text-primary)]">
            Module Coupling Inventory (Sample)
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-xs">
            <thead className="border-b border-[var(--border-subtle)] bg-[var(--bg-canvas)] text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
              <tr>
                <th className="px-5 py-3 font-semibold">Module</th>
                <th className="px-4 py-3 font-semibold">Layer</th>
                <th className="px-4 py-3 font-semibold">Repository</th>
                <th className="px-4 py-3 font-semibold text-right">Files</th>
                <th className="px-4 py-3 font-semibold text-right">Fan-In</th>
                <th className="px-4 py-3 font-semibold text-right">Fan-Out</th>
                <th className="px-5 py-3 font-semibold">Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {nodes.map((node) => (
                <tr
                  key={node.id}
                  onClick={() => setSelectedId(node.id)}
                  className={`cursor-pointer transition-colors ${
                    node.id === selected?.id
                      ? "bg-[var(--accent-tint)]"
                      : "hover:bg-[var(--bg-elevated)]"
                  }`}
                >
                  <td className="px-5 py-3 font-medium text-[var(--text-primary)]">
                    {node.label}
                  </td>
                  <td className="px-4 py-3 font-mono text-[var(--text-secondary)]">
                    {node.layer}
                  </td>
                  <td className="px-4 py-3 font-mono text-[var(--text-muted)]">
                    {node.repository}
                  </td>
                  <td className="px-4 py-3 text-right font-mono tabular-nums">
                    {node.files}
                  </td>
                  <td className="px-4 py-3 text-right font-mono tabular-nums">
                    {node.fanIn}
                  </td>
                  <td className="px-4 py-3 text-right font-mono tabular-nums">
                    {node.fanOut}
                  </td>
                  <td className="px-5 py-3">
                    <RiskBadge variant={node.riskLevel} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
