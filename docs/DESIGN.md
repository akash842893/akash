---
name: Zenith Cloud Ops
colors:
  surface: '#0b1326'
  surface-dim: '#0b1326'
  surface-bright: '#31394d'
  surface-container-lowest: '#060e20'
  surface-container-low: '#131b2e'
  surface-container: '#171f33'
  surface-container-high: '#222a3d'
  surface-container-highest: '#2d3449'
  on-surface: '#dae2fd'
  on-surface-variant: '#c1c6d7'
  inverse-surface: '#dae2fd'
  inverse-on-surface: '#283044'
  outline: '#8b90a0'
  outline-variant: '#414755'
  surface-tint: '#adc6ff'
  primary: '#adc6ff'
  on-primary: '#002e69'
  primary-container: '#4b8eff'
  on-primary-container: '#00285c'
  inverse-primary: '#005bc1'
  secondary: '#4edea3'
  on-secondary: '#003824'
  secondary-container: '#00a572'
  on-secondary-container: '#00311f'
  tertiary: '#ffb2b7'
  on-tertiary: '#67001b'
  tertiary-container: '#ff516a'
  on-tertiary-container: '#5b0017'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#d8e2ff'
  primary-fixed-dim: '#adc6ff'
  on-primary-fixed: '#001a41'
  on-primary-fixed-variant: '#004493'
  secondary-fixed: '#6ffbbe'
  secondary-fixed-dim: '#4edea3'
  on-secondary-fixed: '#002113'
  on-secondary-fixed-variant: '#005236'
  tertiary-fixed: '#ffdadb'
  tertiary-fixed-dim: '#ffb2b7'
  on-tertiary-fixed: '#40000d'
  on-tertiary-fixed-variant: '#92002a'
  background: '#0b1326'
  on-background: '#dae2fd'
  surface-variant: '#2d3449'
typography:
  display-lg:
    fontFamily: Inter
    fontSize: 32px
    fontWeight: '700'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: '600'
    lineHeight: 24px
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  mono-label:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: '500'
    lineHeight: 14px
    letterSpacing: 0.05em
  data-point:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '700'
    lineHeight: 24px
    letterSpacing: -0.01em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  unit: 4px
  container-padding: 24px
  gutter: 16px
  component-gap-xs: 4px
  component-gap-sm: 8px
  component-gap-md: 16px
  widget-padding: 12px
---

## Brand & Style
The design system is engineered for high-stakes, real-time cloud infrastructure monitoring. The brand personality is authoritative, technical, and hyper-efficient, catering to DevOps engineers and SREs who require immediate cognitive processing of complex data. 

The aesthetic is **Modern Enterprise Dark** with a controlled application of **Glassmorphism**. It prioritizes high information density and technical precision over decorative elements. Surfaces utilize semi-transparent layering and subtle backdrop blurs to establish a clear spatial hierarchy without sacrificing the "NOC" (Network Operations Center) feel. The overall atmosphere should evoke a sense of a mission-control center: dark, focused, and responsive.

## Colors
The palette is rooted in deep slate neutrals to minimize eye strain during long monitoring sessions. 

- **Primary (Electric Blue):** Used for interactive elements, focus states, and primary data streams. It represents the "pulse" of the system.
- **Success (Emerald):** Reserved strictly for healthy infrastructure states and "optimized" indicators.
- **Critical (Rose):** A high-visibility alert color used for outages, latency spikes, and budget overruns.
- **Neutral/Background:** A multi-layered slate system. The base is a deep `#0F172A`, with card surfaces using a slightly lighter `#1E293B` at varying opacities (60-80%) to allow for glassmorphism effects.

## Typography
This design system utilizes **Inter** for all UI elements to ensure maximum legibility across dense data tables and charts. **JetBrains Mono** is introduced as a secondary functional typeface for technical metadata, IDs, and terminal-style logs to reinforce the technical nature of the platform.

Text scaling is conservative to maintain high information density. Headers are bold and tightly spaced. Data points (metric values) are given visual prominence through increased weight rather than excessive size.

## Layout & Spacing
The layout follows a **fluid-grid 12-column system** designed for widescreen monitoring setups. It prioritizes "At-a-glance" visibility, meaning most critical data should reside above the fold without the need for excessive scrolling.

- **Dashboard Layout:** Utilizes a collapsible left-hand navigation rail (64px collapsed, 240px expanded).
- **Widgets:** Built on an 8px grid increment. Standard widgets span 3, 4, 6, or 12 columns.
- **Density:** High. Vertical rhythm is tight, using 4px and 8px units for internal component spacing to maximize the number of visible data rows.
- **Adaptation:** On tablet, the grid shifts to a 6-column model. On mobile, it collapses to a single column with a focus on critical alerts and top-level health metrics only.

## Elevation & Depth
Elevation is expressed through **Tonal Layers** and **Glassmorphism** rather than traditional drop shadows.

1.  **Level 0 (Base):** Deepest slate `#0F172A`.
2.  **Level 1 (Card/Widget):** `#1E293B` at 70% opacity with a `20px` backdrop blur. A 1px border of `#334155` (top/left) and `#1E293B` (bottom/right) creates a subtle beveled glass effect.
3.  **Level 2 (Modals/Popovers):** Higher opacity (90%) and a subtle glow effect using the primary accent color at 10% opacity for the shadow.

Borders are essential for structural clarity in dark mode. Use low-contrast "ghost" outlines to define widget boundaries without cluttering the visual field.

## Shapes
The shape language is "Soft" yet geometric. A consistent `4px` (0.25rem) radius is applied to most UI components like buttons, input fields, and small tags to maintain a professional, technical edge. Widgets and larger containers use an `8px` radius to slightly soften the overall interface while maintaining a "block-based" modular feel. Icons should follow a linear, 2px stroke weight with slight corner rounding to match the UI elements.

## Components
- **Buttons:** Primary buttons are solid Electric Blue with white text. Secondary buttons are "Ghost" style with 1px slate borders. All buttons use `body-sm` bold typography.
- **Metrics/KPIs:** Use a "Signal" layout—large `data-point` value, small `mono-label` description, and a sparkline trend graph at the bottom.
- **Charts:** Use a 2px line weight for time-series data. Area charts should use a vertical gradient from the stroke color to transparent.
- **Status Chips:** Small, pill-shaped indicators with a 4px dot icon. Colors: Green (Healthy), Yellow (Warning), Red (Critical).
- **Data Tables:** Zebra-striping is avoided; use 1px horizontal dividers. Cell padding is tight (8px vertical). Header rows use `mono-label` in uppercase with a subtle background tint.
- **Input Fields:** Dark background (`#0F172A`), 1px border, and a subtle blue glow on focus. Labels are always positioned above the input in `body-sm`.
- **Navigation:** Icon-heavy side rail using high-contrast active states (Blue indicator line on the left side of the active item).