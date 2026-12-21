---
name: Industrial Precision
colors:
  surface: '#f8f9fb'
  surface-dim: '#d9dadc'
  surface-bright: '#f8f9fb'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f3f4f6'
  surface-container: '#edeef0'
  surface-container-high: '#e7e8ea'
  surface-container-highest: '#e1e2e4'
  on-surface: '#191c1e'
  on-surface-variant: '#434654'
  inverse-surface: '#2e3132'
  inverse-on-surface: '#f0f1f3'
  outline: '#737686'
  outline-variant: '#c3c5d7'
  surface-tint: '#1353d8'
  primary: '#003fb1'
  on-primary: '#ffffff'
  primary-container: '#1a56db'
  on-primary-container: '#d4dcff'
  inverse-primary: '#b5c4ff'
  secondary: '#555f6d'
  on-secondary: '#ffffff'
  secondary-container: '#d6e0f1'
  on-secondary-container: '#596372'
  tertiary: '#852b00'
  on-tertiary: '#ffffff'
  tertiary-container: '#ad3b00'
  on-tertiary-container: '#ffd4c5'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#dbe1ff'
  primary-fixed-dim: '#b5c4ff'
  on-primary-fixed: '#00174d'
  on-primary-fixed-variant: '#003dab'
  secondary-fixed: '#d9e3f4'
  secondary-fixed-dim: '#bdc7d8'
  on-secondary-fixed: '#121c28'
  on-secondary-fixed-variant: '#3e4755'
  tertiary-fixed: '#ffdbcf'
  tertiary-fixed-dim: '#ffb59a'
  on-tertiary-fixed: '#380d00'
  on-tertiary-fixed-variant: '#802a00'
  background: '#f8f9fb'
  on-background: '#191c1e'
  surface-variant: '#e1e2e4'
typography:
  display-lg:
    fontFamily: Inter
    fontSize: 48px
    fontWeight: '700'
    lineHeight: '1.2'
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
  body-lg:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: '400'
    lineHeight: 28px
  body-md:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  label-md:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '500'
    lineHeight: 20px
    letterSpacing: 0.05em
  label-sm:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
  data-display:
    fontFamily: JetBrains Mono
    fontSize: 32px
    fontWeight: '700'
    lineHeight: 40px
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  base: 8px
  touch-target: 48px
  nav-width: 240px
  gutter: 24px
  margin-screen: 32px
---

## Brand & Style

This design system is engineered for industrial automation interfaces where clarity, speed of cognition, and operational safety are paramount. The brand personality is professional, systematic, and resilient, catering to plant operators and engineers who require a high-trust environment.

The visual style follows a **Modern Corporate** approach with a heavy emphasis on **Minimalism**. By removing all ornamental gradients, bevels, and skeuomorphic lighting, the UI reduces cognitive load and focuses attention entirely on data and machine status. The interface utilizes a flat geometric language with precise alignment to reflect the discipline of industrial engineering. High-contrast touch targets and generous hit areas ensure the system remains functional in high-pressure physical environments.

## Colors

The palette is anchored by a functional light gray background (`#F4F5F7`) to reduce eye strain over long shifts compared to pure white. 

- **Primary Blue:** Used for interactive elements and primary actions. It is a deep, professional blue that maintains high contrast against light surfaces.
- **Grays:** Utilized for structural elements, secondary text, and inactive states.
- **Semantic Status:** These colors are strictly reserved for machine states. **Green** indicates operational health, **Amber** signifies non-critical warnings or transitions, and **Red** is exclusively for faults, emergency stops, or critical errors.
- **Surface Strategy:** Backgrounds use the neutral gray, while active "cards" or "modules" use white to create a clear visual hierarchy of data containers.

## Typography

The design system employs **Inter** for all UI copy and headings due to its exceptional legibility and neutral tone. For numerical readouts, machine parameters, and technical labels, **JetBrains Mono** is utilized; its monospaced nature ensures that fluctuating data values do not cause layout shifts and remain highly readable at a glance.

Typography scales are optimized for 16:9 industrial displays. "Data-display" roles are specifically for large-scale sensor values. Weights are kept at 400 or 600/700 to ensure clarity against varied background luminance.

## Layout & Spacing

The layout is a **Fixed Grid** model optimized for 16:9 widescreen HMI panels. 

- **Navigation:** A fixed right-side navigation bar (`240px`) provides consistent access to top-level machine modules, optimized for thumb-reach on handheld industrial tablets or right-handed operators.
- **Spacing Rhythm:** An 8px base unit governs all dimensions.
- **Touch Targets:** A minimum height of `48px` is enforced for all interactive elements to accommodate gloved touch or rapid interaction.
- **Grid:** Content is organized in a 12-column grid within the main viewing area (viewport width minus navigation width). Gutters are fixed at `24px` to maintain high whitespace between distinct data clusters.

## Elevation & Depth

This design system avoids traditional shadows to maintain a clean, "flat" industrial look. Depth is conveyed exclusively through **Tonal Layers** and **Low-Contrast Outlines**.

- **Level 0 (Background):** `#F4F5F7` - The base canvas.
- **Level 1 (Containers):** White (`#FFFFFF`) surfaces with a 1px solid border (`#D1D5DB`). This is used for data cards and control panels.
- **Level 2 (Modals/Pop-overs):** White surfaces with a thicker 2px primary-colored border or a very subtle, tight 4px ambient shadow to indicate temporary overlay status.
- **Active States:** Interactive elements use a subtle inner-stroke or a 20% opacity fill of the primary color to indicate "pressed" or "active" states without using bevels.

## Shapes

The shape language is **Soft** but disciplined. A universal `0.25rem` (4px) corner radius is applied to buttons, input fields, and containers. This slight rounding prevents the UI from feeling "sharp" or aggressive while maintaining the professional, technical aesthetic of industrial machinery. Progress bars and status indicators follow the same 4px rounding rule; pill-shapes are avoided to maintain a consistent geometric rhythm.

## Components

- **Buttons:** Large, flat blocks with `body-md` bold text. Primary buttons use a solid blue fill; secondary buttons use a 1px border. No gradients.
- **Status Chips:** Small, rectangular labels with `label-sm` text. They use high-saturation fills (Green/Amber/Red) with white text for maximum visibility.
- **Data Cards:** White containers that group related sensor data. Every card must have a `headline-sm` title at the top left.
- **Input Fields:** Outlined boxes with a 1px gray border that thickens to 2px Primary Blue on focus. Labels are always positioned above the field using `label-md`.
- **Toggle Switches:** Rectangular sliders rather than circular "pills" to match the geometric theme.
- **Process Displays:** Specialized components including linear gauges and tank levels should use the semantic status colors to indicate fill levels relative to safety thresholds.
- **Navigation Items:** Vertical stack in the right-hand bar. Active items are marked by a 4px primary-colored leading edge (right side).