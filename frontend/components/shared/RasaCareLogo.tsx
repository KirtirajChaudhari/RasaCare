"use client";

import { useId } from "react";

// ─────────────────────────────────────────────────────────────────────────────
// RasaCareLogo — Padma Trefoil v5
// Uses React.useId() for SSR-safe gradient IDs (no hydration mismatch).
// ─────────────────────────────────────────────────────────────────────────────

interface MarkConfig {
  c1t?: string; c1r?: string;
  c2t?: string; c2r?: string;
  c3t?: string; c3r?: string;
  cO?: string;  cOh?: string;
  gO?: string;  bO?: string;
  gV?: string;  gP?: string; gK?: string;
  edgeS?: string;
  hair?: string;
}

function buildMark(o: MarkConfig, uid: string): string {
  const cfg = {
    c1t: "#62D494", c1r: "#1A5C38",
    c2t: "#F08850", c2r: "#8C3010",
    c3t: "#72C8F5", c3r: "#1A5C8A",
    cO:  "#E07B39", cOh: "#F8A860",
    gO:  "rgba(224,123,57,0.22)",
    bO:  "rgba(255,255,255,0.95)",
    gV: "none", gP: "none", gK: "none",
    edgeS: "rgba(0,0,0,0.14)",
    hair:  "rgba(44,42,23,0.15)",
    ...o,
  };

  const P  = "M 75 75 C 55 70, 52 46, 75 28 C 98 46, 95 70, 75 75 Z";
  const HL = "M 75 33 C 66 42, 63 52, 75 62";

  // Sanitise useId output (contains colons in React 18 which are invalid in SVG id)
  const s = uid.replace(/:/g, "");

  const ID = {
    lgV:`lgV${s}`, lgP:`lgP${s}`, lgK:`lgK${s}`,
    slG:`slG${s}`, shG:`shG${s}`, hlG:`hlG${s}`,
    rgO:`rgO${s}`, fSh:`fSh${s}`, occ:`occ${s}`,
  };

  const ticks: string[] = [];
  for (let t = 0; t < 12; t++) {
    const a = (t * 30 * Math.PI) / 180;
    const ca = Math.cos(a), sa = Math.sin(a);
    ticks.push(
      `<line x1="${(75+51.5*ca).toFixed(2)}" y1="${(75+51.5*sa).toFixed(2)}"` +
      ` x2="${(75+56*ca).toFixed(2)}" y2="${(75+56*sa).toFixed(2)}"` +
      ` stroke="${cfg.hair}" stroke-width="0.95" stroke-linecap="square"/>`
    );
  }

  const petalGrads = [
    { id: ID.lgV, t: cfg.c1t, r: cfg.c1r },
    { id: ID.lgP, t: cfg.c2t, r: cfg.c2r },
    { id: ID.lgK, t: cfg.c3t, r: cfg.c3r },
  ].map(g =>
    `<linearGradient id="${g.id}" x1="75" y1="28" x2="75" y2="75" gradientUnits="userSpaceOnUse">` +
    `<stop offset="0%" stop-color="${g.t}"/>` +
    `<stop offset="100%" stop-color="${g.r}"/>` +
    `</linearGradient>`
  ).join("");

  const petals = [
    { rot: "rotate(240,75,75)", gid: ID.lgK },
    { rot: "rotate(120,75,75)", gid: ID.lgP },
    { rot: "",                  gid: ID.lgV },
  ].map(pd => {
    const gA = pd.rot ? ` transform="${pd.rot}"` : "";
    return `<g${gA}>` +
      `<path d="${P}" fill="url(#${pd.gid})" stroke="${cfg.edgeS}" stroke-width="0.8"/>` +
      `<path d="${P}" fill="url(#${ID.slG})"/>` +
      `<path d="${P}" fill="url(#${ID.shG})"/>` +
      `<path d="${HL}" fill="none" stroke="url(#${ID.hlG})" stroke-width="5.5" stroke-linecap="round"/>` +
      `</g>`;
  }).join("");

  return `
<defs>
  ${petalGrads}
  <radialGradient id="${ID.slG}" cx="0.22" cy="0.15" r="0.72" gradientUnits="objectBoundingBox">
    <stop offset="0%"   stop-color="rgba(255,255,255,0.38)"/>
    <stop offset="55%"  stop-color="rgba(255,255,255,0.08)"/>
    <stop offset="100%" stop-color="rgba(255,255,255,0)"/>
  </radialGradient>
  <radialGradient id="${ID.shG}" cx="0.82" cy="0.84" r="0.46" gradientUnits="objectBoundingBox">
    <stop offset="0%"   stop-color="rgba(0,0,0,0.28)"/>
    <stop offset="100%" stop-color="rgba(0,0,0,0)"/>
  </radialGradient>
  <linearGradient id="${ID.hlG}" x1="75" y1="33" x2="75" y2="62" gradientUnits="userSpaceOnUse">
    <stop offset="0%"   stop-color="rgba(255,255,255,0)"/>
    <stop offset="28%"  stop-color="rgba(255,255,255,0.92)"/>
    <stop offset="72%"  stop-color="rgba(255,255,255,0.68)"/>
    <stop offset="100%" stop-color="rgba(255,255,255,0)"/>
  </linearGradient>
  <radialGradient id="${ID.rgO}" cx="0.32" cy="0.28" r="0.74" gradientUnits="objectBoundingBox">
    <stop offset="0%"   stop-color="${cfg.cOh}"/>
    <stop offset="52%"  stop-color="${cfg.cO}"/>
    <stop offset="100%" stop-color="${cfg.c2r}" stop-opacity="0.92"/>
  </radialGradient>
  <filter id="${ID.fSh}" x="-25%" y="-25%" width="150%" height="150%">
    <feDropShadow dx="0" dy="2.5" stdDeviation="3.5" flood-color="rgba(0,0,0,0.32)"/>
  </filter>
  <filter id="${ID.occ}" x="-100%" y="-100%" width="300%" height="300%">
    <feGaussianBlur stdDeviation="5.5"/>
  </filter>
</defs>

<circle cx="75" cy="75" r="58" fill="none" stroke="${cfg.hair}" stroke-width="0.65"/>

<g>
  ${ticks.join("")}
  <animateTransform attributeName="transform" type="rotate"
    from="0 75 75" to="360 75 75" dur="26s" repeatCount="indefinite"/>
</g>

<circle cx="75"    cy="28"   r="22" fill="${cfg.gV}"/>
<circle cx="115.7" cy="98.5" r="22" fill="${cfg.gP}"/>
<circle cx="34.3"  cy="98.5" r="22" fill="${cfg.gK}"/>

<g filter="url(#${ID.fSh})">
  ${petals}
</g>

<circle cx="75" cy="75" r="17" fill="rgba(0,0,0,0.26)" filter="url(#${ID.occ})"/>

<circle cx="75" cy="75" r="15" fill="${cfg.gO}">
  <animate attributeName="r" values="12;20;12" dur="3.8s" repeatCount="indefinite"
    calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1"/>
  <animate attributeName="fill-opacity" values="0.55;1;0.55" dur="3.8s" repeatCount="indefinite"
    calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1"/>
</circle>
<circle cx="75" cy="75" r="10" fill="url(#${ID.rgO})"/>
<circle cx="75" cy="75" r="6.5" fill="none" stroke="rgba(255,255,255,0.20)" stroke-width="0.75"/>
<circle cx="71.5" cy="71.5" r="1.2" fill="${cfg.bO}"/>
`;
}

// ─── Colour presets ───────────────────────────────────────────────────────────

const DARK_CFG: MarkConfig = {
  hair:  "rgba(245,238,227,0.11)",
  gV:    "rgba(45,140,82,0.34)",
  gP:    "rgba(198,90,30,0.38)",
  gK:    "rgba(59,155,212,0.28)",
  gO:    "rgba(224,123,57,0.46)",
  edgeS: "rgba(255,255,255,0.08)",
};

const LIGHT_CFG: MarkConfig = {};

// ─── PadmaMark ────────────────────────────────────────────────────────────────

interface PadmaMarkProps {
  size?: number;
  onDark?: boolean;
  className?: string;
}

export function PadmaMark({ size = 36, onDark = true, className }: PadmaMarkProps) {
  // useId() produces the same string on server AND client for the same component
  // instance — zero hydration mismatch.
  const uid = useId();
  const cfg = onDark ? DARK_CFG : LIGHT_CFG;
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 150 150"
      overflow="visible"
      aria-hidden="true"
      className={className}
      style={{ flexShrink: 0 }}
      dangerouslySetInnerHTML={{ __html: buildMark(cfg, uid) }}
    />
  );
}

// ─── RasaCareLogo ─────────────────────────────────────────────────────────────

export type LogoSize = "sm" | "md" | "lg";

interface RasaCareLogoProps {
  size?: LogoSize;
  onDark?: boolean;
  showTagline?: boolean;
  className?: string;
}

const sizeMap = {
  lg: { icon: 48, sepH: 42, sepMx: "18px", rasaFs: "28px", careFs: "30px", tagFs: "7px"   },
  md: { icon: 36, sepH: 32, sepMx: "14px", rasaFs: "22px", careFs: "24px", tagFs: "6.5px" },
  sm: { icon: 26, sepH: 22, sepMx: "10px", rasaFs: "16px", careFs: "17px", tagFs: "6px"   },
};

export function RasaCareLogo({
  size = "md",
  onDark = true,
  showTagline = true,
  className = "",
}: RasaCareLogoProps) {
  const s = sizeMap[size];
  const rasaColor = onDark ? "#EDE5D8" : "#1C1A17";
  const careColor = onDark ? "#E07B39" : "#C65A1E";
  const tagColor  = onDark ? "rgba(224,123,57,0.85)" : "#C65A1E";

  return (
    <div
      className={className}
      style={{ display: "inline-flex", alignItems: "center", userSelect: "none" }}
    >
      <PadmaMark size={s.icon} onDark={onDark} />

      <div style={{
        width: "1.5px", height: s.sepH,
        background: "#C65A1E", opacity: 0.5,
        flexShrink: 0, borderRadius: "1px",
        margin: `0 ${s.sepMx}`,
      }} />

      <div style={{ display: "flex", flexDirection: "column" }}>
        <div style={{ display: "flex", alignItems: "flex-end", whiteSpace: "nowrap", lineHeight: 1 }}>
          <span style={{
            fontFamily: "'Noto Serif Devanagari','Noto Serif','Mangal',serif",
            fontWeight: 500, fontSize: s.rasaFs, color: rasaColor,
            letterSpacing: "0.01em", position: "relative", top: "-2px",
          }}>रस</span>
          <span style={{
            fontFamily: "'Cormorant Garamond','Georgia',serif",
            fontWeight: 700, fontStyle: "italic",
            fontSize: s.careFs, color: careColor, letterSpacing: "-0.015em",
          }}>Care</span>
        </div>

        <div style={{
          height: "1.5px", background: careColor,
          borderRadius: "1px", margin: "5px 0",
        }} />

        {showTagline && size !== "sm" && (
          <span style={{
            fontFamily: "'DM Sans',sans-serif",
            fontWeight: 500, fontSize: s.tagFs,
            letterSpacing: "0.33em", textTransform: "uppercase",
            whiteSpace: "nowrap", color: tagColor,
          }}>Ayurvedic Diet Intelligence</span>
        )}
      </div>
    </div>
  );
}
