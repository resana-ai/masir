# UI Typography Rules

## 1. Custom Fonts
The Masir user interface must exclusively use the special fonts declared in `masir-web/public/fonts`:

- **Persian/RTL (IRANYekan)**:
  - `iranyekan-regular.woff` (Normal, 400)
  - `iranyekan-medium.woff` (Medium, 500)
  - `iranyekan-bold.woff` (Bold, 700)

- **English/LTR (Cube)**:
  - `cube.woff` (Normal, 400)

## 2. Implementation
These fonts must be integrated globally using Tailwind CSS (`globals.css` and `@theme` configuration). All components must inherit these fonts dynamically based on the active locale via the `i18n.ts` helper `getFontFamily()`. Hardcoding other font families (e.g., Arial, Roboto) is strictly prohibited.
