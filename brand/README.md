# Brand assets (optional)

This folder is for **your own** logo, if you want a branded watermark + CTA card.
It ships empty on purpose — no brand assets are included.

## To add your brand
1. Drop a logo here, e.g. `brand/logo.png`. A transparent (or white-on-white that
   gets keyed) PNG works best.
2. Point a project's `brand.json` at it:
   ```json
   {
     "name": "Your Brand",
     "wordmark": ["YOUR", "BRAND"],
     "logo": "brand/logo.png",
     "colors": { "accent": "#C9A227", "dark_bg": "#0A1430", "card": "#1E3A8A",
                 "text": "#FFFFFF", "mist": "#E7ECF7", "ink": "#0A1430" },
     "cta": { "headline": "FOLLOW FOR MORE", "sub": "New drop daily" }
   }
   ```
3. No logo? Leave `"logo": null` (or omit it). The video still renders with the
   same premium look, just without a watermark. See `config/brand_default.json`
   for the no-logo default.
