"use client";

import React, { useId } from "react";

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
  monochrome = false,
  className = "",
  style = {},
}: RasaSutraMarkProps) {
  const uid = useId().replace(/:/g, "");
  const leafGradId = `rsLeafGrad_${uid}`;

  // Colors based on brand guidelines
  const primaryGreen = "#123825";
  const leafGradEnd = "#2D6A4F";
  const warmAccent = monochrome ? (onDark ? "#FFFFFF" : "#141210") : "#E8703A";
  const softGreen = monochrome
    ? (onDark ? "#FFFFFF" : "#141210")
    : onDark
    ? "#85C292"
    : "#4C8A52";

  const mainFill = onDark ? "#FFFFFF" : primaryGreen;
  const leafFill = onDark
    ? "#FFFFFF"
    : monochrome
    ? primaryGreen
    : `url(#${leafGradId})`;
  const flangeFill = onDark
    ? "rgba(255, 255, 255, 0.95)"
    : monochrome
    ? primaryGreen
    : primaryGreen;

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 100 100"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      style={{ flexShrink: 0, display: "inline-block", ...style }}
      aria-hidden="true"
    >
      <defs>
        <linearGradient
          id={leafGradId}
          x1="20%"
          y1="100%"
          x2="80%"
          y2="0%"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0%" stopColor={primaryGreen} />
          <stop offset="100%" stopColor={leafGradEnd} />
        </linearGradient>
      </defs>

      <g>
        {/* 1. Rising Botanical Leaf (Top-Right) */}
        <path
          d="M 50 40 C 53 27, 62 16, 76 9 C 73 21, 74 32, 62 43 C 56 41, 52 40, 50 40 Z"
          fill={leafFill}
        />

        {/* 2. Middle-Right Botanical Flange / Outer Leaf */}
        <path
          d="M 64 42 C 73 48, 80 59, 76 72 C 73 65, 71 56, 62 51 Z"
          fill={flangeFill}
        />

        {/* 3. Main 'र' Body — Shirorekha & Upper Loop */}
        <path
          d="M 18 34 L 50 34 C 60 34, 67 40, 67 49 C 67 57, 59 62, 50 62 C 42 62, 38 56, 42 49 C 45 44, 53 44, 55 48 C 56 51, 54 54, 51 54 C 49 54, 48 52, 49 50 C 50 48, 52 48, 52 49 C 52 50, 51 51, 50 51 C 47 51, 46 47, 49 44 C 53 41, 59 42, 59 47 C 59 53, 53 56, 47 56 C 39 56, 35 49, 40 41 C 44 37, 50 37, 50 37 L 22 37 L 18 34 Z"
          fill={mainFill}
        />

        {/* 3b. Main 'र' Body — Lower Leg & Sweeping Tail Flourish */}
        <path
          d="M 44 59 C 37 65, 30 72, 31 79 C 32 86, 42 91, 55 90 C 68 89, 78 81, 85 72 C 82 76, 73 83, 60 84 C 48 85, 39 81, 38 75 C 37 70, 42 65, 48 59 Z"
          fill={mainFill}
        />

        {/* 4. Central Warm Accent Dot (Bindu) */}
        <circle cx="51" cy="45" r="4.6" fill={warmAccent} />

        {/* 5. Lower Leaf Droplet (Soft Green Accent inside bottom cradle) */}
        <path
          d="M 47 73 C 52 69, 58 71, 58 76 C 57 81, 50 82, 47 73 Z"
          fill={softGreen}
        />
      </g>
    </svg>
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
