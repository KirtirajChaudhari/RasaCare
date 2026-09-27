"use client";

import React from "react";

// ─────────────────────────────────────────────────────────────────────────────
// RasaCare Brand Identity System
// Mark: "Rasa Sutra" — The Continuous Clinical Reasoning Path
// Palette:
//   Primary Green:   #123825
//   Secondary Dark:  #141210
//   Warm Accent:     #E8703A (Bindu / Reasoning Anchor)
//   Cream:           #F3F1EA
//   Kapha / Droplet: #4C8A52
// ─────────────────────────────────────────────────────────────────────────────

export interface RasaSutraMarkProps {
  size?: number;
  onDark?: boolean;
  monochrome?: boolean;
  className?: string;
  style?: React.CSSProperties;
}

export function RasaSutraMark({
  size = 36,
  onDark = true,
  className = "",
  style = {},
}: RasaSutraMarkProps) {
  // Aspect ratio of source art (496x512)
  const height = Math.round((size * 512) / 496);
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={onDark ? "/rasacare-mark-white.png" : "/rasacare-mark.png"}
      alt=""
      width={size}
      height={height}
      className={className}
      style={{ flexShrink: 0, display: "inline-block", objectFit: "contain", ...style }}
      aria-hidden="true"
    />
  );
}

// Backwards compatibility alias for components that used PadmaMark
export const PadmaMark = RasaSutraMark;

// ─────────────────────────────────────────────────────────────────────────────
// App Icon / Squircle Icon variant
// ─────────────────────────────────────────────────────────────────────────────

export interface RasaCareAppIconProps {
  size?: number;
  className?: string;
  style?: React.CSSProperties;
}

export function RasaCareAppIcon({
  size = 48,
  className = "",
  style = {},
}: RasaCareAppIconProps) {
  return (
    <div
      className={className}
      style={{
        width: size,
        height: size,
        borderRadius: `${Math.round(size * 0.22)}px`,
        backgroundColor: "#123825",
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
        boxShadow: "0 2px 8px rgba(18, 56, 37, 0.24)",
        overflow: "hidden",
        flexShrink: 0,
        ...style,
      }}
    >
      <RasaSutraMark size={Math.round(size * 0.85)} onDark={true} />
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Main RasaCare Logo Lockup
// ─────────────────────────────────────────────────────────────────────────────

export type LogoSize = "sm" | "md" | "lg" | "xl";

export interface RasaCareLogoProps {
  size?: LogoSize;
  onDark?: boolean;
  showTagline?: boolean;
  taglineText?: string;
  variant?: "horizontal" | "stacked" | "symbol";
  className?: string;
}

const sizeConfig = {
  sm: {
    icon: 26,
    rasaFs: 16,
    careFs: 17,
    gap: 8,
    tagFs: 6.5,
    tagTracking: "0.22em",
  },
  md: {
    icon: 34,
    rasaFs: 21,
    careFs: 22,
    gap: 10,
    tagFs: 7.5,
    tagTracking: "0.24em",
  },
  lg: {
    icon: 44,
    rasaFs: 28,
    careFs: 29,
    gap: 12,
    tagFs: 8.5,
    tagTracking: "0.25em",
  },
  xl: {
    icon: 56,
    rasaFs: 36,
    careFs: 38,
    gap: 15,
    tagFs: 10,
    tagTracking: "0.26em",
  },
};

export function RasaCareLogo({
  size = "md",
  onDark = true,
  showTagline = false,
  taglineText = "CLINICAL AYURVEDIC INTELLIGENCE",
  variant = "horizontal",
  className = "",
}: RasaCareLogoProps) {
  const cfg = sizeConfig[size] || sizeConfig.md;

  const textColor = onDark ? "#FFFFFF" : "#141210";
  const tagColor = onDark ? "rgba(255, 255, 255, 0.65)" : "#526B5C";

  if (variant === "symbol") {
    return <RasaSutraMark size={cfg.icon} onDark={onDark} className={className} />;
  }

  if (variant === "stacked") {
    return (
      <div
        className={className}
        style={{
          display: "inline-flex",
          flexDirection: "column",
          alignItems: "center",
          userSelect: "none",
          gap: `${cfg.gap * 0.6}px`,
        }}
      >
        <RasaSutraMark size={cfg.icon * 1.3} onDark={onDark} />
        <div style={{ display: "flex", alignItems: "baseline", lineHeight: 1 }}>
          <span
            style={{
              fontFamily: "'Noto Sans Devanagari', 'Mukta', sans-serif",
              fontWeight: 700,
              fontSize: `${cfg.rasaFs}px`,
              color: textColor,
              letterSpacing: "-0.01em",
            }}
          >
            रस
          </span>
          <span
            style={{
              fontFamily: "'Inter', 'Suisse Int\\'l', system-ui, sans-serif",
              fontWeight: 600,
              fontSize: `${cfg.careFs}px`,
              color: textColor,
              letterSpacing: "-0.02em",
              marginLeft: "-0.5px",
            }}
          >
            Care
          </span>
        </div>
        {showTagline && (
          <span
            style={{
              fontFamily: "'Inter', 'DM Sans', sans-serif",
              fontWeight: 600,
              fontSize: `${cfg.tagFs}px`,
              letterSpacing: cfg.tagTracking,
              color: tagColor,
              textTransform: "uppercase",
              whiteSpace: "nowrap",
            }}
          >
            {taglineText}
          </span>
        )}
      </div>
    );
  }

  // Primary Horizontal Lockup
  return (
    <div
      className={className}
      style={{
        display: "inline-flex",
        alignItems: "center",
        userSelect: "none",
        gap: `${cfg.gap}px`,
      }}
    >
      <RasaSutraMark size={cfg.icon} onDark={onDark} />

      <div style={{ display: "flex", flexDirection: "column", justifyContent: "center" }}>
        <div
          style={{
            display: "flex",
            alignItems: "baseline",
            lineHeight: 1,
            whiteSpace: "nowrap",
          }}
        >
          {/* Noto Sans Devanagari SemiBold for 'रस' */}
          <span
            style={{
              fontFamily: "'Noto Sans Devanagari', 'Mukta', sans-serif",
              fontWeight: 700,
              fontSize: `${cfg.rasaFs}px`,
              color: textColor,
              letterSpacing: "-0.01em",
            }}
          >
            रस
          </span>
          {/* Suisse Int'l / Modern sans-serif SemiBold for 'Care' */}
          <span
            style={{
              fontFamily: "'Inter', 'Suisse Int\\'l', system-ui, sans-serif",
              fontWeight: 600,
              fontSize: `${cfg.careFs}px`,
              color: textColor,
              letterSpacing: "-0.02em",
              marginLeft: "-0.5px",
            }}
          >
            Care
          </span>
        </div>

        {showTagline && (
          <span
            style={{
              fontFamily: "'Inter', 'DM Sans', sans-serif",
              fontWeight: 600,
              fontSize: `${cfg.tagFs}px`,
              letterSpacing: cfg.tagTracking,
              color: tagColor,
              textTransform: "uppercase",
              whiteSpace: "nowrap",
              marginTop: "4px",
            }}
          >
            {taglineText}
          </span>
        )}
      </div>
    </div>
  );
}

export default RasaCareLogo;
