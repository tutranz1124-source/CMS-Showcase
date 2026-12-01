# Photography and motion

All displayed properties and branding are fictional. Stock photographs are decorative examples, not images of the named properties or offers of sale. Do not imply endorsement by the pictured property owners, photographer or Pexels.

## Photo credits

- **Canopy / hero:** Max Vakhtbovych, [original photo](https://www.pexels.com/photo/exterior-of-modern-house-with-glass-doors-and-panoramic-windows-7031607/) ([image URL](https://images.pexels.com/photos/7031607/pexels-photo-7031607.jpeg?auto=compress&dpr=1&h=750&w=1260)).
- **Meridian / garden:** Max Vakhtbovych, [original photo](https://www.pexels.com/photo/modern-house-exterior-7587880/) ([image URL](https://images.pexels.com/photos/7587880/pexels-photo-7587880.jpeg?auto=compress&dpr=1&h=750&w=1260)).
- **Studio / facade:** Max Vakhtbovych, [original photo](https://www.pexels.com/photo/modern-house-exterior-design-8134821/) ([image URL](https://images.pexels.com/photos/8134821/pexels-photo-8134821.jpeg?auto=compress&dpr=1&h=750&w=1260)).

Each photo was checked on its original Pexels page, where it was marked free to use. [Pexels license](https://www.pexels.com/license/) permits website use without mandatory attribution; credit is included voluntarily. These photographs are licensed stock, not necessarily public domain or copyright-free. The app does not claim ownership or offer the images as standalone downloads.

## Delivery and fallback

The static edition uses the exact Pexels image URLs with the existing bundled SVG illustrations underneath. Direct downloads in the editing environment failed, so the photos are not vendored in the repository. An unavailable CDN leaves the local illustration visible. No new scripts, analytics or image-hosting service. The local FastAPI edition, including the standalone campaign, uses the local mode marker and existing self-only CSP; it does not request the stock images. The image credits are links, not tracking scripts. If self-hosting the photographs later, retain their source/license records and use optimized copies.

CSS-only short entrance transitions and hover motion, limited to supported pointer devices where appropriate, with prefers-reduced-motion support. No autoplay, looping animation, or change to data schema or workflow. The browser smoke test intentionally blocks the image CDN so functional tests remain offline; it checks the layered fallback and reduced-motion CSS. Corrected the prior ambiguous Website navigation locator. New CI/deployment status must be checked against this commit.
