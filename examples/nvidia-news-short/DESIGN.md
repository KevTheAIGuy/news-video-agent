# Nvidia's CEO was gone and back in 11 days

A 51-second news short. Jensen Huang's Nov 12 exit and Nov 23 reinstatement, told from Nvidia's own releases, then turned toward the operator watching: a business that swings on one person.

## System

Built on the short kit's system (adapted from the previous posted short): one paused GSAP timeline, every reveal on a measured word, a full-width cutout presenter with no desk and no studio.

- Presenter: one Avatar 6 Pro take (`renders/presenter.mp4`), cut out locally (`short-kit/matte.py` to `media/kev.webm`, band y 380..1540).
- BIG scenes: he fills the width from about y 812; graphics sit in y 280 to 800.
- GRID scenes: a white evidence panel on top, a card bottom-left, the presenter in a colored card bottom-right.
- Walls from the creator's palette (navy, ink, magenta, cyan, yellow, light) plus Nvidia green for the chips beat, deep red for the drop and deep green for the jump. Condensed display font. White uppercase captions with a navy outline at y 1420.

## The one idea

One person. The CEO seat goes OUT and comes BACK; the stock swings with it; a seesaw holds the whole company on one point and tips both ways on "swings". Then the same shape in the viewer's business: three rows that all wait on YOU, which flip to "agent runs it".

## Scenes

| Scene | Layout, wall | Line | Devices |
|---|---|---|---|
| hook | BIG, navy | Nvidia's CEO was gone and back in 11 days | Title on frame one; red GONE and green BACK stamps on the words; IN 11 DAYS |
| who | GRID, ink | Jensen Huang ran that company for 33 years | Name; the real "over the last 33 years" line from the Nov 12 release, ringed; counter to 33 |
| chips | BIG, Nvidia green | it makes the chips behind pretty much all of the AI you utilize | Chip diagram feeding four tiles that light on "utilize" |
| resign | GRID, ink | On November 12th, Nvidia said he resigned | Real release headline, ring on "Jensen Huang Resigns"; NOV 12 card becomes OUT |
| oust | BIG, magenta | CNBC reported the board had decided to oust him | THE BOARD / DECIDED TO / OUST HIM stamp; source tag naming CNBC's anonymous source |
| mistakes | GRID, ink | he'd made serious mistakes in his personal life | His sentence word by word, attributed to his Nov 17 statement as quoted by NBC News |
| drop | BIG, deep red | The stock dropped over 4% that day | Counter to −4.3%, falling arrow, source tag |
| back | GRID, navy | 11 days later, the board voted to bring him back. It was unanimous | Real Nov 23 headline; the real "voted unanimously" line ringed; day counter to 11, then UNANIMOUS |
| jump | BIG, deep green | the stock jumped more than 30% in one day | Counter to +30%, rising arrow, IN ONE DAY, source tag |
| oneguy | BIG, cyan | it swings on one guy | Seesaw: NVIDIA block on one pivot, tips to −4.3% and +30%; ONE GUY stamp |
| you | GRID, ink | a whole bunch of you run your business the same way | Three rows, each WAITS ON YOU; SAME WAY? card |
| agents | BIG, light | I build agents to run the stuff I used to do by hand | Rows flip from BY HAND to AGENT RUNS IT |
| proof | GRID, ink | Over 350 people get reminders... I don't touch it | the creator's real workflow row, ring on the enrolled count; counter; I DON'T TOUCH IT card |
| ask | BIG, yellow | if you disappeared for 11 days, what breaks first? | Question title; COMMENT BELOW; FOLLOW FOR MORE |

## Evidence, and what is illustration

Real, captured 2026-11-25 with headless Chrome (cookie dialog answered "Reject Optional"): `media/s_resign`, `s_33` (nvidianews.nvidia.com/news/nvidia-announces-ceo-transition) and `media/s_return`, `s_unan` (nvidianews.nvidia.com/news/nvidia-board-reinstates-jensen-huang-as-president-ceo-and-board-director). `media/s_row` is a capture of the creator's own reminder workflow (not shipped; use your own).

Built, not captured: the quote card (text from NBC News's Nov 24 article, attributed on screen), the stock numbers (CNBC, attributed on screen), the chip diagram, the seesaw, the rows and cards. No photo of Huang is used.

Left out on purpose: the reported affairs and the reported foreign-intelligence angle. The on-screen claims stay with the company's releases, Huang's own statement and attributed CNBC reporting.



## Using this example

`python short-kit/new_short.py my-copy --example nvidia-news-short` copies the scenes, plan, script and word timings.
The media is not in the repo (the presenter take, the cutout, the newsroom captures, the music and SFX). To rebuild it
you need your own: render a take to this script, then run the kit as in `short-kit/README.md`. Read it mainly as a
reference for what a finished `plan.json` and `short.js` look like: 14 scenes, 96 word anchors, 59 sound cues.
