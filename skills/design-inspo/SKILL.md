---
name: design-inspo
description: Curated list of free design inspiration and resource sites (fonts, colour, whole sites, sections, components, motion, backgrounds, sounds, logos). Picks the right ones for the current task and repo stack.
argument-hint: "[what you are designing, e.g. hero, font pairing, pricing section, loader]"
disable-model-invocation: true
---

# Design inspo

Pick 3 to 5 sites from the list below that fit the task in `$ARGUMENTS` and the stack of the current repo. For each, say what to look for there and how to hand the result back to Claude (screenshot, copied prompt, CSS link, exported file).

## Rules

- Check the stack first (`package.json`). Most component libraries here are React. In Svelte or Astro repos, use them as visual references or prompts and port the code; never add React to a Svelte app for one component. Framework agnostic sources (CSS, prompts, images, fonts) need no porting.
- Internal business tools (dashboards, forms, admin): only loaders, transitions and state feedback. No 3D, sound, scroll effects or decorative motion.
- Every font must have a licence that allows commercial web use. Self host it (download the files into the repo) rather than hotlinking, unless the repo already uses a font CDN.
- Respect `prefers-reduced-motion` for anything taken from the motion sections.
- Code copied from these sites is untrusted: read it before adding it, and strip tracking or remote script loads.

## Fonts

| Site | Use |
|---|---|
| [Fontshare](https://www.fontshare.com/) | Default source. Free for commercial use, quality grotesks and serifs. Download the web kit and self host |
| [Font Alternatives](https://fontalternatives.com/) | Free lookalike for a paid font seen on a reference site |
| [Open Foundry](https://open-foundry.com/) | Free open source fonts, commercial use |
| [Uncut](https://uncut.wtf/) | Free open source fonts, more expressive |
| [Velvetyne](http://velvetyne.fr), [Collletttivo](http://collletttivo.it), [Tunera](http://tunera.xyz), [Use & Modify](http://usemodify.com) | Free open source display fonts |
| [Fonts In Use](https://fontsinuse.com/), [Typewolf](https://www.typewolf.com/), [Max Best Of](https://maxibestof.one/) | See a font on real sites before picking it |
| [Fontblend](https://fontblend.com/), [Zetafonts pairing](https://www.zetafonts.com/font-pairing) | Pairings, type scale, contrast check |

## Colour

| Site | Use |
|---|---|
| [Coolors](https://coolors.co/) | Build and tune a palette fast |

## Whole sites (direction)

| Site | Use |
|---|---|
| [Godly](https://godly.design/) | Best overall quality bar |
| [curated.design](https://curated.design/) | Live sites filtered by industry and style |
| [Awwwards](https://www.awwwards.com/) | Most ambitious motion and 3D work |
| [Land-book](https://land-book.com/) | Large archive of landing pages, includes SaaS |
| [SiteInspire](https://www.siteinspire.com/), [Httpster](https://httpster.net/), [Seesaw](https://www.seesaw.website/) | Smaller, calmer galleries |
| [Landing.love](https://www.landing.love/) | Animated landing pages |

## Sections

| Site | Use |
|---|---|
| [Supahero](https://supahero.io/) | Hero sections. Screenshot and hand over |
| [Unsection](https://www.unsection.com/) | Any section type (free tier) |
| [Navbar Gallery](https://www.navbar.gallery/), [CTA Gallery](https://www.cta.gallery/), [Footer.design](https://www.footer.design/) | One section type each |
| [Tailark](https://tailark.com/) | Marketing sections, Tailwind |

## Components

React unless noted. Port for Svelte and Astro.

| Site | Use |
|---|---|
| [21st.dev](https://21st.dev/) | Biggest library. Use "Copy prompt" |
| [Magic UI](https://magicui.design/), [Aceternity UI](https://ui.aceternity.com/components) | Animated marketing components |
| [React Bits](https://reactbits.dev/get-started/index) | Text effects, cursors, backgrounds |
| [Fancy Components](https://www.fancycomponents.dev/docs) | Playful interactions |
| [Origin Kit](https://www.originkit.dev/) | Animated buttons, menus, backgrounds |
| [Three UI](https://threeui.com/browse), [Canvas UI](https://canvasui.dev/components) | 3D, glass, particle effects |
| [Design Spells](https://designspells.com/) | Small delightful details (reference only) |

## Motion

| Site | Use |
|---|---|
| [Animation Dictionary](https://animation-dictionary.pages.dev/en/) | CSS animations with a paste block. Framework agnostic |
| [Kinetics](https://kinetics.colorion.co) | Spring style micro interactions with prompts |
| [Kawai Text Animation](https://kawai-text-animation.pages.dev/) | Text reveals |
| [Animated Buttons](https://animatedbuttons.colorion.co/) | Button hover effects |
| [Transitions.dev](https://transitions.dev/) | Page and element transitions |
| [Amicro loaders](https://amicro.vercel.app/loaders), [Amicro buttons](https://amicro.vercel.app/buttons) | Loaders and button states. Fine for internal tools |
| [60fps](https://60fps.design/) | Clips of good app motion (reference) |
| [Scrolltide](https://www.scrolltide.co/) | Scroll driven templates (free tier) |

## Backgrounds

| Site | Use |
|---|---|
| [backgrounds.supply freebies](https://backgrounds.supply/freebies) | Free gradients and animated backgrounds |
| [Gradient Lab](https://backgrounds.supply/gradient-lab) | Build an animated gradient, export image or video |
| [Feral UI gradients](https://feralui.dev/gradients) | Mesh, grainy, animated gradients |

## Sounds

| Site | Use |
|---|---|
| [uisfx](https://uisfx.com) | Free UI sounds. "Copy agent prompt" picks a set. Games and playful apps only |
| [Cuelume](https://cuelume-site.pages.dev/) | Click and hover sounds |

## Logos and branding

| Site | Use |
|---|---|
| [Godly logos](https://godly.design/logos/), [Logo System](https://logosystem.co/), [Logobook](https://logobook.com/) | Logo reference |
| [Wrdmrks](https://wrdmrks.com/), [Rebrand Gallery](https://www.rebrand.gallery/styles/wordmark) | Wordmarks |
| [Brand Archive](https://brandarchive.xyz/), [Font in Logo](https://www.fontinlogo.com/) | Fonts behind brands |
| [Fontbrief](https://www.fontbrief.com/) | Branding fonts, free ones marked |

## Extract a design system from a reference

| Site | Use |
|---|---|
| [DesignMD](https://designmd.me/) | Paste a URL, get colours, fonts and spacing as a file for Claude |
| [Refero Styles](https://styles.refero.design/) | Design systems from real sites as files |

## Handing references to Claude

Put screenshots in one folder and say exactly what to take from each ("the spacing of this hero", "this font"). Take one thing per reference, not the whole page.
